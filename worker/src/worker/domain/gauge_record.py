"""A gauge's long history carried up to its last reading by the backend's telemetry (the early warning,
docs/early-warning.md).

ANA's historical series (HidroSerieHistorica) is the long record the level forecast learns from, but it is published
months late; the backend reads the same station's telemetry every day (DadosHidrometeorologicos, the daily median of
its readings). The telemetry only adds the days after the history's last one: inside the history it would put back
days a history file may have left out on purpose (the readings around a datum change). Telemetry and history are not
always read on the same datum, so the telemetry is moved by their median difference over the most recent days both
have; without enough of them it is taken as it is.
"""

from dataclasses import dataclass
from datetime import date

from worker.domain.level_skill import median

MIN_OVERLAP_DAYS = 10
OVERLAP_DAYS = 60  # the most recent days both have: an older datum change does not move the offset


@dataclass(frozen=True)
class Extension:
    """The history carried forward, and how: `offset_cm` was added to the telemetry (history minus telemetry over
    `overlap_days` days both have; None when there were too few and the telemetry was taken as it is)."""

    levels: dict[date, float]
    added_days: int
    overlap_days: int
    offset_cm: float | None
    spread_cm: float | None  # median absolute deviation of that difference: how well the two agree
    history_until: date | None
    until: date | None


def extend(
    history: dict[date, float],
    telemetry: dict[date, float],
    min_overlap_days: int = MIN_OVERLAP_DAYS,
) -> Extension:
    """The history with the telemetry's days after its last one, moved onto the history's datum."""
    last = max(history) if history else None
    shared = sorted(d for d in telemetry if d in history)[-OVERLAP_DAYS:]
    differences = [history[d] - telemetry[d] for d in shared]
    offset = spread = None
    if len(differences) >= min_overlap_days:
        offset = median(differences)
        spread = median([abs(x - offset) for x in differences])
    shift = offset or 0.0
    added = {d: round(v + shift, 1) for d, v in telemetry.items() if last is None or d > last}
    levels = dict(sorted({**history, **added}.items()))
    return Extension(
        levels=levels,
        added_days=len(added),
        overlap_days=len(differences),
        offset_cm=offset,
        spread_cm=spread,
        history_until=last,
        until=max(levels) if levels else None,
    )
