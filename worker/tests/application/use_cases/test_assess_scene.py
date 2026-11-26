from dataclasses import replace
from datetime import date

import pytest
from fakes import AREA, FakeRasters, job, ref, route

from worker.application.use_cases.assess_scene import AssessScene
from worker.domain.errors import InvalidResult
from worker.domain.jobs import JobType
from worker.domain.passes import CommunityRoute, RouteStatus, Sentinel1Date
from worker.domain.scenes import AssessSceneInputs, SceneAssessment

DAY = date(2023, 10, 12)
INPUTS = AssessSceneInputs(AREA, Sentinel1Date(DAY, (ref("vv"),)))


class FakeSceneAnalyzer:
    def __init__(self, result: SceneAssessment) -> None:
        self.result = result
        self.calls = []

    def assess(self, inputs, rasters) -> SceneAssessment:
        self.calls.append(inputs)
        return self.result


def scene(**changes) -> SceneAssessment:
    fields = dict(
        date=DAY,
        coverage=0.62,
        water_km2=410.5,
        hub_link=route(RouteStatus.CONNECTED, 400, 0),
        communities=(
            CommunityRoute("uarini", route(RouteStatus.AT_RISK, 40, 0)),
            CommunityRoute("nogueira", route(RouteStatus.NO_DATA, None, None)),
        ),
        seconds=41.2,
    )
    fields.update(changes)
    return SceneAssessment(**fields)


def run(result: SceneAssessment):
    analyzer = FakeSceneAnalyzer(result)
    return AssessScene(analyzer, FakeRasters()).execute(job(INPUTS, JobType.ASSESS_SCENE, job_id="lease-3")), analyzer


def test_returns_the_routes_of_the_scene_as_the_contract_shapes_them_without_rasters():
    result, analyzer = run(scene())

    assert analyzer.calls == [INPUTS]
    assert result.job_id == "lease-3" and result.rasters == {}
    assert result.data == {
        "areaId": "tefe",
        "date": "2023-10-12",
        "coverage": 0.62,
        "waterKm2": 410.5,
        "hubLink": {"status": "connected", "bottleneckM": 400, "distanceToWaterM": 0},
        "communities": [
            {"communityId": "uarini", "status": "at_risk", "bottleneckM": 40, "distanceToWaterM": 0},
            {"communityId": "nogueira", "status": "no_data", "bottleneckM": None, "distanceToWaterM": None},
        ],
        "stats": {"seconds": 41.2},
    }


def test_a_scene_that_saw_nothing_has_no_hub_link():
    result, _ = run(scene(coverage=0.0, hub_link=None, seconds=None))

    assert result.data["hubLink"] is None and result.data["stats"] == {}


@pytest.mark.parametrize(
    "result",
    [
        scene(date=date(2023, 10, 24)),
        scene(communities=(CommunityRoute("uarini", route(RouteStatus.CONNECTED)),)),
    ],
)
def test_a_result_about_another_date_or_missing_a_community_is_refused(result):
    with pytest.raises(InvalidResult):
        run(result)


def test_coverage_is_a_share():
    with pytest.raises(ValueError):
        scene(coverage=1.5)


def test_the_area_must_be_the_jobs():
    other = replace(INPUTS, area=replace(AREA, communities=AREA.communities[:1]))
    analyzer = FakeSceneAnalyzer(scene())

    with pytest.raises(InvalidResult):
        AssessScene(analyzer, FakeRasters()).execute(job(other, JobType.ASSESS_SCENE))
