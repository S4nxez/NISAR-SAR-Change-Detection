from datetime import date

import pytest
from sample_jobs import job

from worker.adapters.backend.jobs_json import parse_job
from worker.domain.connectivity import ClassifyCommunitiesInputs
from worker.domain.drought import DroughtModel, ForecastDroughtInputs, TrainDroughtModelInputs
from worker.domain.early_warning_job import BuildEarlyWarningInputs
from worker.domain.errors import InvalidJob
from worker.domain.jobs import JobType
from worker.domain.passes import AssessPassInputs, DetectChangeInputs, ReevaluatePassInputs, RouteStatus
from worker.domain.rasters import XY, DType, Unit
from worker.domain.scenes import AssessSceneInputs


@pytest.mark.parametrize(
    ("job_type", "kind"),
    [
        ("assess_pass", AssessPassInputs),
        ("assess_scene", AssessSceneInputs),
        ("reevaluate_pass", ReevaluatePassInputs),
        ("detect_change", DetectChangeInputs),
        ("classify_communities", ClassifyCommunitiesInputs),
        ("train_drought_model", TrainDroughtModelInputs),
        ("forecast_drought", ForecastDroughtInputs),
        ("build_early_warning", BuildEarlyWarningInputs),
    ],
)
def test_reads_every_job_type_into_its_inputs(job_type, kind):
    parsed = parse_job(job(job_type))

    assert (parsed.id, parsed.type, parsed.lease_seconds, parsed.contract_version) == (
        "lease-7",
        JobType(job_type),
        600,
        1,
    )
    assert isinstance(parsed.inputs, kind)


def test_reads_an_assess_pass_job_in_full():
    inputs = parse_job(job("assess_pass")).inputs

    assert inputs.pass_info.date == date(2026, 10, 23)
    assert inputs.area.grid.circle.radius_km == 2
    assert inputs.area.grid.bbox == (-65.005, -3.025, -64.965, -2.995)
    assert inputs.area.communities[1].access.lon == -64.861
    assert inputs.area.method.water_db_adaptive.range_db == (-20, -12)
    assert inputs.area.method.sentinel1.weak_db is None
    assert inputs.area.method.low_water.seasonal_pct == (10, 90)
    granule = inputs.granules[0]
    assert granule.hh.href == "/internal/worker/rasters/hh"
    assert granule.hh.meta.dtype == DType.FLOAT32
    assert granule.hh.meta.nodata == "NaN"
    assert granule.hh.meta.origin == XY(612345.0, 9654321.0)
    assert inputs.gauge.days[0].level_cm == 812.5
    assert inputs.occurrence.meta.unit == Unit.PERCENT
    assert [tile.href for tile in inputs.sentinel1_candidates[0].tiles] == [
        "/internal/worker/rasters/s1a",
        "/internal/worker/rasters/s1b",
    ]


def test_reads_routes_and_models():
    classify = parse_job(job("classify_communities")).inputs
    forecast = parse_job(job("forecast_drought")).inputs

    assert classify.passes[0].status_of("nogueira").status == RouteStatus.ISOLATED
    assert classify.passes[0].status_of("nogueira").distance_to_water_m == 900
    assert forecast.model == DroughtModel("baseline", 1, 90, {"bias": 0.1})
    assert forecast.recent[0].soil_moisture is None


def test_a_granule_without_hv_is_single_polarisation():
    body = job("assess_pass")
    del body["inputs"]["granules"][0]["bands"]["HV"]

    assert parse_job(body).inputs.granules[0].hv is None


@pytest.mark.parametrize(
    "breaks",
    [
        lambda inputs: inputs.pop("area"),
        lambda inputs: inputs.update(granules=[]),
        lambda inputs: inputs["area"]["method"].update(speckle=None),
        lambda inputs: inputs["occurrence"].update(dtype="float64"),
        lambda inputs: inputs["occurrence"].update(href="http://elsewhere/x"),
        lambda inputs: inputs["occurrence"].update(nodata="none"),
        lambda inputs: inputs["pass"].update(date="23/10/2026"),
        lambda inputs: inputs["sentinel1Candidates"][0].update(tiles=[]),
        lambda inputs: inputs["area"]["grid"].update(bbox=[1, 2, 3]),
    ],
)
def test_a_malformed_job_is_invalid(breaks):
    body = job("assess_pass")
    breaks(body["inputs"])

    with pytest.raises(InvalidJob):
        parse_job(body)


def test_a_forecast_needs_a_positive_horizon():
    body = job("forecast_drought")
    body["inputs"]["horizonDays"] = 0

    with pytest.raises(InvalidJob):
        parse_job(body)


def test_reads_an_assess_scene_job_in_full():
    inputs = parse_job(job("assess_scene")).inputs

    assert inputs.area.id == "tefe" and inputs.area.method.sentinel1.water_db == -18
    assert inputs.scene.date == date(2023, 10, 12)
    assert [tile.href for tile in inputs.scene.tiles] == [
        "/internal/worker/rasters/s1a",
        "/internal/worker/rasters/s1b",
    ]
    assert inputs.scene.tiles[0].meta.unit == Unit.LINEAR_POWER


def test_a_scene_without_tiles_is_an_invalid_job():
    body = job("assess_scene")
    body["inputs"]["scene"]["tiles"] = []

    with pytest.raises(InvalidJob):
        parse_job(body)


def test_an_area_without_full_resolution_sentinel1_has_no_channels_rule():
    sentinel1 = parse_job(job("assess_pass")).inputs.area.method.sentinel1

    assert (sentinel1.pixel_m, sentinel1.channels) == (None, None)


def test_reads_the_sentinel1_channels_rule():
    body = job("assess_pass")
    body["inputs"]["area"]["method"]["sentinel1"].update(
        pixelM=10,
        channels={
            "maxDates": 2,
            "speckleFilter": "none",
            "looks": 4.4,
            "waterDb": -18,
            "weakDb": -16,
            "waterDbAdaptive": {"rangeDb": [-22, -15], "tileM": 2000, "minTiles": 5},
            "minFraction": 0.5,
            "minPatchM2": 2000,
            "maxGapM": 20,
        },
    )

    sentinel1 = parse_job(body).inputs.area.method.sentinel1

    assert sentinel1.pixel_m == 10
    channels = sentinel1.channels
    assert (channels.max_dates, channels.looks, channels.water_db, channels.weak_db) == (2, 4.4, -18, -16)
    assert channels.speckle_filter == "none"
    assert channels.water_db_adaptive.range_db == (-22, -15)
    assert (channels.min_fraction, channels.min_patch_m2, channels.max_gap_m) == (0.5, 2000, 20)


def test_reads_a_build_early_warning_job_in_full():
    inputs = parse_job(job("build_early_warning")).inputs

    assert inputs.area.id == "tefe"
    assert inputs.occurrence.href.endswith("/occ")
    assert inputs.issued_at == date(2026, 12, 8)
    assert inputs.hindcast_issues == (date(2026, 8, 1), date(2026, 9, 1))
    assert inputs.record == (date(1984, 1, 1), date(2021, 12, 31))
    assert inputs.forecast_days == 120
    assert inputs.level_hindcast == (date(1990, 1, 1), date(2026, 11, 8))
    assert inputs.gauge.station == "12900001"
    assert inputs.gauge.datum_note == "moved +497 cm"
    assert inputs.gauge.history == {date(2021, 10, 1): 1200.0, date(2026, 11, 14): 822.5}
    assert inputs.gauge.telemetry == {date(2026, 12, 8): 755.0}
    assert [(g.station, g.datum_note, g.telemetry) for g in inputs.upstream] == [("12351000", None, {})]
    assert inputs.classes == {"uarini": "monitored", "nogueira": "inland"}
    [observed] = inputs.observations
    assert (observed.id, observed.sensor, observed.day, observed.statuses) == (
        "sentinel1-2025-10-04",
        "sentinel1",
        date(2025, 10, 4),
        {"uarini": "isolated"},
    )


def test_an_early_warning_without_a_long_hindcast_has_none():
    body = job("build_early_warning")
    body["inputs"]["levelHindcast"] = None

    assert parse_job(body).inputs.level_hindcast is None


@pytest.mark.parametrize(
    "breaks",
    [
        lambda i: i["gauge"].update(history=[]),
        lambda i: i.update(forecastDays=0),
        lambda i: i.update(record={"first": "2021-12-31", "last": "1984-01-01"}),
        lambda i: i["classes"].update(uarini="drowned"),
        lambda i: i["observations"][0].update(sensor="landsat"),
        lambda i: i["observations"][0]["statuses"].update(uarini="no_data"),
        lambda i: i["gauge"]["telemetry"][0].update(levelCm=float("nan")),
        lambda i: i.pop("occurrence"),
    ],
)
def test_a_malformed_early_warning_job_is_invalid(breaks):
    body = job("build_early_warning")
    breaks(body["inputs"])

    with pytest.raises(InvalidJob):
        parse_job(body)
