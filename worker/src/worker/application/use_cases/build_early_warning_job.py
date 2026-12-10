"""The `build_early_warning` job: the experimental early warning of an area, built from what the backend sends
(docs/early-warning.md). The same use case as the offline CLI (BuildEarlyWarning), fed from the job instead of files."""

from datetime import date

from worker.application.ports import EarlyWarningModels, RasterSource
from worker.application.use_cases import inputs_of
from worker.application.use_cases.build_early_warning import (
    METHOD_SUMMARY,
    BuildEarlyWarning,
    EarlyWarningRequest,
    ObservedPass,
    carry_on,
    datum_note,
)
from worker.domain.early_warning_job import BuildEarlyWarningInputs
from worker.domain.errors import InvalidJob, InvalidResult
from worker.domain.jobs import Job, JobResult


class BuildEarlyWarningJob:
    """Carries the gauges' histories on with their telemetry, builds the river twin from the occurrence and the
    record's levels, and returns the area's early_warning.json issued on the job's day."""

    def __init__(self, models: EarlyWarningModels, rasters: RasterSource) -> None:
        self._models = models
        self._rasters = rasters

    def execute(self, job: Job) -> JobResult:
        inputs = inputs_of(job, BuildEarlyWarningInputs)
        levels = carry_on(inputs.gauge.station, inputs.gauge.history, inputs.gauge.telemetry)
        upstream = {g.station: carry_on(g.station, g.history, g.telemetry) for g in inputs.upstream}
        first, last = inputs.record
        record = [level for day, level in levels.items() if first <= day <= last]
        if not record:
            raise InvalidJob(f"the gauge has no level between {first} and {last}, the years the occurrence covers")
        if not any(day <= inputs.issued_at for day in levels):
            raise InvalidJob(f"the gauge has no level up to the issue day {inputs.issued_at}")
        occurrence = self._models.occurrence(self._rasters.read(inputs.occurrence), inputs.area.grid)
        river = self._models.river(inputs.area, occurrence, record)
        forecaster = self._models.forecaster(levels, upstream, inputs.forecast_days)
        request = EarlyWarningRequest(
            aoi_id=inputs.area.id,
            station_code=inputs.gauge.station,
            datum_note=datum_note(inputs.gauge.datum_note),
            issued_at=inputs.issued_at,
            hindcast_issues=inputs.hindcast_issues,
            classes=dict(inputs.classes),
            passes=tuple(ObservedPass(o.id, o.day, dict(o.statuses), sensor=o.sensor) for o in inputs.observations),
            record_min_cm=min(record),
            occurrence=occurrence,
            forecast_days=inputs.forecast_days,
            method_summary=METHOD_SUMMARY,
            level_hindcast=inputs.level_hindcast,
        )
        document = BuildEarlyWarning(river, forecaster, baselines=self._models.baselines(levels)).execute(request)
        _check(document, inputs.area.id, inputs.issued_at)
        return JobResult(
            job.id,
            {"areaId": inputs.area.id, "issuedAt": inputs.issued_at.isoformat(), "report": document},
        )


def _check(document: dict, area_id: str, issued_at: date) -> None:
    """The report is about the job's area and day: the backend refuses any other."""
    if document.get("aoi_id") != area_id or document.get("issued_at") != issued_at.isoformat():
        raise InvalidResult(
            f"the report is about {document.get('aoi_id')} on {document.get('issued_at')}, "
            f"the job about {area_id} on {issued_at}"
        )
