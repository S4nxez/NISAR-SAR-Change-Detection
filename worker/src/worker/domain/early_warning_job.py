"""The inputs of a `build_early_warning` job (api/worker-api.md): everything the backend knows of an area on the
early warning's issue day."""

from dataclasses import dataclass
from datetime import date

from worker.domain.area import AreaSpec
from worker.domain.rasters import RasterRef


@dataclass(frozen=True)
class GaugeRecord:
    """A gauge's long daily history (ANA's published series on the current datum) and the telemetry the backend keeps
    of it, levels in cm by day. `datum_note` says how the history was put on the current datum (None: nothing)."""

    station: str
    datum_note: str | None
    history: dict[date, float]
    telemetry: dict[date, float]


@dataclass(frozen=True)
class JudgedStatuses:
    """The statuses one NISAR pass or Sentinel-1 scene judged (`sensor` nisar or sentinel1), never no_data."""

    id: str
    sensor: str
    day: date
    statuses: dict[str, str]


@dataclass(frozen=True)
class BuildEarlyWarningInputs:
    """The early warning of `area` issued on `issued_at`. `record` is the first and last day of the gauge years the
    occurrence covers; `level_hindcast` the first and last issue of the long hindcast of the level forecast (None: no
    long hindcast)."""

    area: AreaSpec
    occurrence: RasterRef
    issued_at: date
    hindcast_issues: tuple[date, ...]
    record: tuple[date, date]
    forecast_days: int
    level_hindcast: tuple[date, date] | None
    gauge: GaugeRecord
    upstream: tuple[GaugeRecord, ...]
    classes: dict[str, str]
    observations: tuple[JudgedStatuses, ...]
