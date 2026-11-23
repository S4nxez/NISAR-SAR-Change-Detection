import json

import numpy as np

from river_benchmark import synthetic
from river_benchmark.area import AREAS_DIR


def test_every_lane_has_its_channel_lake_and_obstacle():
    for i, (name, _, _width, shape, obstacle) in enumerate(synthetic.LANES):
        yc = synthetic.lane_centre(i)
        lake = synthetic.surfaces_at(np.array([4000.0]), np.array([yc]))[0]
        assert lake == synthetic.SURFACE_CODE["water"], name
        if obstacle:
            a, b = synthetic.OBSTACLES[obstacle]
            mid = synthetic.surfaces_at(np.array([(a + b) / 2]), np.array([yc]))[0]
            assert mid == synthetic.SURFACE_CODE[obstacle], name
        elif shape == "straight":
            assert synthetic.surfaces_at(np.array([2000.0]), np.array([yc]))[0] == synthetic.SURFACE_CODE["water"]


def test_speckle_keeps_the_mean():
    rng = np.random.default_rng(0)
    values = synthetic.speckled(np.full(100_000, -10.0), 9, rng)
    assert abs(values.mean() - 0.1) < 0.002


def test_the_scene_area_keeps_the_method_and_drops_the_real_inputs():
    with open(f"{AREAS_DIR}/tefe.json", encoding="utf-8") as f:
        base = json.load(f)
    area, _ = synthetic.scene_area(base)
    assert area.grid.circle is None and area.occurrence_path is None
    assert area.spec.method.sentinel1 is None and area.spec.method.low_water is None
    assert area.spec.method.water_db == base["water_db"]
    assert [c.id for c in area.spec.communities] == [lane[0] for lane in synthetic.LANES]


def test_the_worker_judges_the_scene_and_every_lane_is_graded():
    with open(f"{AREAS_DIR}/tefe.json", encoding="utf-8") as f:
        base = json.load(f)
    result = synthetic.run(base, 9, [1])
    assert sum(result["totals"].values()) == len(synthetic.LANES)
    assert result["totals"]["no_data"] == 0
    # wide clean channels are the method's easy case: they must stay right whatever else changes
    assert result["lanes"]["channel_400m"]["grades"] == {"correct": 1}
    assert result["surfaces"]["water"]["as_water"] > 0.9
