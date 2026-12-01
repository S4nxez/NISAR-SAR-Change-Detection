"""Gauge level forecast by anomaly persistence (experimental early warning).

The level a day of the year usually has (the climatology) plus today's departure from it, carried forward: the
forecast follows the usual seasonal curve, shifted by how much higher or lower the river is today. The spread is the
empirical 5/10/50/90/95 % quantiles of the method's own past errors at each horizon. It is the simplest benchmark of
hydrological forecasting (Pappenberger et al. 2015) and the one to beat: the long hindcast compares every other
forecast with it.

Everything is computed from the days before the issue date only: no value of the issue date's future is read.
"""

from datetime import date, timedelta

import numpy as np

from worker.adapters.forecast.series import DailySeries, climatology, doy
from worker.domain.early_warning import LevelQuantiles

BACKTEST_STEP_DAYS = 5  # past issue dates used to measure the errors
MIN_BACKTEST_ISSUES = 30
QUANTILES = (0.05, 0.1, 0.5, 0.9, 0.95)


def _doy(day: date) -> int:
    """Day of the year 0..364, the 29th of February sharing the 28th's."""
    return doy(day)


class AnomalyPersistence:
    """Forecasts of the gauge level from a daily series (cm, current datum)."""

    name = "anomaly_persistence"

    def __init__(self, levels: dict[date, float]) -> None:
        if not levels:
            raise ValueError("the gauge series is empty")
        self.levels = dict(sorted(levels.items()))
        self._series = DailySeries.of(self.levels)

    @staticmethod
    def climatology(levels: dict[date, float]) -> np.ndarray:
        """The mean level of each day of the year (365 values), smoothed over +-7 days, circularly."""
        series = DailySeries.of(levels)
        return climatology(series.doy, series.values)

    def level_on(self, issued: date, max_back_days: int = 3) -> tuple[date, float]:
        """The latest level known on the issue date (up to max_back_days before it)."""
        for k in range(max_back_days + 1):
            day = issued - timedelta(days=k)
            if day in self.levels:
                return day, self.levels[day]
        raise ValueError(f"no gauge level within {max_back_days} days before {issued}")

    def forecast(self, issued: date, horizon_days: int) -> list[LevelQuantiles]:
        """5/10/50/90/95 % quantiles of the level for each day 1..horizon_days after the issue date."""
        end = self._series.index(issued) + 1
        values, day_of_year = self._series.values[: max(0, end)], self._series.doy[: max(0, end)]
        clim = climatology(day_of_year, values)
        start, level = self.level_on(issued)
        anomaly = level - clim[doy(start)]
        errors = self._backtest(values, day_of_year, clim, horizon_days)
        out = []
        for h in range(1, horizon_days + 1):
            day = issued + timedelta(days=h)
            point = clim[doy(day)] + anomaly
            q05, q10, q50, q90, q95 = (round(float(point + e), 1) for e in errors[h - 1])
            out.append(LevelQuantiles(day, q10, q50, q90, p05_cm=q05, p95_cm=q95))
        return out

    @staticmethod
    def _backtest(values: np.ndarray, day_of_year: np.ndarray, clim: np.ndarray, horizon_days: int) -> np.ndarray:
        """(horizon, 5) array: the QUANTILES of observed minus forecast level at each horizon, over past issue dates
        every BACKTEST_STEP_DAYS from the first reading whose targets are all within the record (all of them before
        the issue date of the forecast)."""
        known = np.flatnonzero(np.isfinite(values))
        if not len(known):
            raise ValueError("no level to backtest on")
        last = known[-1]
        issues = np.arange(known[0], last - horizon_days + 1, BACKTEST_STEP_DAYS)
        issues = issues[np.isfinite(values[issues])]
        horizons = np.arange(1, horizon_days + 1)
        targets = issues[:, None] + horizons[None, :]
        anomaly = values[issues] - clim[day_of_year[issues]]
        errors = values[targets] - (clim[day_of_year[targets]] + anomaly[:, None])
        counts = np.isfinite(errors).sum(axis=0) if len(issues) else np.zeros(horizon_days, dtype=int)
        short = np.flatnonzero(counts < MIN_BACKTEST_ISSUES)
        if len(short):
            h = int(short[0]) + 1
            raise ValueError(f"only {int(counts[short[0]])} past forecasts at {h} days: too short a record")
        return np.nanquantile(errors, QUANTILES, axis=0).T
