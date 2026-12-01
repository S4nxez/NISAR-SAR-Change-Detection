"""The recession-aware forecaster on a synthetic river: a yearly cycle with some noise, and every third year a dry
season whose level falls 6 cm a day faster than usual for two months. An upstream gauge sees the same fall 10 days
earlier."""

import math
from datetime import date, timedelta

import numpy as np
import pytest

from worker.adapters.forecast.anomaly_persistence import AnomalyPersistence
from worker.adapters.forecast.recession_forecast import TREND_DAYS, RecessionAwareForecaster, _trend
from worker.adapters.forecast.series import doy

FIRST, LAST = date(1990, 1, 1), date(2016, 12, 31)
RAMP = (200, 260)  # days of the year a dry season falls faster
LEAD_DAYS = 10


def dry(year: int) -> bool:
    return year % 3 == 0


def ramp(day: date, shift: int = 0) -> float:
    """How much lower than usual a dry season has taken the river by `day` (0 in other years)."""
    d = doy(day) + shift
    if not dry(day.year) or d < RAMP[0]:
        return 0.0
    return -6.0 * (min(d, RAMP[1]) - RAMP[0]) if d < 330 else 0.0


def rivers(seed: int = 0) -> tuple[dict[date, float], dict[date, float]]:
    rng = np.random.default_rng(seed)
    tefe, upstream = {}, {}
    noise = up_noise = 0.0
    day = FIRST
    while day <= LAST:
        noise = 0.98 * noise + rng.normal(0, 3)
        up_noise = 0.98 * up_noise + rng.normal(0, 3)
        season = math.sin(2 * math.pi * doy(day) / 365)
        tefe[day] = 1000.0 + 500.0 * season + noise + ramp(day)
        upstream[day] = 600.0 + 300.0 * season + up_noise + ramp(day, LEAD_DAYS)
        day += timedelta(days=1)
    return tefe, upstream


@pytest.fixture(scope="module")
def river():
    return rivers()


@pytest.fixture(scope="module")
def forecasters(river):
    tefe, upstream = river
    return {
        "alone": RecessionAwareForecaster(tefe, max_horizon_days=30),
        "upstream": RecessionAwareForecaster(tefe, {"up": upstream}, max_horizon_days=30),
        "persistence": AnomalyPersistence(tefe),
    }


def median_at(forecaster, issued: date, h: int) -> float:
    return forecaster.forecast(issued, 30)[h - 1].p50_cm


def test_a_river_falling_faster_than_usual_is_forecast_to_keep_falling(river, forecasters):
    tefe, _ = river
    issued = date(2016, 8, 10)  # 20 days into the dry season's fall
    truth = tefe[issued + timedelta(days=14)]

    recession = median_at(forecasters["alone"], issued, 14)
    persistence = median_at(forecasters["persistence"], issued, 14)

    assert recession < persistence - 40
    assert abs(recession - truth) < abs(persistence - truth) / 2


def test_an_upstream_fall_is_seen_before_it_reaches_the_gauge(river, forecasters):
    tefe, _ = river
    issued = date(2016, 7, 18)  # upstream has been falling for 8 days; the gauge not yet
    truth = tefe[issued + timedelta(days=14)]

    assert forecasters["upstream"].uses_upstream(issued)
    with_upstream = median_at(forecasters["upstream"], issued, 14)
    alone = median_at(forecasters["alone"], issued, 14)

    assert with_upstream < alone - 15
    assert abs(with_upstream - truth) < abs(alone - truth)


def test_the_quantiles_are_ordered_and_include_the_5_and_95_percent(forecasters):
    for q in forecasters["upstream"].forecast(date(2015, 9, 1), 30):
        assert q.p05_cm <= q.p10_cm <= q.p50_cm <= q.p90_cm <= q.p95_cm
    spread = [q.p90_cm - q.p10_cm for q in forecasters["upstream"].forecast(date(2015, 9, 1), 30)]
    assert spread[-1] > spread[0]  # the further ahead, the wider


def test_nothing_after_the_issue_date_is_read(river):
    tefe, upstream = river
    issued = date(2015, 8, 20)
    cut = lambda series: {d: v for d, v in series.items() if d <= issued}  # noqa: E731
    future = lambda series: {**cut(series), **{d: 5000.0 for d in series if d > issued}}  # noqa: E731

    a = RecessionAwareForecaster(cut(tefe), {"up": cut(upstream)}, max_horizon_days=30).forecast(issued, 30)
    b = RecessionAwareForecaster(future(tefe), {"up": future(upstream)}, max_horizon_days=30).forecast(issued, 30)

    assert a == b


def test_without_the_upstream_gauge_on_the_day_the_fit_without_it_is_used(river):
    tefe, upstream = river
    issued = date(2016, 7, 15)
    gap = {d: v for d, v in upstream.items() if not issued - timedelta(days=20) <= d <= issued}

    forecaster = RecessionAwareForecaster(tefe, {"up": gap}, max_horizon_days=30)

    assert not forecaster.uses_upstream(issued)
    alone = RecessionAwareForecaster(tefe, max_horizon_days=30).forecast(issued, 30)
    assert [q.p50_cm for q in forecaster.forecast(issued, 30)] == pytest.approx([q.p50_cm for q in alone], abs=0.2)


def test_an_upstream_datum_jump_is_not_read_as_a_wave():
    anomaly = np.zeros(40)
    anomaly[20:] = 300.0  # the gauge moved 3 m in a day
    jumps = np.zeros(40, dtype=bool)
    jumps[20] = True

    trend = _trend(anomaly, jumps)

    assert np.isnan(trend[20 : 20 + TREND_DAYS]).all()
    assert trend[20 + TREND_DAYS] == 0.0 and trend[19] == 0.0


def test_too_short_a_record_has_no_forecast():
    tefe, _ = rivers()
    short = {d: v for d, v in tefe.items() if d < date(1991, 6, 1)}

    with pytest.raises(ValueError):
        RecessionAwareForecaster(short, max_horizon_days=30).forecast(date(1991, 5, 1), 30)
    with pytest.raises(ValueError):
        RecessionAwareForecaster(tefe, max_horizon_days=30).forecast(date(2016, 9, 1), 60)
