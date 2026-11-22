import numpy as np
from worker.domain.passes import RouteResult, RouteStatus

from river_benchmark import scoring


def test_confusion_and_rates():
    pred = np.array([True, True, False, False])
    ref = np.array([True, False, True, False])
    c = scoring.confusion(pred, ref, np.ones(4, bool))
    assert c == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
    assert scoring.rates(c) == {"iou": 0.3333, "f1": 0.5, "precision": 0.5, "recall": 0.5}
    assert scoring.rates({"tp": 0, "fp": 0, "fn": 0})["iou"] is None


def test_status_of_a_route():
    assert scoring.status_of(RouteResult(RouteStatus.AT_RISK, 40, 0)) == ["at_risk", 40, 0]


def test_width_strata_split_channels_by_width():
    water = np.zeros((40, 40), bool)
    water[5:7, :] = True  # 40 m
    water[20:35, :] = True  # 300 m
    strata = scoring.width_strata(water, 20.0)
    assert strata["narrow_lt60m"][5, 20]
    assert strata["wide_ge200m"][27, 20]
    assert not strata["narrow_lt60m"][27, 20]


def test_the_banks_of_a_wide_channel_are_not_narrow_water():
    water = np.zeros((40, 40), bool)
    water[20:35, :] = True  # 300 m
    strata = scoring.width_strata(water, 20.0)
    assert not strata["narrow_lt60m"].any()
    assert strata["wide_ge200m"][20, 20] and strata["wide_ge200m"][34, 20]  # the shore pixels too


def test_water_scores_split_false_water_at_the_shore_and_far():
    ref = np.zeros((30, 30), bool)
    ref[:, :10] = True
    pred = ref.copy()
    pred[:, 10] = True  # shore
    pred[0, 29] = True  # far
    w = scoring.water_scores(pred, ref, np.ones_like(ref), 20.0)
    assert w["false_water"]["shore"]["rate"] > 0
    assert w["false_water"]["far"]["rate"] > 0
    assert w["recall"] == 1.0


def test_status_scores_count_the_errors_by_kind():
    pred = {"a": ["connected", 100, 0], "b": ["isolated", None, 0], "c": ["connected", 100, 0], "d": ["no_data", 0, 0]}
    ref = {"a": ["isolated", None, 0], "b": ["at_risk", 40, 0], "c": ["at_risk", 40, 0], "d": ["isolated", None, 0]}
    st = scoring.status_scores(pred, ref, ["a", "b", "c", "d"], 1000)
    assert st["n"] == 3
    assert (st["false_route"], st["false_isolated"], st["overconfident"]) == (1, 1, 1)
    assert st["agreement"] == 0.0


def test_inland_in_both_is_left_out():
    pred = {"a": ["isolated", None, 5000]}
    ref = {"a": ["isolated", None, 4000]}
    assert scoring.status_scores(pred, ref, ["a"], 1000)["n"] == 0


def test_kappa():
    assert scoring.cohen_kappa([("a", "a"), ("b", "b")], ["a", "b"]) == 1.0
    assert scoring.cohen_kappa([], ["a"]) is None


def test_spearman():
    assert scoring.spearman([1, 2, 3, 4], [10, 20, 30, 40])["rho"] == 1.0
    assert scoring.spearman([1, 2], [1, 2])["rho"] is None
    assert scoring.spearman([1, None, 3, 4], [4, 3, None, 1])["n"] == 2


def test_grades():
    assert scoring.grade("connected", "at_risk") == "conservative"
    assert scoring.grade("narrow", "connected") == "dangerous"
    assert scoring.grade("narrow", "isolated") == "correct"
    assert scoring.grade("isolated", "at_risk") == "dangerous"
    assert scoring.grade("isolated", "no_data") == "no_data"
