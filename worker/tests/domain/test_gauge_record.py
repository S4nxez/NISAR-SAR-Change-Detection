from datetime import date, timedelta

from worker.domain.gauge_record import OVERLAP_DAYS, extend


def days(first: str, values: list[float]) -> dict[date, float]:
    start = date.fromisoformat(first)
    return {start + timedelta(days=k): v for k, v in enumerate(values)}


def test_the_days_after_the_history_are_added_on_its_datum():
    history = days("2026-06-01", [1000.0 - k for k in range(30)])  # to 2026-06-30
    telemetry = days("2026-06-11", [500.0 - k for k in range(10, 40)])  # 500 cm lower, to 2026-07-10

    out = extend(history, telemetry)

    assert out.overlap_days == 20 and out.offset_cm == 500.0 and out.spread_cm == 0.0
    assert out.added_days == 10 and out.history_until == date(2026, 6, 30) and out.until == date(2026, 7, 10)
    assert out.levels[date(2026, 7, 1)] == 970.0  # the fall goes on with no step at the seam
    assert out.levels[date(2026, 6, 20)] == history[date(2026, 6, 20)]  # the history keeps its own days


def test_the_telemetry_never_fills_a_gap_inside_the_history():
    history = days("2024-01-01", [800.0] * 10) | days("2025-01-01", [800.0] * 10)
    telemetry = days("2024-01-01", [800.0] * 380)  # to 2025-01-14

    out = extend(history, telemetry)

    assert date(2024, 6, 1) not in out.levels  # a day the history left out on purpose stays out
    assert out.added_days == 4  # only 2025-01-11 to 2025-01-14, after the history's last day


def test_with_too_few_shared_days_the_telemetry_is_taken_as_it_is():
    history = days("2026-06-01", [1000.0] * 30)
    telemetry = days("2026-06-25", [700.0] * 20)  # 6 days shared

    out = extend(history, telemetry)

    assert out.offset_cm is None and out.overlap_days == 6
    assert out.levels[date(2026, 7, 1)] == 700.0


def test_only_the_most_recent_shared_days_set_the_offset():
    old = days("2024-01-01", [100.0] * 100)  # an older datum: history 100 cm above the telemetry
    recent = days("2025-01-01", [0.0] * OVERLAP_DAYS)
    history = {d: v + 100.0 for d, v in old.items()} | {d: v + 50.0 for d, v in recent.items()}
    telemetry = old | recent | days("2025-03-02", [0.0] * 5)

    assert extend(history, telemetry).offset_cm == 50.0


def test_noisy_shared_days_report_their_spread():
    history = days("2026-01-01", [1000.0] * 20)
    telemetry = {d: v + (3.0 if k % 2 else -3.0) for k, (d, v) in enumerate(history.items())}

    out = extend(history, telemetry)

    assert out.offset_cm == 0.0 and out.spread_cm == 3.0


def test_without_telemetry_the_history_is_left_as_it_is():
    history = days("2026-01-01", [1.0, 2.0])

    out = extend(history, {})

    assert out.levels == history and out.added_days == 0 and out.offset_cm is None
