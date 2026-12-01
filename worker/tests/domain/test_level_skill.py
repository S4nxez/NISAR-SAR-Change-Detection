from datetime import date, timedelta

import pytest

from worker.domain.level_skill import brier, contingency, days_between, falls_below, median, reliability

CASES = [(0.9, True), (0.6, True), (0.1, True), (0.7, False), (0.2, False), (0.0, False)]


def test_the_contingency_counts_warnings_against_what_happened():
    table = contingency(CASES, 0.5)

    assert (table.hits, table.misses, table.false_alarms, table.correct_negatives) == (2, 1, 1, 2)
    assert table.pod == pytest.approx(2 / 3)
    assert table.far == pytest.approx(1 / 3)


def test_a_lower_warning_probability_detects_more_and_alarms_more():
    strict, lenient = contingency(CASES, 0.5), contingency(CASES, 0.1)

    assert lenient.pod == 1.0 > strict.pod
    assert lenient.far > strict.far


def test_without_events_or_warnings_the_rates_are_unknown():
    table = contingency([(0.0, False)], 0.5)

    assert table.pod is None and table.far is None


def test_the_brier_score_is_the_mean_squared_miss():
    assert brier([(1.0, True), (0.0, False)]) == 0.0
    assert brier([(0.5, True), (0.5, False)]) == pytest.approx(0.25)
    assert brier([]) is None


def test_the_reliability_table_bins_the_probabilities():
    table = reliability(CASES)

    first, last = table[0], table[-1]
    assert (first["p_from"], first["p_to"], first["n"]) == (0.0, 0.1, 1)  # 0.0; 0.1 falls in the next bin
    assert (last["n"], last["forecast"], last["observed"]) == (1, 0.9, 1.0)
    assert table[2]["n"] == 0 and table[2]["forecast"] is None


def series(*runs: tuple[int, float]) -> dict[date, float]:
    """Consecutive days from 2020-01-01: each run is (days, level)."""
    out, day = {}, date(2020, 1, 1)
    for days, level in runs:
        for _ in range(days):
            out[day] = level
            day += timedelta(days=1)
    return out


def test_a_fall_is_the_first_day_below_a_level_after_a_month_above_it():
    levels = series((40, 1000.0), (10, 850.0), (5, 1000.0), (3, 850.0), (35, 1000.0), (2, 850.0))

    falls = falls_below(levels, 900.0, settled_days=30)

    # the second dip came 5 days after the first: the same low-water episode
    assert falls == [date(2020, 2, 10), date(2020, 4, 3)]


def test_a_gap_breaks_the_month_above_the_level():
    levels = series((40, 1000.0), (1, 850.0))
    del levels[date(2020, 1, 20)]

    assert falls_below(levels, 900.0, settled_days=30) == []


def test_median_and_issue_days():
    assert median([3.0, 1.0, 2.0]) == 2.0 and median([1.0, 2.0]) == 1.5 and median([]) is None
    assert days_between(date(2020, 1, 1), date(2020, 1, 11), 5) == [date(2020, 1, d) for d in (1, 6, 11)]
