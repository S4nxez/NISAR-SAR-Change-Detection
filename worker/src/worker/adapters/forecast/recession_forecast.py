"""Gauge level forecast that sees a fast recession coming (experimental early warning, docs/early-warning.md).

Anomaly persistence carries today's departure from the usual level forward unchanged: when the river falls faster than
usual, as in 2023, its forecast is late and its spread, measured over every season and every kind of year, is too
narrow for a falling river. A warning that must not miss a cut-off needs both fixed:

1. **Climatology** of each year from the years before it, as AnomalyPersistence.
2. **Change of the anomaly**, per horizon h, regressed on the anomaly today, its trend over the last TREND_DAYS days
   and, for every upstream gauge given, the trend of its anomaly over the same days (the wave on its way down the
   Solimões). One fit per year (from the years before it), per season (issues within +-SEASON_DAYS of the day of the
   year) and per horizon of ANCHORS (linear in between). Ridge-regularised towards persistence: a coefficient the
   record does not support stays near zero. Where an upstream trend is unknown (a gap, a datum jump in the window) the
   fit without the upstream gauges is used; without the trend, persistence.
3. **Spread** from the out-of-sample errors of this same forecast (the same fit: with or without the upstream gauges)
   issued every GRID_DAYS in the past, each with the fit of its own year: from the issues of the same season, and from
   the ANALOGUES issues of that season nearest to today by anomaly and trend (a dry, falling river is compared with dry,
   falling rivers). The lower quantiles are the lower of the two, the upper ones the higher; the median is the
   analogues' (their bias).
4. **Calibration** of the lower tail: the distance from the median to the 10 % and 5 % quantiles is widened by the
   factor that made past forecasts of the season fall below them as often as they claim (10 %, 5 %), never narrowed.

Everything a forecast uses was known on its issue date.
"""

import warnings
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from worker.adapters.forecast.series import DailySeries, climatology, doys, last_known
from worker.domain.early_warning import LevelQuantiles

TREND_DAYS = 10
SEASON_DAYS = 30
SEASON_CENTRES = 24  # one fit every ~15 days of the year
GRID_DAYS = 5
ANALOGUES = 60
MIN_FIT_ROWS = 150
MIN_ERRORS = 30
MIN_ANALOGUE_ERRORS = 20
MIN_CLIMATOLOGY_DAYS = 2 * 365
LAST_KNOWN_DAYS = 3
MAX_DAILY_STEP_CM = 100.0  # a larger step between close readings of an upstream gauge is a datum change
RIDGE_SHARE = 0.05
ANCHORS = (1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120)
QUANTILES = (0.05, 0.1, 0.5, 0.9, 0.95)


@dataclass
class _Year:
    """A year's climatology and features (from the readings before it), and its fits by (season, with upstream)."""

    clim: np.ndarray
    anomaly: np.ndarray  # of the last known level: what an issue date knows
    observed: np.ndarray  # of the readings themselves: what a forecast is scored on
    trend: np.ndarray
    upstream: list[np.ndarray]
    fits: dict[tuple[int, bool], np.ndarray]


@dataclass(frozen=True)
class _Upstream:
    """An upstream gauge's readings on the forecaster's days, and the readings a datum jump separates from the one
    before."""

    values: np.ndarray
    jumps: np.ndarray


class _Pool:
    """The past forecasts of one fit (with or without the upstream gauges) on the grid: their errors and, once needed,
    their uncalibrated error quantiles."""

    def __init__(self, errors: np.ndarray, horizons: int) -> None:
        self.errors = errors
        self.raw = np.full((len(errors), horizons, len(QUANTILES)), np.nan)
        self.done = np.zeros(len(errors), dtype=bool)


class RecessionAwareForecaster:
    """Forecasts of the gauge level (cm, current datum) from its daily series and those of upstream gauges."""

    name = "recession_aware"

    def __init__(
        self,
        levels: dict[date, float],
        upstream: dict[str, dict[date, float]] | None = None,
        max_horizon_days: int = 120,
    ) -> None:
        if not levels:
            raise ValueError("the gauge series is empty")
        self.levels = dict(sorted(levels.items()))
        self.upstream_stations = tuple(sorted(upstream or {}))
        self._series = DailySeries.of(self.levels)
        n = len(self._series.values)
        self._known = last_known(self._series.values, LAST_KNOWN_DAYS)
        self._upstream = [self._upstream_series(upstream[code], n) for code in self.upstream_stations]
        self._max_h = max(1, int(max_horizon_days))
        self._anchors = np.array(sorted({a for a in ANCHORS if a < self._max_h} | {self._max_h}), dtype=np.int64)
        self._centres = np.round(np.arange(SEASON_CENTRES) * 365 / SEASON_CENTRES).astype(np.int64)
        self._seasonal_rows = [
            np.flatnonzero(_circular(self._series.doy, centre) <= SEASON_DAYS) for centre in self._centres
        ]
        self._years: dict[int, _Year | None] = {}
        self._grid = np.arange(0, n, GRID_DAYS)
        self._grid_states: np.ndarray | None = None
        self._pools: dict[bool, _Pool] = {}

    # --- The port -----------------------------------------------------------------------------------------------

    def level_on(self, issued: date, max_back_days: int = 3) -> tuple[date, float]:
        """The latest level known on the issue date (up to max_back_days before it)."""
        for k in range(max_back_days + 1):
            day = issued - timedelta(days=k)
            if day in self.levels:
                return day, self.levels[day]
        raise ValueError(f"no gauge level within {max_back_days} days before {issued}")

    def forecast(self, issued: date, horizon_days: int) -> list[LevelQuantiles]:
        """5/10/50/90/95 % quantiles of the level for each day 1..horizon_days after the issue date."""
        if horizon_days > self._max_h:
            raise ValueError(f"forecasts go {self._max_h} days ahead at most, not {horizon_days}")
        i = self._series.index(issued)
        if not 0 <= i < len(self._series.values):
            raise ValueError(f"{issued} is outside the gauge record")
        with_upstream = self._upstream_known(i)
        point = self._point(i, with_upstream)
        if point is None:
            raise ValueError(f"no forecast from {issued}: no level known that day, or too short a record before it")
        offsets = self._calibrated(i, self._offsets(i, with_upstream), with_upstream)
        out = []
        for h in range(1, horizon_days + 1):
            q05, q10, q50, q90, q95 = (round(float(point[h - 1] + e), 1) for e in offsets[h - 1])
            out.append(LevelQuantiles(issued + timedelta(days=h), q10, q50, q90, p05_cm=q05, p95_cm=q95))
        return out

    def uses_upstream(self, issued: date) -> bool:
        """Whether the forecast from `issued` reads the upstream gauges (all of them known that day)."""
        i = self._series.index(issued)
        return 0 <= i < len(self._series.values) and self._upstream_known(i)

    # --- Inputs -------------------------------------------------------------------------------------------------

    def _upstream_series(self, levels: dict[date, float], n: int) -> _Upstream:
        """An upstream gauge's daily readings over the same days, and where its datum jumps: a step of more than
        MAX_DAILY_STEP_CM between readings at most LAST_KNOWN_DAYS apart."""
        values = DailySeries.of(levels, origin=self._series.origin, last=self._series.day(n - 1)).values
        jumps = np.zeros(n, dtype=bool)
        known = np.flatnonzero(np.isfinite(values))
        if len(known) > 1:
            step = np.abs(np.diff(values[known]))
            close = np.diff(known) <= LAST_KNOWN_DAYS
            jumps[known[1:][close & (step > MAX_DAILY_STEP_CM)]] = True
        return _Upstream(values, jumps)

    def _year(self, year: int) -> _Year | None:
        """The year's climatology, features and fits, from the readings before its first day; None when too few."""
        if year in self._years:
            return self._years[year]
        cut = self._series.index(date(year, 1, 1))
        values, day_of_year = self._series.values, self._series.doy
        if cut <= 0 or np.isfinite(values[: max(0, cut)]).sum() < MIN_CLIMATOLOGY_DAYS:
            self._years[year] = None
            return None
        clim = climatology(day_of_year[:cut], values[:cut])
        anomaly = self._known - clim[day_of_year]
        observed = values - clim[day_of_year]
        trend = _trend(anomaly)
        upstream = []
        for gauge in self._upstream:
            before = gauge.values[:cut]
            if np.isfinite(before).sum() < MIN_CLIMATOLOGY_DAYS:
                upstream.append(np.full(len(values), np.nan))
                continue
            u_clim = climatology(day_of_year[:cut], before)
            u_anomaly = last_known(gauge.values, LAST_KNOWN_DAYS) - u_clim[day_of_year]
            upstream.append(_trend(u_anomaly, jumps=gauge.jumps))
        fits = {}
        for k, rows in enumerate(self._seasonal_rows):
            rows = rows[(rows >= TREND_DAYS) & (rows < cut - 1)]
            for with_upstream in (False, True) if upstream else (False,):
                features = [anomaly[rows], trend[rows], *(u[rows] for u in upstream if with_upstream)]
                fits[(k, with_upstream)] = self._fit(np.column_stack(features), rows, anomaly, observed, cut)
        self._years[year] = _Year(clim, anomaly, observed, trend, upstream, fits)
        return self._years[year]

    def _fit(self, x: np.ndarray, rows: np.ndarray, anomaly: np.ndarray, observed: np.ndarray, cut: int) -> np.ndarray:
        """(anchors, 1 + features) coefficients of the change of the anomaly over each anchor horizon; NaN rows where
        the record is too short (persistence)."""
        out = np.full((len(self._anchors), 1 + x.shape[1]), np.nan)
        usable = np.isfinite(x).all(axis=1)
        for a, h in enumerate(self._anchors):
            target_rows = rows + h
            ok = usable & (target_rows < cut)
            target = np.full(len(rows), np.nan)
            target[ok] = observed[target_rows[ok]] - anomaly[rows[ok]]
            ok &= np.isfinite(target)
            if ok.sum() >= MIN_FIT_ROWS:
                out[a] = _ridge(x[ok], target[ok])
        return out

    # --- The forecast -------------------------------------------------------------------------------------------

    def _season(self, i: int) -> int:
        return int(np.argmin(_circular(self._centres, self._series.doy[i])))

    def _upstream_known(self, i: int) -> bool:
        """Whether every upstream trend is known on day i and the year has a fit with them for its season."""
        model = self._year(self._series.day(i).year)
        if model is None or not model.upstream or not np.isfinite(model.trend[i]):
            return False
        if not all(np.isfinite(u[i]) for u in model.upstream):
            return False
        return not np.isnan(model.fits[(self._season(i), True)]).all()

    def _point(self, i: int, with_upstream: bool) -> np.ndarray | None:
        """The forecast level for each day 1..max horizon after day i with or without the upstream gauges; None
        without a level or a climatology, or with the upstream gauges when they are not known that day."""
        model = self._year(self._series.day(i).year)
        if model is None or not np.isfinite(model.anomaly[i]):
            return None
        if with_upstream and not self._upstream_known(i):
            return None
        anomaly, trend = model.anomaly[i], model.trend[i]
        change = np.zeros(len(self._anchors))
        if np.isfinite(trend):
            fit = model.fits[(self._season(i), with_upstream)]
            upstream = [u[i] for u in model.upstream] if with_upstream else []
            features = np.array([1.0, anomaly, trend, *upstream])
            change = np.where(np.isfinite(fit).all(axis=1), np.nan_to_num(fit) @ features, 0.0)
        horizons = np.arange(1, self._max_h + 1)
        future = doys(self._series.day(i + 1), self._max_h)
        return model.clim[future] + anomaly + np.interp(horizons, self._anchors, change)

    def _pool(self, with_upstream: bool) -> _Pool:
        """Observed minus forecast level of every grid issue the fit could forecast (NaN rows for the others)."""
        if with_upstream not in self._pools:
            values = self._series.values
            n = len(values)
            errors = np.full((len(self._grid), self._max_h), np.nan)
            horizons = np.arange(1, self._max_h + 1)
            for r, g in enumerate(self._grid):
                point = self._point(int(g), with_upstream)
                if point is None:
                    continue
                targets = g + horizons
                inside = targets < n
                errors[r, inside] = values[targets[inside]] - point[inside]
            self._pools[with_upstream] = _Pool(errors, self._max_h)
        return self._pools[with_upstream]

    def _states(self) -> np.ndarray:
        """(grid issues, 2): the anomaly and trend known on every grid issue."""
        if self._grid_states is None:
            states = np.full((len(self._grid), 2), np.nan)
            for r, g in enumerate(self._grid):
                model = self._year(self._series.day(int(g)).year)
                if model is not None:
                    states[r] = model.anomaly[g], model.trend[g]
            self._grid_states = states
        return self._grid_states

    def _seasonal(self, i: int) -> np.ndarray:
        """The grid issues before day i within +-SEASON_DAYS of its day of the year."""
        same = _circular(self._series.doy[self._grid], self._series.doy[i]) <= SEASON_DAYS
        return np.flatnonzero((self._grid < i) & same)

    def _offsets(self, i: int, with_upstream: bool) -> np.ndarray:
        """(max horizon, 5) quantiles of the error of a forecast issued on day i, before calibration."""
        pool = self._pool(with_upstream)
        horizons = np.arange(1, self._max_h + 1)
        rows = self._seasonal(i)
        quantiles = _quantiles(_masked(pool.errors[rows], self._grid[rows], horizons, i), MIN_ERRORS)
        missing = np.isnan(quantiles[:, 0])
        if missing.any():  # a season too short: every past issue
            every = np.flatnonzero(self._grid < i)
            anywhere = _quantiles(_masked(pool.errors[every], self._grid[every], horizons, i), 1)
            quantiles[missing] = anywhere[missing]
        if np.isnan(quantiles[:, 0]).any():
            raise ValueError("too short a record: no past forecast error at some horizon")
        analogue = self._analogues(i, rows)
        if analogue is not None:
            near = _quantiles(_masked(pool.errors[analogue], self._grid[analogue], horizons, i), MIN_ANALOGUE_ERRORS)
            found = np.isfinite(near[:, 0])
            quantiles[found, 2] = near[found, 2]
            quantiles[found, :2] = np.minimum(quantiles[found, :2], near[found, :2])
            quantiles[found, 3:] = np.maximum(quantiles[found, 3:], near[found, 3:])
        return np.sort(quantiles, axis=1)

    def _analogues(self, i: int, rows: np.ndarray) -> np.ndarray | None:
        """The ANALOGUES issues of the season nearest to day i by anomaly and trend; None without both."""
        model = self._year(self._series.day(i).year)
        if model is None:
            return None
        state = np.array([model.anomaly[i], model.trend[i]])
        if not np.isfinite(state).all() or len(rows) <= ANALOGUES:
            return None
        states = self._states()[rows]
        ok = np.isfinite(states).all(axis=1)
        if ok.sum() <= ANALOGUES:
            return None
        scale = states[ok].std(axis=0)
        scale[scale == 0] = 1.0
        distance = np.sqrt((((states[ok] - state) / scale) ** 2).sum(axis=1))
        return rows[ok][np.argsort(distance, kind="stable")[:ANALOGUES]]

    def _pool_offsets(self, rows: np.ndarray, with_upstream: bool) -> np.ndarray:
        """(rows, max horizon, 5) uncalibrated error quantiles of these grid issues (NaN where none is possible)."""
        pool = self._pool(with_upstream)
        for r in rows[~pool.done[rows]]:
            try:
                pool.raw[r] = self._offsets(int(self._grid[r]), with_upstream)
            except ValueError:
                pass
            pool.done[r] = True
        return pool.raw[rows]

    def _calibrated(self, i: int, offsets: np.ndarray, with_upstream: bool) -> np.ndarray:
        """The offsets with the lower tail widened as past forecasts of the season needed (never narrowed)."""
        rows = self._seasonal(i)
        if not len(rows):
            return offsets
        pool = self._pool(with_upstream)
        horizons = np.arange(1, self._max_h + 1)
        seen = _masked(pool.errors[rows], self._grid[rows], horizons, i)
        past = self._pool_offsets(rows, with_upstream)
        out = offsets.copy()
        for column, share in ((0, 0.05), (1, 0.1)):
            spread = past[:, :, 2] - past[:, :, column]
            with np.errstate(invalid="ignore", divide="ignore"):
                z = np.where(spread > 0, (past[:, :, 2] - seen) / spread, np.nan)
            widen = _quantiles(z, MIN_ERRORS, levels=(1 - share,))[:, 0]
            factor = np.where(np.isfinite(widen), np.maximum(1.0, widen), 1.0)
            out[:, column] = offsets[:, 2] - factor * (offsets[:, 2] - offsets[:, column])
        out[:, 0] = np.minimum(out[:, 0], out[:, 1])
        return out


def _circular(day_of_year: np.ndarray, centre: int) -> np.ndarray:
    """Days between days of the year, the year wrapping round."""
    d = np.abs(np.asarray(day_of_year) - centre) % 365
    return np.minimum(d, 365 - d)


def _trend(anomaly: np.ndarray, jumps: np.ndarray | None = None) -> np.ndarray:
    """Change of the anomaly per day over the last TREND_DAYS days; NaN where either end is unknown or a datum jump
    (`jumps`) falls within the window."""
    out = np.full(len(anomaly), np.nan)
    out[TREND_DAYS:] = (anomaly[TREND_DAYS:] - anomaly[:-TREND_DAYS]) / TREND_DAYS
    if jumps is not None and jumps.any():
        count = np.concatenate([[0], np.cumsum(jumps)])
        inside = np.zeros(len(anomaly), dtype=bool)
        inside[TREND_DAYS:] = count[TREND_DAYS + 1 :] - count[1:-TREND_DAYS] > 0
        out[inside] = np.nan
    return out


def _ridge(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """[intercept, *coefficients] of y on x, the coefficients shrunk towards zero (persistence)."""
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1.0
    z = (x - mean) / scale
    weights = np.linalg.solve(z.T @ z + RIDGE_SHARE * len(y) * np.eye(x.shape[1]), z.T @ (y - y.mean()))
    coefficients = weights / scale
    return np.concatenate([[y.mean() - coefficients @ mean], coefficients])


def _masked(errors: np.ndarray, issues: np.ndarray, horizons: np.ndarray, i: int) -> np.ndarray:
    """The errors whose target day was known on day i (issue + horizon <= i), NaN otherwise."""
    return np.where(issues[:, None] + horizons[None, :] <= i, errors, np.nan)


def _quantiles(errors: np.ndarray, minimum: int, levels=QUANTILES) -> np.ndarray:
    """(columns, len(levels)) quantiles of each column, NaN for a column with fewer than `minimum` values."""
    out = np.full((errors.shape[1], len(levels)), np.nan)
    if not errors.size:
        return out
    enough = np.isfinite(errors).sum(axis=0) >= max(1, minimum)
    if enough.any():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            out[enough] = np.nanquantile(errors[:, enough], levels, axis=0).T
    return out
