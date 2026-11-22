from datetime import UTC, date, datetime, timedelta

import pytest

from worker.application.use_cases.build_early_warning import BuildEarlyWarning, EarlyWarningRequest, ObservedPass
from worker.domain.early_warning import LevelQuantiles, Threshold

AUG1, AUG15, SEP1 = date(2026, 8, 1), date(2026, 8, 15), date(2026, 9, 1)


class FakeRiver:
    """Fixed thresholds; records the levels it was asked to sweep."""

    no_data_share = 0.01

    def __init__(self) -> None:
        self.swept: list[float] = []

    def thresholds(self, levels_cm, classes, monitored):
        self.swept = list(levels_cm)
        return [
            Threshold("near", "monitored", 950.0, 850.0, (-64.7, -3.3), 0),
            Threshold("far", "monitored", 600.0, 500.0, None, 40),
            Threshold("dry", "inland"),
        ], []

    def mask_iou(self, level_cm, observed_water, observed_valid, occurrence):
        return {"area": 0.8, "permanent_water": 0.9, "seasonal_ground": None}


class FakeForecaster:
    """A river falling 5 cm a day from 1200 cm on 2026-07-01; records the issue dates it forecast from."""

    def __init__(self) -> None:
        self.levels = {date(2026, 7, 1) + timedelta(days=i): 1200.0 - 5 * i for i in range(200)}
        self.issued: list[date] = []

    def level_on(self, issued, max_back_days=3):
        return issued, self.levels[issued]

    def forecast(self, issued, horizon_days):
        self.issued.append(issued)
        start = self.levels[issued]
        return [
            LevelQuantiles(issued + timedelta(days=h), start - 5 * h - 50, start - 5 * h, start - 5 * h + 50)
            for h in range(1, horizon_days + 1)
        ]


def request(**changes) -> EarlyWarningRequest:
    fields = dict(
        aoi_id="tefe",
        station_code="12900001",
        datum_note="current datum",
        issued_at=SEP1,
        hindcast_issues=(AUG1, AUG15, SEP1),
        classes={"near": "monitored", "far": "monitored", "dry": "inland"},
        passes=(
            ObservedPass("p1", date(2026, 8, 20), {"near": "connected", "far": "connected"}, "water", "valid"),
            ObservedPass("p2", date(2026, 9, 10), {"near": "isolated", "far": "connected", "dry": "isolated"}),
        ),
        record_min_cm=415.0,
        occurrence="occ",
        method_summary="summary",
    )
    fields.update(changes)
    return EarlyWarningRequest(**fields)


def build(req=None, forecaster=None, baselines=None):
    river, forecaster = FakeRiver(), forecaster or FakeForecaster()
    clock = lambda: datetime(2026, 11, 15, 12, tzinfo=UTC)  # noqa: E731
    return BuildEarlyWarning(river, forecaster, clock, baselines).execute(req or request()), river, forecaster


def test_the_document_has_the_shape_of_the_contract():
    doc, _, _ = build()

    assert doc["schema_version"] == "1.2.0" and doc["experimental"] is True
    assert doc["aoi_id"] == "tefe" and doc["issued_at"] == "2026-09-01"
    assert doc["generated_at"] == "2026-11-15T12:00:00Z"
    assert doc["gauge"] == {"station_code": "12900001", "datum_note": "current datum"}
    assert len(doc["level_forecast"]) == 120
    assert any("Width is not depth" in limit for limit in doc["method"]["limitations"])


def test_the_sweep_runs_from_the_record_minimum_to_the_highest_issue_level():
    _, river, forecaster = build()

    assert river.swept[0] == 410.0
    assert forecaster.levels[AUG1] == 1045.0
    assert river.swept[-1] == 1050.0  # the highest issue level, rounded up to the step
    assert river.swept[1] - river.swept[0] == 10.0


def test_communities_are_sorted_by_expected_cutoff_and_only_monitored_ones_get_warnings():
    doc, _, _ = build()

    ids = [c["community_id"] for c in doc["communities"]]
    near = doc["communities"][0]
    assert ids[0] == "near"  # its isolation level is crossed first
    assert near["expected_cutoff_date"] == "2026-09-10"  # 890 cm on Sep 1, 5 cm a day: 845 cm on day 9
    assert [w["horizon_days"] for w in near["warnings"]] == [7, 14, 30]
    assert near["bottleneck"] == {"location": [-64.7, -3.3], "width_class_m": 0}
    dry = next(c for c in doc["communities"] if c["community_id"] == "dry")
    assert dry["warnings"] == [] and dry["expected_cutoff_date"] is None and dry["class"] == "inland"


def test_each_hindcast_issue_uses_its_own_date_only():
    doc, _, forecaster = build()

    assert forecaster.issued == [SEP1, AUG1, AUG15, SEP1]  # the forecast of the page, then the three issues
    case = doc["hindcast"]["communities"][0]
    assert case["community_id"] == "near" and case["observed_isolated_on"] == "2026-09-10"
    assert case["first_warned_on"] == "2026-08-01" and case["lead_days"] == 40
    assert doc["hindcast"]["summary"]["observed"] == 1
    assert doc["hindcast"]["false_alarms"] == ["far"]  # predicted, judged, never seen isolated


def test_the_validation_compares_the_synthetic_statuses_and_masks_with_the_radar():
    doc, _, _ = build()

    confusion = doc["validation"]["status_confusion"]["observed_vs_synthetic"]
    # p1 at 950 cm: near seen connected, at risk in the twin; far connected in both. p2 at 845 cm: both agree
    assert confusion["connected"]["connected"] == 2
    assert confusion["connected"]["at_risk"] == 1
    assert confusion["isolated"]["isolated"] == 1
    assert doc["validation"]["status_confusion"]["agreement"] == pytest.approx(0.75)
    assert doc["validation"]["mask_iou"] == {"area": 0.8, "permanent_water": 0.9}
    assert doc["validation"]["passes"][0]["mask_iou"]["area"] == 0.8
    assert "mask_iou" not in doc["validation"]["passes"][1]


def test_without_classes_every_judged_community_is_monitored():
    doc, _, _ = build(request(classes={}))

    assert {c["community_id"] for c in doc["communities"] if c["warnings"]} == {"near", "far"}


def test_without_observations_the_levels_are_the_twins_with_a_range_around_them():
    doc, _, _ = build(request(passes=()))

    near = next(c for c in doc["communities"] if c["community_id"] == "near")
    assert (near["at_risk_below_cm"], near["isolated_below_cm"]) == (950.0, 850.0)
    assert near["twin"] == {"at_risk_below_cm": 950.0, "isolated_below_cm": 850.0}
    low, high = near["isolated_below_range_cm"]
    assert low < 850.0 < high
    assert near["observations"] == {"nisar": 0, "sentinel1": 0}
    thresholds = doc["method"]["thresholds"]
    assert thresholds["prior"] == "river_twin" and thresholds["prior_sd_cm"] == 100.0
    assert thresholds["observations"] == {"nisar": 0, "sentinel1": 0}


def scenes(*days_and_statuses, sensor="sentinel1"):
    return tuple(ObservedPass(f"{sensor}-{day}", day, statuses, sensor=sensor) for day, statuses in days_and_statuses)


def test_observations_before_the_issue_move_the_levels_away_from_the_twin():
    # The twin cuts "far" off below 500 cm; NISAR saw it connected at 950 cm (p1, Aug 20), then cut off at 940, 925
    # and 910 cm (Aug 22, 25, 28)
    days = [date(2026, 8, 22) + timedelta(days=3 * k) for k in range(3)]
    seen = scenes(*((day, {"far": "isolated"}) for day in days), sensor="nisar")
    doc, _, _ = build(request(passes=(*request().passes, *seen), prior_sd_cm=200.0))

    far = next(c for c in doc["communities"] if c["community_id"] == "far")
    assert 940.0 <= far["isolated_below_cm"] < 950.0
    assert far["twin"]["isolated_below_cm"] == 500.0
    assert far["observations"] == {"nisar": 4, "sentinel1": 0}  # p2 (Sep 10) is after the issue: not counted
    assert far["warnings"][0]["p_isolated"] > 0.9
    assert doc["method"]["thresholds"]["prior_sd_learnt"] is False


def test_a_few_sentinel1_scenes_weigh_less_than_a_twin_far_from_them():
    days = [date(2026, 8, 22) + timedelta(days=3 * k) for k in range(3)]
    s1 = scenes(*((day, {"far": "isolated"}) for day in days))
    nisar = scenes(*((day, {"far": "isolated"}) for day in days), sensor="nisar")

    def far_cutoff(extra):
        doc, _, _ = build(request(passes=(*request().passes, *extra), prior_sd_cm=200.0))
        return next(c for c in doc["communities"] if c["community_id"] == "far")["isolated_below_cm"]

    assert far_cutoff(()) < far_cutoff(s1) < far_cutoff(nisar)


def test_a_hindcast_issue_never_sees_the_observations_made_after_it():
    # Seen cut off at 945, 940 and 935 cm on Aug 21-23 (before the Sep 1 issue, after the Aug 1 and Aug 15 ones)
    late = scenes(*((date(2026, 8, 21 + k), {"far": "isolated"}) for k in range(3)), sensor="nisar")
    doc, _, _ = build(request(passes=(*request().passes, *late), prior_sd_cm=200.0))

    alone, _, _ = build(request(prior_sd_cm=200.0))

    predicted, twin_only = doc["hindcast"]["predicted_cutoffs"], alone["hindcast"]["predicted_cutoffs"]
    assert predicted["2026-08-01"] == twin_only["2026-08-01"]
    assert predicted["2026-08-15"] == twin_only["2026-08-15"]
    assert predicted["2026-09-01"]["far"] == "2026-09-02"  # 885 cm on Sep 2, under the 935 cm it was seen cut off at
    assert twin_only["2026-09-01"]["far"] > "2026-11-01"  # the twin alone: below 500 cm, in November


def test_only_the_nisar_passes_are_the_hindcast_truth():
    s1_isolated = scenes((date(2026, 9, 5), {"far": "isolated"}))
    doc, _, _ = build(request(passes=(*request().passes, *s1_isolated)))

    assert [c["community_id"] for c in doc["hindcast"]["communities"]] == ["near"]
    assert doc["hindcast"]["summary"]["passes"] == 2


def test_the_levels_are_checked_on_observations_they_were_not_fitted_on():
    s1 = scenes((date(2026, 9, 12), {"near": "isolated", "far": "connected"}))
    doc, _, _ = build(request(passes=(*request().passes, *s1)))

    held = doc["validation"]["threshold_confusion"]
    assert sum(sum(row.values()) for row in held["observed_vs_predicted"].values()) == 6
    assert set(held["agreement_by_sensor"]) == {"nisar", "sentinel1"}
    assert doc["validation"]["status_confusion"]["agreement_by_sensor"]["sentinel1"] == 1.0
    assert [p["sensor"] for p in doc["validation"]["passes"]] == ["nisar", "nisar", "sentinel1"]


class TailedForecaster(FakeForecaster):
    """Gives the 5 and 95 % quantiles too, and says which upstream gauges it reads."""

    name = "tailed"
    upstream_stations = ("12351000",)

    def uses_upstream(self, issued):
        return False

    def forecast(self, issued, horizon_days):
        return [
            LevelQuantiles(q.day, q.p10_cm, q.p50_cm, q.p90_cm, p05_cm=q.p10_cm - 20, p95_cm=q.p90_cm + 20)
            for q in super().forecast(issued, horizon_days)
        ]


def test_the_level_forecast_gives_its_tails_and_names_its_model():
    doc, _, _ = build(forecaster=TailedForecaster())

    first = doc["level_forecast"][0]
    assert first["p05_cm"] == first["p10_cm"] - 20 and first["p95_cm"] == first["p90_cm"] + 20
    assert doc["method"]["level_forecast"] == {
        "model": "tailed",
        "upstream_stations": ["12351000"],
        "upstream_on_issue": False,
    }
    plain, _, _ = build()
    assert "p05_cm" not in plain["level_forecast"][0]
    assert plain["method"]["level_forecast"] == {"model": "FakeForecaster"}


def test_without_a_window_there_is_no_long_hindcast():
    doc, _, _ = build()

    assert doc["level_hindcast"] is None


def test_the_long_hindcast_scores_the_forecast_and_its_baselines_on_the_communities_cutoff_levels():
    window = request(level_hindcast=(date(2026, 7, 5), date(2026, 8, 20)), level_hindcast_every_days=5)

    doc, _, _ = build(window, forecaster=TailedForecaster(), baselines={"persistence": FakeForecaster()})

    hindcast = doc["level_hindcast"]
    cutoffs = sorted(c["isolated_below_cm"] for c in doc["communities"] if c["isolated_below_cm"] is not None)
    assert hindcast["levels_cm"] == cutoffs
    assert set(hindcast["models"]) == {"tailed", "persistence"}
    assert hindcast["issues"] == {"first": "2026-07-05", "last": "2026-08-20", "every_days": 5, "count": 10}
    assert hindcast["models"]["tailed"]["issues"] == 10
