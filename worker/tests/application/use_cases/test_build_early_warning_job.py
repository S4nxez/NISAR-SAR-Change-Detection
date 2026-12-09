from datetime import date, timedelta

import pytest
from fakes import GRID, METHOD, FakeRasters, community, meta, ref

from worker.application.use_cases.build_early_warning_job import BuildEarlyWarningJob
from worker.domain.area import AreaSpec, Target
from worker.domain.early_warning import LevelQuantiles, Threshold
from worker.domain.early_warning_job import BuildEarlyWarningInputs, GaugeRecord, JudgedStatuses
from worker.domain.errors import InvalidJob, InvalidResult
from worker.domain.jobs import Job, JobType
from worker.domain.rasters import Raster

AREA = AreaSpec(
    id="tefe",
    name="Tefé",
    grid=GRID,
    hub=Target("Tefé", -64.98, -3.01, 500),
    river=Target("Solimões", -64.97, -3.0, 500),
    communities=(community("uarini"), community("nogueira")),
    method=METHOD,
)
OCCURRENCE = Raster(meta(), bytes(range(12)))


class FakeRiver:
    """A twin that cuts every community off below 800 cm."""

    no_data_share = 0.0

    def thresholds(self, levels_cm, classes, monitored):
        return [Threshold(cid, c, 900.0, 800.0, None, 0) for cid, c in sorted(classes.items())], []

    def mask_iou(self, level_cm, observed_water, observed_valid, occurrence):
        return {"area": None, "permanent_water": None, "seasonal_ground": None}


class FakeForecaster:
    name = "fake"

    def __init__(self, levels):
        self.levels = levels

    def uses_upstream(self, issued):
        return False

    def level_on(self, issued, max_back_days=3):
        day = max(d for d in self.levels if d <= issued)
        return day, self.levels[day]

    def forecast(self, issued, horizon_days):
        return [LevelQuantiles(issued + timedelta(days=h), 700.0, 750.0, 800.0) for h in range(1, horizon_days + 1)]


class FakeModels:
    def __init__(self):
        self.built = {}

    def occurrence(self, raster, grid):
        self.built["occurrence"] = (raster, grid)
        return "occurrence-array"

    def river(self, area, occurrence, record_cm):
        self.built["river"] = (area, occurrence, sorted(record_cm))
        return FakeRiver()

    def forecaster(self, levels, upstream, max_horizon_days):
        self.built["forecaster"] = (dict(levels), {k: dict(v) for k, v in upstream.items()}, max_horizon_days)
        return FakeForecaster(levels)

    def baselines(self, levels):
        return {}


def inputs(**changes) -> BuildEarlyWarningInputs:
    values = dict(
        area=AREA,
        occurrence=ref("occ"),
        issued_at=date(2026, 12, 8),
        hindcast_issues=(),
        record=(date(1984, 1, 1), date(2021, 12, 31)),
        forecast_days=30,
        level_hindcast=None,
        gauge=GaugeRecord(
            "12900001",
            "moved +497 cm",
            {date(2021, 10, 1): 1200.0, date(2021, 10, 2): 600.0, date(2026, 11, 14): 822.5},
            {date(2026, 11, 14): 822.5, date(2026, 12, 8): 755.0},
        ),
        upstream=(GaugeRecord("12351000", None, {date(2026, 6, 30): 900.0}, {}),),
        classes={"uarini": "monitored", "nogueira": "inland"},
        observations=(JudgedStatuses("sentinel1-2025-10-04", "sentinel1", date(2025, 10, 4), {"uarini": "isolated"}),),
    )
    values.update(changes)
    return BuildEarlyWarningInputs(**values)


def run(job_inputs=None, models=None):
    models = models or FakeModels()
    rasters = FakeRasters({ref("occ").href: OCCURRENCE})
    job = Job("lease-1", JobType.BUILD_EARLY_WARNING, job_inputs or inputs())
    return BuildEarlyWarningJob(models, rasters).execute(job), models, rasters


def test_the_result_is_the_areas_report_on_the_jobs_day():
    result, _, rasters = run()

    assert result.job_id == "lease-1"
    assert result.data["areaId"] == "tefe"
    assert result.data["issuedAt"] == "2026-12-08"
    report = result.data["report"]
    assert (report["aoi_id"], report["issued_at"], report["experimental"]) == ("tefe", "2026-12-08", True)
    assert report["gauge"] == {"station_code": "12900001", "datum_note": "Current datum. moved +497 cm"}
    assert report["method"]["summary"].startswith("Each pixel is dry")
    assert [c["community_id"] for c in report["communities"] if c["class"] == "monitored"] == ["uarini"]
    assert result.rasters == {}
    assert rasters.read_hrefs == [ref("occ").href]


def test_the_gauge_is_carried_on_with_its_telemetry_and_the_twin_reads_only_the_record_years():
    _, models, _ = run()

    levels, upstream, horizon = models.built["forecaster"]
    assert levels[date(2026, 12, 8)] == 755.0
    assert upstream == {"12351000": {date(2026, 6, 30): 900.0}}
    assert horizon == 30
    area, occurrence, record = models.built["river"]
    assert (area.id, occurrence, record) == ("tefe", "occurrence-array", [600.0, 1200.0])
    assert models.built["occurrence"][1] == GRID


def test_without_a_datum_note_the_levels_are_as_published():
    gauge = inputs().gauge
    result, _, _ = run(inputs(gauge=GaugeRecord(gauge.station, None, gauge.history, gauge.telemetry)))

    assert result.data["report"]["gauge"]["datum_note"] == "Current datum. levels as published"


def test_a_gauge_without_levels_in_the_record_years_is_an_invalid_job():
    with pytest.raises(InvalidJob):
        run(inputs(record=(date(1950, 1, 1), date(1960, 12, 31))))


def test_a_gauge_without_levels_up_to_the_issue_day_is_an_invalid_job():
    with pytest.raises(InvalidJob):
        run(inputs(issued_at=date(2020, 1, 1)))


def test_another_job_type_is_an_invalid_job():
    with pytest.raises(InvalidJob):
        BuildEarlyWarningJob(FakeModels(), FakeRasters()).execute(Job("lease-1", JobType.BUILD_EARLY_WARNING, None))


def test_a_report_about_another_day_is_refused(monkeypatch):
    from worker.application.use_cases import build_early_warning_job

    real = build_early_warning_job.BuildEarlyWarning.execute

    def shifted(self, request):
        document = real(self, request)
        return {**document, "issued_at": "2026-12-07"}

    monkeypatch.setattr(build_early_warning_job.BuildEarlyWarning, "execute", shifted)

    with pytest.raises(InvalidResult):
        run()
