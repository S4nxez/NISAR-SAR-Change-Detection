"""Builds the experimental early warning of an area (docs/early-warning.md, CONTRACTS.md: early_warning.json).

Runs offline from the CLI. It answers one question: had it existed, how many days ahead would it have warned which
communities were going to lose their water route? Nothing here changes the main record.

Each community's levels start as the river twin's and are then weighed against every observation of the community
(NISAR passes and Sentinel-1 scenes, domain/observed_thresholds.py). A forecast only ever uses the observations made
before its issue date, so the hindcast is never told what it is scored on.
"""

import logging
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from worker.application.ports import LevelForecaster, RiverModel
from worker.application.use_cases.assess_level_forecasts import AssessLevelForecasts, LevelHindcastRequest
from worker.domain.early_warning import (
    Threshold,
    expected_cutoff,
    hindcast,
    status_at,
    synthetic_status,
    warnings_for,
)
from worker.domain.gauge_record import extend
from worker.domain.observed_thresholds import (
    DEFAULT_ERROR_RATES,
    SENSORS,
    LevelBelief,
    Observation,
    ObservedThreshold,
    TwinLevels,
    candidate_levels,
    held_out_levels,
    medians,
    observed_thresholds,
)

log = logging.getLogger(__name__)

SCHEMA_VERSION = "1.2.0"
STEP_CM = 10.0
STATUSES = ("connected", "at_risk", "isolated")
# The sensor whose passes are the main record: the hindcast is scored against what it saw
RECORD_SENSOR = "nisar"

LIMITATIONS = (
    "Width is not depth: a channel wide enough on the radar can still be too shallow for a boat.",
    "The water occurrence ends in 2021, and sediment moves channels: the drying map ages.",
    "Lake Tefé does not always follow the gauge on the Solimões: its level lags and differs.",
    "The hindcast is scored on one dry season of NISAR passes (2026).",
    "Sentinel-1 (C band) sees little under trees and reads wind-roughened water as land: a scene weighs less than a "
    "NISAR pass, but many scenes wrong the same way still move a level.",
    "A hindcast is not a promise: the next drought will not repeat the last one.",
)


# The method in plain words, as the early warning shows it (method.summary)
METHOD_SUMMARY = (
    "Each pixel is dry when the gauge is below the level it was dry at in 1984-2021 (JRC water occurrence against "
    "the gauge record); the routes of the method run on that water at every level, giving each community the level "
    "below which it is at risk or cut off. Those levels are the prior: every NISAR pass and Sentinel-1 scene that "
    "judged the community at a known gauge level updates them, leaving a most likely level and a range. The gauge "
    "forecast carries today's departure from the usual level forward, changed by how fast it is falling and by the "
    "fall already on its way at the gauges upstream; its spread comes from its own past errors in the same season "
    "and in years like this one, widened where they were too sure. It turns those levels into probabilities and an "
    "expected cut-off date."
)


def datum_note(notes: str | None) -> str:
    """How the gauge's levels were put on the current datum, as `gauge.datum_note` says it."""
    return f"Current datum. {notes or 'levels as published'}"


def carry_on(station: str, history: dict[date, float], telemetry: dict[date, float] | None) -> dict[date, float]:
    """A gauge's history carried on to its last telemetry reading (worker.domain.gauge_record): ANA publishes the
    long series months late, the telemetry is a day old. Logs what was added and the datum offset found."""
    if not telemetry:
        log.warning("gauge %s: no telemetry, its history ends on %s", station, max(history, default=None))
        return history
    out = extend(history, telemetry)
    offset = "none (too few shared days)" if out.offset_cm is None else f"{out.offset_cm:+.1f} cm"
    log.info(
        "gauge %s: history to %s, %d telemetry days added to %s; datum offset %s over %d shared days (spread %s)",
        station,
        out.history_until,
        out.added_days,
        out.until,
        offset,
        out.overlap_days,
        "-" if out.spread_cm is None else f"{out.spread_cm:.1f} cm",
    )
    return out.levels


@dataclass(frozen=True)
class ObservedPass:
    """An evaluated NISAR pass or Sentinel-1 scene: the status of each community, and (optionally) its water mask for
    the validation."""

    pass_id: str
    day: date
    statuses: dict[str, str]
    water: Any = None
    valid: Any = None
    sensor: str = RECORD_SENSOR


@dataclass(frozen=True)
class EarlyWarningRequest:
    aoi_id: str
    station_code: str
    datum_note: str
    issued_at: date
    hindcast_issues: tuple[date, ...]
    classes: dict[str, str]
    passes: tuple[ObservedPass, ...]
    record_min_cm: float
    occurrence: Any = None
    horizons: tuple[int, ...] = (7, 14, 30)
    forecast_days: int = 120
    method_summary: str = ""
    extra_limitations: tuple[str, ...] = field(default_factory=tuple)
    # Chance an observation of each sensor reads a community on the wrong side of a level
    error_rates: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_ERROR_RATES))
    # Spread of the prior around the twin's levels; None learns it from the observations
    prior_sd_cm: float | None = None
    # (first, last) issue of the long hindcast of the level forecast, on the communities' cut-off levels; None: none
    level_hindcast: tuple[date, date] | None = None
    level_hindcast_every_days: int = 5


@dataclass(frozen=True)
class _Beliefs:
    """Every monitored community's levels as the observations before a date leave them."""

    by_id: dict[str, ObservedThreshold]
    prior_sd_cm: float
    observations: dict[str, int]


class BuildEarlyWarning:
    def __init__(
        self,
        river: RiverModel,
        forecaster: LevelForecaster,
        clock=lambda: datetime.now(UTC),
        baselines: dict[str, LevelForecaster] | None = None,
    ):
        """`baselines` are the forecasts the long hindcast compares `forecaster` with."""
        self._river = river
        self._forecaster = forecaster
        self._clock = clock
        self._baselines = dict(baselines or {})

    def execute(self, request: EarlyWarningRequest) -> dict[str, Any]:
        monitored = {cid for cid, c in request.classes.items() if c == "monitored"}
        if not request.classes:
            monitored = {cid for p in request.passes for cid in p.statuses}

        issue_levels = [self._forecaster.level_on(d)[1] for d in (request.issued_at, *request.hindcast_issues)]
        top = _ceil_step(max(issue_levels))
        levels = _levels(request.record_min_cm, top)
        thresholds, _ = self._river.thresholds(levels, request.classes, monitored)
        by_id = {t.community_id: t for t in thresholds}
        twin = {
            t.community_id: TwinLevels(t.at_risk_below_cm, t.isolated_below_cm, levels[0], levels[-1], STEP_CM)
            for t in thresholds
            if t.community_class == "monitored"
        }
        observed = self._observations(request.passes, set(twin))
        candidates = self._candidates(levels, observed)
        beliefs = self._beliefs(twin, observed, candidates, request, before=request.issued_at)

        forecast = self._forecaster.forecast(request.issued_at, request.forecast_days)
        cutoffs = sorted({c for b in beliefs.by_id.values() if (c := medians(b.at_risk, b.isolated)[1]) is not None})
        communities = sorted(
            (self._community(t, beliefs.by_id.get(t.community_id), forecast, request) for t in thresholds),
            key=lambda c: (c["expected_cutoff_date"] is None, c["expected_cutoff_date"] or "", c["community_id"]),
        )
        return {
            "schema_version": SCHEMA_VERSION,
            "aoi_id": request.aoi_id,
            "generated_at": self._clock().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "experimental": True,
            "method": {
                "summary": request.method_summary,
                "limitations": [*LIMITATIONS, *request.extra_limitations],
                "level_step_cm": STEP_CM,
                "levels_swept_cm": [levels[0], levels[-1]],
                "occurrence_no_data_share": round(self._river.no_data_share, 4),
                "thresholds": {
                    "prior": "river_twin",
                    "prior_sd_cm": beliefs.prior_sd_cm,
                    "prior_sd_learnt": request.prior_sd_cm is None,
                    "error_rates": dict(request.error_rates),
                    "levels_cm": [candidates[0], candidates[-1]],
                    "observations": beliefs.observations,
                },
                "level_forecast": self._forecast_method(request.issued_at),
            },
            "gauge": {"station_code": request.station_code, "datum_note": request.datum_note},
            "issued_at": request.issued_at.isoformat(),
            "level_forecast": [_quantiles(q) for q in forecast],
            "observed_level": self._observed_level(request.issued_at, request.forecast_days),
            "communities": communities,
            "hindcast": self._hindcast(request, twin, observed, candidates, monitored),
            "validation": self._validation(request, by_id, twin, observed, candidates, beliefs.prior_sd_cm),
            "level_hindcast": self._level_hindcast(request, cutoffs),
        }

    def _forecast_method(self, issued: date) -> dict[str, Any]:
        """Which level forecast this is and, when it reads upstream gauges, whether it could on the issue date."""
        out: dict[str, Any] = {"model": getattr(self._forecaster, "name", type(self._forecaster).__name__)}
        stations = getattr(self._forecaster, "upstream_stations", None)
        if stations is not None:
            out["upstream_stations"] = list(stations)
            out["upstream_on_issue"] = bool(stations) and self._forecaster.uses_upstream(issued)
        return out

    def _level_hindcast(self, request: EarlyWarningRequest, cutoffs: list[float]) -> dict[str, Any] | None:
        """The long hindcast of the level forecast, against the baselines, on the communities' cut-off levels."""
        if request.level_hindcast is None or not cutoffs:
            return None
        first, last = request.level_hindcast
        name = getattr(self._forecaster, "name", "forecast")
        models = {name: self._forecaster, **self._baselines}
        hindcast_request = LevelHindcastRequest(
            first, last, tuple(cutoffs), every_days=request.level_hindcast_every_days
        )
        return AssessLevelForecasts(models, self._forecaster.levels).execute(hindcast_request)

    # --- Observations and the beliefs they leave -------------------------------------------------------------------

    def _observations(self, passes: tuple[ObservedPass, ...], communities: set[str]) -> list[tuple[str, Observation]]:
        """Every judged status of a community with levels, at the gauge level of its day (a day without one is left
        out)."""
        out = []
        for p in sorted(passes, key=lambda p: (p.day, p.pass_id)):
            level = self._level_on(p.day)
            if level is None:
                continue
            for cid, status in sorted(p.statuses.items()):
                if cid in communities and status in STATUSES:
                    out.append((cid, Observation(p.day, level, status, p.sensor)))
        return out

    def _level_on(self, day: date) -> float | None:
        try:
            return self._forecaster.level_on(day, max_back_days=1)[1]
        except ValueError:
            return None

    def _candidates(self, swept: list[float], observed: list[tuple[str, Observation]]) -> tuple[float, ...]:
        """The levels a threshold may take: from the lowest of the levels swept and the observations, to the highest
        level the gauge ever read."""
        lows = [swept[0], *(o.level_cm for _, o in observed)]
        highs = [swept[-1], *self._forecaster.levels.values(), *(o.level_cm for _, o in observed)]
        return candidate_levels(min(lows), max(highs), STEP_CM)

    @staticmethod
    def _beliefs(
        twin: dict[str, TwinLevels],
        observed: list[tuple[str, Observation]],
        candidates: tuple[float, ...],
        request: EarlyWarningRequest,
        before: date,
    ) -> _Beliefs:
        """The beliefs from the observations made before `before` only."""
        by_id: dict[str, list[Observation]] = {}
        counts = {sensor: 0 for sensor in SENSORS}
        for cid, obs in observed:
            if obs.day < before:
                by_id.setdefault(cid, []).append(obs)
                counts[obs.sensor] += 1
        beliefs, sd = observed_thresholds(
            twin, by_id, candidates, error_rates=request.error_rates, prior_sd_cm=request.prior_sd_cm
        )
        return _Beliefs(beliefs, sd, counts)

    # --- The document --------------------------------------------------------------------------------------------

    def _community(
        self, t: Threshold, belief: ObservedThreshold | None, forecast, request: EarlyWarningRequest
    ) -> dict[str, Any]:
        has = belief is not None
        at_risk, isolated = medians(belief.at_risk, belief.isolated) if has else (None, None)
        cutoff = expected_cutoff(isolated, forecast) if has else None
        return {
            "community_id": t.community_id,
            "class": t.community_class,
            "at_risk_below_cm": at_risk,
            "isolated_below_cm": isolated,
            "at_risk_below_range_cm": _range(belief.at_risk) if has else None,
            "isolated_below_range_cm": _range(belief.isolated) if has else None,
            "twin": {"at_risk_below_cm": t.at_risk_below_cm, "isolated_below_cm": t.isolated_below_cm} if has else None,
            "observations": dict(belief.observations) if has else None,
            "bottleneck": None
            if t.bottleneck is None
            else {"location": list(t.bottleneck), "width_class_m": t.bottleneck_width_m},
            "warnings": [
                {"horizon_days": w.horizon_days, "p_at_risk": w.p_at_risk, "p_isolated": w.p_isolated}
                for w in warnings_for(
                    _uncertain(belief.at_risk),
                    _uncertain(belief.isolated),
                    forecast,
                    request.issued_at,
                    request.horizons,
                )
            ]
            if has
            else [],
            "expected_cutoff_date": None if cutoff is None else cutoff.isoformat(),
        }

    def _observed_level(self, issued: date, days: int) -> list[dict[str, Any]]:
        first, last = issued - timedelta(days=days), issued + timedelta(days=days)
        return [
            {"date": d.isoformat(), "level_cm": v} for d, v in self._forecaster.levels.items() if first <= d <= last
        ]

    def _hindcast(
        self,
        request: EarlyWarningRequest,
        twin: dict[str, TwinLevels],
        observed: list[tuple[str, Observation]],
        candidates: tuple[float, ...],
        monitored: set[str],
    ):
        issues = []
        for issued in sorted(request.hindcast_issues):
            forecast = self._forecaster.forecast(issued, request.forecast_days)
            known = self._beliefs(twin, observed, candidates, request, before=issued).by_id
            issues.append(
                (
                    issued,
                    {cid: expected_cutoff(medians(b.at_risk, b.isolated)[1], forecast) for cid, b in known.items()},
                )
            )
        season = [
            p
            for p in request.passes
            if p.sensor == RECORD_SENSOR and request.hindcast_issues and p.day >= min(request.hindcast_issues)
        ]
        seen_isolated: dict[str, date] = {}
        judged: set[str] = set()
        for p in sorted(season, key=lambda p: p.day):
            for cid, status in p.statuses.items():
                if cid not in monitored or status == "no_data":
                    continue
                judged.add(cid)
                if status == "isolated" and cid not in seen_isolated:
                    seen_isolated[cid] = p.day
        result = hindcast(issues, seen_isolated, judged)
        return {
            "issues": [d.isoformat() for d in result.issues],
            "communities": [
                {
                    "community_id": c.community_id,
                    "observed_isolated_on": c.observed_isolated_on.isoformat(),
                    "first_warned_on": None if c.first_warned_on is None else c.first_warned_on.isoformat(),
                    "lead_days": c.lead_days,
                }
                for c in result.cases
            ],
            "misses": list(result.misses),
            "false_alarms": list(result.false_alarms),
            "predicted_cutoffs": result.predicted_cutoffs,
            "summary": {
                "median_lead_days": result.median_lead_days,
                "warned": result.warned,
                "observed": result.observed,
                "false_alarms": len(result.false_alarms),
                "passes": len(season),
            },
        }

    def _validation(
        self,
        request: EarlyWarningRequest,
        by_id: dict[str, Threshold],
        twin: dict[str, TwinLevels],
        observed: list[tuple[str, Observation]],
        candidates: tuple[float, ...],
        prior_sd_cm: float,
    ):
        twin_confusion = _Confusion()
        for cid, obs in observed:
            twin_confusion.add(obs, synthetic_status(obs.level_cm, by_id[cid]))
        held_confusion = _Confusion()
        by_community: dict[str, list[Observation]] = {}
        for cid, obs in observed:
            by_community.setdefault(cid, []).append(obs)
        for _, obs, at_risk, isolated in held_out_levels(
            twin, by_community, candidates, error_rates=request.error_rates, prior_sd_cm=prior_sd_cm
        ):
            held_confusion.add(obs, status_at(obs.level_cm, at_risk, isolated))

        per_pass = []
        iou_sums: dict[str, list[float]] = {}
        for p in sorted(request.passes, key=lambda p: (p.day, p.pass_id)):
            level = self._level_on(p.day)
            if level is None:
                continue
            row: dict[str, Any] = {
                "pass_id": p.pass_id,
                "date": p.day.isoformat(),
                "sensor": p.sensor,
                "level_cm": level,
            }
            if p.water is not None and request.occurrence is not None:
                iou = self._river.mask_iou(level, p.water, p.valid, request.occurrence)
                row["mask_iou"] = iou
                for zone, value in iou.items():
                    if value is not None:
                        iou_sums.setdefault(zone, []).append(value)
            per_pass.append(row)
        return {
            "mask_iou": {zone: round(sum(v) / len(v), 4) for zone, v in iou_sums.items()} or None,
            "status_confusion": twin_confusion.document("observed_vs_synthetic"),
            "threshold_confusion": {
                **held_confusion.document("observed_vs_predicted"),
                "held_out": "each observation, predicted from the community's other observations",
            },
            "passes": per_pass,
        }


class _Confusion:
    """Observed against predicted statuses, overall and by sensor."""

    def __init__(self) -> None:
        self.matrix = {o: {s: 0 for s in STATUSES} for o in STATUSES}
        self.by_sensor = {sensor: [0, 0] for sensor in SENSORS}

    def add(self, obs: Observation, predicted: str) -> None:
        self.matrix[obs.status][predicted] += 1
        self.by_sensor[obs.sensor][0] += obs.status == predicted
        self.by_sensor[obs.sensor][1] += 1

    def document(self, name: str) -> dict[str, Any]:
        agree = sum(self.matrix[s][s] for s in STATUSES)
        total = sum(sum(row.values()) for row in self.matrix.values())
        return {
            name: self.matrix,
            "agreement": round(agree / total, 4) if total else None,
            "agreement_by_sensor": {s: round(a / n, 4) if n else None for s, (a, n) in self.by_sensor.items()},
        }


def _quantiles(q) -> dict[str, Any]:
    """A day of the level forecast; the 5 and 95 % quantiles when the forecaster gives them."""
    out = {"date": q.day.isoformat(), "p10_cm": q.p10_cm, "p50_cm": q.p50_cm, "p90_cm": q.p90_cm}
    if q.p05_cm is not None:
        out["p05_cm"] = q.p05_cm
    if q.p95_cm is not None:
        out["p95_cm"] = q.p95_cm
    return out


def _uncertain(belief: LevelBelief) -> LevelBelief | None:
    """A belief with no chance of any level within the record is no threshold at all."""
    return None if belief.p_never >= 1.0 - 1e-12 else belief


def _range(belief: LevelBelief) -> list[float | None]:
    """The 10-90 % range of a level; None stands for "never" at the low end (or both ends)."""
    low, high = belief.range()
    return [low, high]


def _ceil_step(level: float) -> float:
    return float(int(-(-level // STEP_CM)) * STEP_CM)


def _levels(low: float, high: float) -> list[float]:
    start = float(int(low // STEP_CM) * STEP_CM)
    out = []
    level = start
    while level <= high + 1e-9:
        out.append(round(level, 1))
        level += STEP_CM
    return out
