from worker.application import results
from worker.application.ports import RasterSource, SceneAnalyzer
from worker.application.use_cases import inputs_of
from worker.domain.errors import InvalidResult
from worker.domain.jobs import Job, JobResult
from worker.domain.scenes import AssessSceneInputs


class AssessScene:
    """Judges one Sentinel-1 date of the archive over an area: the route of every community to the hub, as an
    observation for the early warning's thresholds. It returns no raster."""

    def __init__(self, analyzer: SceneAnalyzer, rasters: RasterSource) -> None:
        self._analyzer = analyzer
        self._rasters = rasters

    def execute(self, job: Job) -> JobResult:
        inputs = inputs_of(job, AssessSceneInputs)
        assessment = self._analyzer.assess(inputs, self._rasters)
        if assessment.date != inputs.scene.date:
            raise InvalidResult(f"assessed {assessment.date}, the job is about {inputs.scene.date}")
        expected = sorted(c.id for c in inputs.area.communities)
        if sorted(c.community_id for c in assessment.communities) != expected:
            raise InvalidResult("a scene has one route per community of the area")
        return JobResult(job.id, results.scene_assessment(inputs.area.id, assessment))
