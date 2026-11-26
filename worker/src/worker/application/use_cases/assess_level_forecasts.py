"""The long hindcast of the level forecast (docs/early-warning.md, "Long hindcast"): every forecaster issued every few
days over decades of the gauge record, each time with only what was known that day, and scored on what a sensitive
warning needs. No radar is involved: the events are the river falling below levels that cut communities off.

- **Falls**: each time the river fell below a level after a month above it, was it warned of in the month before, and
  how many days ahead? This is the detection rate that matters most: a missed fall is a community cut off unwarned.
- **Events by horizon**: from each issue with the river above a level, the forecast's chance that it falls below it
  within 7, 14 and 30 days (the highest chance of any day up to then) against what happened: hits, misses and false
  alarms at several warning probabilities, the Brier score and a reliability table.
- **Quantile coverage**: how often the river ended below the forecast's 5 % and 10 % quantiles (and above the 90 % and
  95 % ones), on every issue and on the issues with the river falling: a forecast that is too sure of itself shows it
  here first.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from worker.application.ports import LevelForecaster
from worker.domain.early_warning import LevelQuantiles, probability_below
from worker.domain.level_skill import brier, contingency, days_between, falls_below, median, reliability


@dataclass(frozen=True)
class LevelHindcastRequest:
    first_issue: date
    last_issue: date
    levels_cm: tuple[float, ...]
    every_days: int = 5
    horizons: tuple[int, ...] = (7, 14, 30)
    probabilities: tuple[float, ...] = (0.1, 0.2, 0.3, 0.5)
    # A fall is warned of by an issue at most this many days before it
    lead_days: int = 30
    # An issue is "falling" when the river is lower than this many days before
    falling_days: int = 10
    # A horizon window with fewer known days than this share, and no fall seen, is not scored
    min_known_share: float = 0.8


class AssessLevelForecasts:
    def __init__(self, models: dict[str, LevelForecaster], observed: dict[date, float]) -> None:
        self._models = dict(models)
        self._observed = dict(observed)

    def execute(self, request: LevelHindcastRequest) -> dict[str, Any]:
        issues = days_between(request.first_issue, request.last_issue, request.every_days)
        levels = tuple(sorted({round(float(x), 1) for x in request.levels_cm}))
        return {
            "issues": {
                "first": request.first_issue.isoformat(),
                "last": request.last_issue.isoformat(),
                "every_days": request.every_days,
                "count": len(issues),
            },
            "levels_cm": list(levels),
            "horizons_days": list(request.horizons),
            "lead_days": request.lead_days,
            "probabilities": list(request.probabilities),
            "models": {name: self._model(model, issues, levels, request) for name, model in self._models.items()},
        }

    def _model(
        self, model: LevelForecaster, issues: list[date], levels: tuple[float, ...], request: LevelHindcastRequest
    ) -> dict[str, Any]:
        reach = max(max(request.horizons), request.lead_days)
        coverage = {h: {"all": _Coverage(), "falling": _Coverage()} for h in request.horizons}
        errors: dict[int, list[float]] = {h: [] for h in request.horizons}
        cases: dict[int, list[tuple[float, bool]]] = {h: [] for h in request.horizons}
        chances: dict[tuple[date, float], list[float]] = {}
        used = 0
        for issued in issues:
            today = self._observed.get(issued)
            if today is None:
                continue
            try:
                forecast = model.forecast(issued, reach)
            except ValueError:
                continue
            used += 1
            before = self._observed.get(issued - timedelta(days=request.falling_days))
            falling = before is not None and today < before
            for h in request.horizons:
                seen = self._observed.get(issued + timedelta(days=h))
                if seen is None:
                    continue
                q = forecast[h - 1]
                coverage[h]["all"].add(seen, q)
                if falling:
                    coverage[h]["falling"].add(seen, q)
                errors[h].append(abs(seen - q.p50_cm))
            for level in levels:
                if today < level:
                    continue  # already below: nothing left to forecast
                running = _running_max([probability_below(level, q) for q in forecast])
                chances[(issued, level)] = running
                for h in request.horizons:
                    window = [self._observed.get(issued + timedelta(days=d)) for d in range(1, h + 1)]
                    known = [v for v in window if v is not None]
                    event = any(v < level for v in known)
                    if event or len(known) >= request.min_known_share * h:
                        cases[h].append((running[h - 1], event))
        return {
            "issues": used,
            "quantile_coverage": {str(h): {k: c.document() for k, c in coverage[h].items()} for h in request.horizons},
            "median_abs_error_cm": {str(h): _round(median(errors[h]), 1) for h in request.horizons},
            "events": {str(h): self._events(cases[h], request) for h in request.horizons},
            "falls": self._falls(chances, issues, levels, request),
        }

    @staticmethod
    def _events(cases: list[tuple[float, bool]], request: LevelHindcastRequest) -> dict[str, Any]:
        events = sum(1 for _, event in cases if event)
        rows = []
        for p in request.probabilities:
            table = contingency(cases, p)
            rows.append(
                {
                    "p": p,
                    "hits": table.hits,
                    "misses": table.misses,
                    "false_alarms": table.false_alarms,
                    "correct_negatives": table.correct_negatives,
                    "pod": _round(table.pod, 4),
                    "far": _round(table.far, 4),
                }
            )
        return {
            "n": len(cases),
            "base_rate": _round(events / len(cases), 4) if cases else None,
            "brier": _round(brier(cases), 4),
            "reliability": reliability(cases),
            "by_probability": rows,
        }

    def _falls(
        self,
        chances: dict[tuple[date, float], list[float]],
        issues: list[date],
        levels: tuple[float, ...],
        request: LevelHindcastRequest,
    ) -> dict[str, Any]:
        """Each fall below a level, warned of (or not) by the issues of the `lead_days` before it."""
        first, last = issues[0] if issues else request.first_issue, request.last_issue + timedelta(days=1)
        falls = [
            (day, level)
            for level in levels
            for day in falls_below(self._observed, level, request.lead_days)
            if first + timedelta(days=request.lead_days) <= day <= last + timedelta(days=request.lead_days)
        ]
        rows = []
        for p in request.probabilities:
            leads = []
            for day, level in falls:
                warned = [
                    (day - issued).days
                    for issued in issues
                    if 0 < (day - issued).days <= request.lead_days
                    and (issued, level) in chances
                    and chances[(issued, level)][(day - issued).days - 1] >= p
                ]
                leads.append(max(warned) if warned else None)
            warned_leads = [lead for lead in leads if lead is not None]
            rows.append(
                {
                    "p": p,
                    "warned": len(warned_leads),
                    "pod": _round(len(warned_leads) / len(falls), 4) if falls else None,
                    "median_lead_days": median(warned_leads),
                    "warned_7_days_ahead": _round(sum(1 for lead in warned_leads if lead >= 7) / len(falls), 4)
                    if falls
                    else None,
                }
            )
        return {"count": len(falls), "by_probability": rows}


class _Coverage:
    """How often the observed level fell outside the forecast's outer quantiles."""

    def __init__(self) -> None:
        self.n = 0
        self.counts = {"below_p05": [0, 0], "below_p10": [0, 0], "above_p90": [0, 0], "above_p95": [0, 0]}

    def add(self, seen: float, q: LevelQuantiles) -> None:
        self.n += 1
        for key, quantile, below in (
            ("below_p05", q.p05_cm, True),
            ("below_p10", q.p10_cm, True),
            ("above_p90", q.p90_cm, False),
            ("above_p95", q.p95_cm, False),
        ):
            if quantile is None:
                continue
            self.counts[key][1] += 1
            self.counts[key][0] += seen < quantile if below else seen > quantile

    def document(self) -> dict[str, Any]:
        return {"n": self.n, **{key: _round(k / n, 4) if n else None for key, (k, n) in self.counts.items()}}


def _running_max(values: list[float]) -> list[float]:
    out, top = [], 0.0
    for v in values:
        top = max(top, v)
        out.append(top)
    return out


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)
