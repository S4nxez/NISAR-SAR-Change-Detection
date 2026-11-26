import math
from datetime import date

import pytest

from worker.domain.observed_thresholds import (
    DEFAULT_PRIOR_SD_CM,
    LevelBelief,
    LevelEvidence,
    Observation,
    TwinLevels,
    belief,
    candidate_levels,
    choose_prior_sd,
    held_out_levels,
    log_likelihood,
    medians,
    observed_thresholds,
    prior,
)

LEVELS = candidate_levels(500.0, 1500.0, 10.0)
DAY = date(2026, 9, 1)


def obs(level_cm: float, status: str, sensor: str = "nisar") -> Observation:
    return Observation(DAY, level_cm, status, sensor)


def test_candidate_levels_cover_the_range_every_step():
    levels = candidate_levels(503.0, 517.0, 10.0)

    assert levels == (500.0, 510.0, 520.0)


def test_the_prior_is_centred_on_the_twin_level():
    mass = prior(LEVELS, 900.0, 50.0)
    b = belief(LEVELS, mass, [0.0] * len(mass))

    assert sum(mass) == pytest.approx(1.0)
    assert b.median == 900.0
    low, high = b.range()
    assert low == pytest.approx(900.0 - 1.28 * 50, abs=10) and high == pytest.approx(900.0 + 1.28 * 50, abs=10)


def test_a_twin_that_never_sees_the_cutoff_puts_most_of_the_prior_on_never():
    b = belief(LEVELS, prior(LEVELS, None, 50.0), [0.0] * (len(LEVELS) + 1))

    assert b.p_never > 0.5
    assert b.median is None


def test_a_level_the_twin_only_bounds_from_below_has_no_mass_under_it():
    mass = prior(LEVELS, 1200.0, 100.0, at_least=True)

    assert mass[0] == 0.0
    assert sum(mass[1 : LEVELS.index(1200.0) + 1]) == 0.0
    assert sum(mass) == pytest.approx(1.0)


def test_an_isolated_observation_tells_the_threshold_is_at_or_above_its_level():
    loglik = log_likelihood(LEVELS, [obs(800.0, "isolated")], "isolated")
    agree, disagree = math.log(0.95), math.log(0.05)

    assert loglik[0] == pytest.approx(disagree)  # never: it would not have been isolated
    assert loglik[1 + LEVELS.index(790.0)] == pytest.approx(disagree)
    assert loglik[1 + LEVELS.index(800.0)] == pytest.approx(agree)  # at or below the threshold: isolated
    assert loglik[-1] == pytest.approx(agree)


def test_an_at_risk_observation_moves_the_at_risk_level_up_and_the_isolation_level_down():
    seen = [obs(800.0, "at_risk")]

    at_risk = log_likelihood(LEVELS, seen, "at_risk")
    isolated = log_likelihood(LEVELS, seen, "isolated")

    assert at_risk[1 + LEVELS.index(800.0)] > at_risk[1 + LEVELS.index(790.0)]
    assert isolated[1 + LEVELS.index(790.0)] > isolated[1 + LEVELS.index(800.0)]


def test_sentinel1_weighs_less_than_nisar():
    nisar = log_likelihood(LEVELS, [obs(800.0, "isolated", "nisar")], "isolated")
    s1 = log_likelihood(LEVELS, [obs(800.0, "isolated", "sentinel1")], "isolated")

    assert max(nisar) - min(nisar) > max(s1) - min(s1)


def test_observations_pull_the_belief_away_from_a_wrong_twin():
    # The twin says cut off below 700 cm; the radar saw it cut off at 880 and 860 cm, and connected at 950 cm
    seen = [obs(880.0, "isolated"), obs(860.0, "isolated"), obs(950.0, "connected")]
    b = belief(LEVELS, prior(LEVELS, 700.0, 200.0), log_likelihood(LEVELS, seen, "isolated"))

    assert 880.0 <= b.median < 950.0
    low, high = b.range()
    assert low >= 860.0 - 10 and high < 950.0


def test_the_spread_is_learnt_from_how_far_the_twin_is_from_the_radar():
    far = [obs(1000.0 + 10 * k, "isolated") for k in range(5)] + [obs(1100.0, "connected")]
    close = [obs(710.0 - 10 * k, "isolated") for k in range(5)] + [obs(720.0, "connected")]
    centred_at_700 = lambda seen: [LevelEvidence(700.0, False, log_likelihood(LEVELS, seen, "isolated"))]  # noqa: E731

    assert choose_prior_sd(LEVELS, centred_at_700(far)) > choose_prior_sd(LEVELS, centred_at_700(close))


def test_without_observations_the_default_spread_is_kept_and_the_twin_levels_stand():
    twin = {"a": TwinLevels(950.0, 850.0, 500.0, 1400.0)}

    beliefs, sd = observed_thresholds(twin, {}, LEVELS)

    assert sd == DEFAULT_PRIOR_SD_CM
    assert beliefs["a"].at_risk.median == 950.0 and beliefs["a"].isolated.median == 850.0
    assert beliefs["a"].observations == {"nisar": 0, "sentinel1": 0}


def test_observed_thresholds_counts_the_observations_of_each_sensor():
    twin = {"a": TwinLevels(950.0, 850.0, 500.0, 1400.0), "b": TwinLevels(None, None, 500.0, 1400.0)}
    seen = {"a": [obs(900.0, "at_risk"), obs(840.0, "isolated", "sentinel1"), obs(1000.0, "connected", "sentinel1")]}

    beliefs, _ = observed_thresholds(twin, seen, LEVELS, prior_sd_cm=50.0)

    assert beliefs["a"].observations == {"nisar": 1, "sentinel1": 2}
    assert beliefs["b"].isolated.median is None  # the twin never sees it cut off and nothing says otherwise


def test_the_quantiles_of_a_belief_run_from_never_upwards():
    b = LevelBelief((800.0, 810.0, 820.0), 0.2, (0.3, 0.3, 0.2))

    assert b.quantile(0.1) is None
    assert b.quantile(0.5) == 800.0
    assert b.quantile(0.8) == 810.0
    assert b.quantile(0.95) == 820.0


@pytest.mark.parametrize(
    ("status", "sensor", "level"),
    [("no_data", "nisar", 800.0), ("isolated", "landsat", 800.0), ("isolated", "nisar", float("nan"))],
)
def test_an_observation_needs_a_status_a_known_sensor_and_a_level(status, sensor, level):
    with pytest.raises(ValueError):
        Observation(DAY, level, status, sensor)


def test_an_error_rate_must_leave_the_observation_some_weight():
    with pytest.raises(ValueError):
        log_likelihood(LEVELS, [obs(800.0, "isolated")], "isolated", {"nisar": 0.5})


def test_the_reported_at_risk_level_is_never_below_the_cutoff_level():
    low = LevelBelief((800.0, 900.0), 0.0, (1.0, 0.0))
    high = LevelBelief((800.0, 900.0), 0.0, (0.0, 1.0))

    assert medians(low, high) == (900.0, 900.0)
    assert medians(high, low) == (900.0, 800.0)
    assert medians(LevelBelief((800.0,), 1.0, (0.0,)), LevelBelief((800.0,), 1.0, (0.0,))) == (None, None)


def test_each_held_out_observation_is_predicted_from_the_others_only():
    twin = {"a": TwinLevels(950.0, 850.0, 500.0, 1400.0)}
    # Many observations say cut off at 900 cm; one says connected at 880 cm, against them all
    seen = [obs(900.0 + k, "isolated") for k in range(6)] + [obs(880.0, "connected")]

    held = held_out_levels(twin, {"a": seen, "unknown": [obs(900.0, "isolated")]}, LEVELS, prior_sd_cm=100.0)

    assert len(held) == 7 and {cid for cid, *_ in held} == {"a"}
    odd = held[-1]
    assert odd[1].status == "connected" and odd[3] >= 900.0  # the others still put the cut-off level above 880 cm


def test_the_twin_centres_a_level_it_never_reached_a_step_below_its_sweep():
    twin = TwinLevels(None, 1400.0, 700.0, 1400.0)

    assert twin.prior_of("at_risk") == (690.0, False)
    assert twin.prior_of("isolated") == (1400.0, True)  # already cut off at the highest level swept: at least that


def test_the_likelihood_of_several_observations_adds_up_the_steps():
    seen = [obs(800.0, "isolated"), obs(900.0, "connected"), obs(850.0, "at_risk")]

    together = log_likelihood(LEVELS, seen, "isolated")
    apart = [sum(values) for values in zip(*(log_likelihood(LEVELS, [o], "isolated") for o in seen), strict=True)]

    assert together == pytest.approx(apart)
