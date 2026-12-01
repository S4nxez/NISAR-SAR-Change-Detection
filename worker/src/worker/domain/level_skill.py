"""How good a level forecast is at warning that the river will fall below a level (the long hindcast,
docs/early-warning.md): pure arithmetic on (forecast probability, what happened) pairs.

A warning that must not miss a cut-off is judged first by its detection rate (POD: the share of the falls it
warned of), then by its false alarms, and by whether its probabilities mean what they say (reliability).
"""

from dataclasses import dataclass
from datetime import date, timedelta

# Bins of forecast probability for the reliability table
RELIABILITY_EDGES = (0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0)


@dataclass(frozen=True)
class Contingency:
    """Warnings (probability at or above a threshold) against what happened."""

    hits: int
    misses: int
    false_alarms: int
    correct_negatives: int

    @property
    def pod(self) -> float | None:
        """Probability of detection: the share of the falls that were warned of."""
        events = self.hits + self.misses
        return self.hits / events if events else None

    @property
    def far(self) -> float | None:
        """False alarm ratio: the share of the warnings that came to nothing."""
        warnings = self.hits + self.false_alarms
        return self.false_alarms / warnings if warnings else None


def contingency(cases: list[tuple[float, bool]], threshold: float) -> Contingency:
    """Each case is (forecast probability, whether the event happened); a warning is a probability >= threshold."""
    hits = sum(1 for p, event in cases if event and p >= threshold)
    misses = sum(1 for p, event in cases if event and p < threshold)
    false_alarms = sum(1 for p, event in cases if not event and p >= threshold)
    return Contingency(hits, misses, false_alarms, len(cases) - hits - misses - false_alarms)


def brier(cases: list[tuple[float, bool]]) -> float | None:
    """Mean squared difference between the probability and the outcome (0 is perfect)."""
    if not cases:
        return None
    return sum((p - (1.0 if event else 0.0)) ** 2 for p, event in cases) / len(cases)


def reliability(cases: list[tuple[float, bool]], edges: tuple[float, ...] = RELIABILITY_EDGES) -> list[dict]:
    """Per bin of probability: how many cases, their mean probability and how often the event happened. A reliable
    forecast's events happen about as often as it says."""
    out = []
    for low, high in zip(edges, edges[1:], strict=False):
        last = high == edges[-1]
        inside = [(p, event) for p, event in cases if low <= p < high or (last and p == high)]
        out.append(
            {
                "p_from": low,
                "p_to": high,
                "n": len(inside),
                "forecast": round(sum(p for p, _ in inside) / len(inside), 4) if inside else None,
                "observed": round(sum(1 for _, event in inside if event) / len(inside), 4) if inside else None,
            }
        )
    return out


def falls_below(levels: dict[date, float], level_cm: float, settled_days: int = 30) -> list[date]:
    """The days the river fell below `level_cm` after at least `settled_days` read at or above it: the start of each
    low-water episode, each one a cut-off the forecast had to see coming."""
    out = []
    above_since: date | None = None
    previous: date | None = None
    for day in sorted(levels):
        level = levels[day]
        if previous is None or (day - previous).days > 1:
            above_since = None  # a gap breaks the run: unknown whether it stayed above
        if level >= level_cm:
            above_since = above_since or day
        else:
            if above_since is not None and (day - above_since).days >= settled_days:
                out.append(day)
            above_since = None
        previous = day
    return out


def median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    mid = len(ordered) // 2
    return float(ordered[mid]) if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def days_between(first: date, last: date, every_days: int) -> list[date]:
    out = []
    day = first
    while day <= last:
        out.append(day)
        day += timedelta(days=every_days)
    return out
