"""Daily gauge series as arrays, for the level forecasts: day i of a series is `origin + i` days, NaN where the gauge
has no reading. Shared by the forecasters, so they read the record the same way."""

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

SMOOTH_DAYS = 7  # the climatology is a moving mean over +-7 days of the year


def doy(day: date) -> int:
    """Day of the year 0..364, the 29th of February sharing the 28th's."""
    d = day.timetuple().tm_yday - 1
    leap = day.year % 4 == 0 and (day.year % 100 != 0 or day.year % 400 == 0)
    if leap and (day.month > 2 or (day.month == 2 and day.day == 29)):
        d -= 1
    return min(d, 364)


def doys(first: date, count: int) -> np.ndarray:
    """The day of the year of `count` days from `first`."""
    return np.array([doy(first + timedelta(days=i)) for i in range(count)], dtype=np.int64)


@dataclass(frozen=True)
class DailySeries:
    origin: date
    values: np.ndarray
    doy: np.ndarray

    @classmethod
    def of(cls, levels: dict[date, float], origin: date | None = None, last: date | None = None) -> "DailySeries":
        """The levels from `origin` (default: the first reading) to `last` (default: the last one); readings outside
        that range are left out."""
        if not levels:
            raise ValueError("the gauge series is empty")
        origin = origin or min(levels)
        last = last or max(levels)
        count = max(0, (last - origin).days + 1)
        values = np.full(count, np.nan)
        for day, level in levels.items():
            i = (day - origin).days
            if 0 <= i < count:
                values[i] = float(level)
        return cls(origin, values, doys(origin, count))

    def index(self, day: date) -> int:
        return (day - self.origin).days

    def day(self, i: int) -> date:
        return self.origin + timedelta(days=int(i))


def climatology(day_of_year: np.ndarray, values: np.ndarray) -> np.ndarray:
    """The mean level of each day of the year (365 values) over the known `values`, smoothed over +-SMOOTH_DAYS days,
    circularly; days of the year without any reading nearby are interpolated."""
    known = np.isfinite(values)
    if not known.any():
        raise ValueError("no level to build a climatology from")
    sums = np.bincount(day_of_year[known], weights=values[known], minlength=365)[:365]
    counts = np.bincount(day_of_year[known], minlength=365)[:365].astype(np.float64)
    kernel = np.ones(2 * SMOOTH_DAYS + 1)
    wrap = lambda a: np.concatenate([a[-SMOOTH_DAYS:], a, a[:SMOOTH_DAYS]])  # noqa: E731
    s = np.convolve(wrap(sums), kernel, mode="valid")
    c = np.convolve(wrap(counts), kernel, mode="valid")
    with np.errstate(invalid="ignore", divide="ignore"):
        clim = s / c
    if np.isnan(clim).any():
        ok = np.flatnonzero(~np.isnan(clim))
        clim = np.interp(np.arange(365), ok, clim[ok], period=365)
    return clim


def last_known(values: np.ndarray, max_back_days: int) -> np.ndarray:
    """Each day's level, or the last reading up to `max_back_days` before it: only past readings fill a gap."""
    out = values.copy()
    index = np.where(np.isfinite(values), np.arange(len(values)), -1)
    latest = np.maximum.accumulate(index) if len(values) else index
    fill = (latest >= 0) & (np.arange(len(values)) - latest <= max_back_days)
    out[fill] = values[latest[fill]]
    out[~fill] = np.nan
    return out
