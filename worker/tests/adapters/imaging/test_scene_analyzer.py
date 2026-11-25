"""A Sentinel-1 date judged on its own, against synthetic VV tiles on a small grid of 20 m pixels."""

from dataclasses import replace
from datetime import date

import numpy as np
import pytest
from fakes import FakeRasters

from worker.adapters.imaging.scene_analyzer import Sentinel1SceneAnalyzer
from worker.domain.area import AreaGrid, AreaSpec, Community, Method, Sentinel1Method, Speckle, Target
from worker.domain.errors import InvalidJob
from worker.domain.passes import RouteStatus, Sentinel1Date
from worker.domain.rasters import XY, DType, Raster, RasterMeta, RasterRef, Unit
from worker.domain.scenes import AssessSceneInputs

# 300 x 200 px of 0.0002 degrees; the tiles are in "metres" = degrees x 100 000 (20 m pixels)
GRID = AreaGrid("EPSG:4326", 300, 200, XY(-64.7999, -3.4001), XY(0.0002, -0.0002), 20.0, (-64.8, -3.44, -64.74, -3.4))
METHOD = Method(
    access_radius_m=400,
    min_coverage=0.8,
    min_coverage_shown=0.05,
    valid_floor_db=-40,
    edge_margin_m=0,
    water_db=-15,
    water_db_weak=None,
    water_db_adaptive=None,
    speckle=Speckle("box", None, 60),
    widths_m=(40, 60, 100, 200, 400),
    safe_width_m=60,
    vegetated_water=None,
    low_water=None,
    sentinel1=Sentinel1Method(max_days=4, level_tolerance_cm=30, water_db=-18.0, weak_db=-16.0, land_db=-16.0),
)
AREA = AreaSpec(
    id="test",
    name="Test area",
    grid=GRID,
    hub=Target("Hub", -64.79, -3.42, 200),
    river=Target("River", -64.795, -3.405, 200),
    communities=(
        Community("on_the_river", "On the river", "village", -64.785, -3.43),
        Community("inland", "Inland", "village", -64.745, -3.42),
    ),
    method=METHOD,
)
DAY = date(2024, 10, 9)


def to_degrees(x, y):
    return np.asarray(x) / 100_000.0, np.asarray(y) / 100_000.0


def factory(_source: str, _target: str):
    return to_degrees


def vv(href: str, west_db: float | None, east_db: float | None, split_col: int = 150) -> tuple[RasterRef, Raster]:
    """A VV tile in linear power over the whole grid: one value west of a column, another east of it (None: no data
    there, -32768 as the product writes it)."""
    values = np.full((200, 300), -32768.0, np.float32)
    if west_db is not None:
        values[:, :split_col] = 10 ** (west_db / 10)
    if east_db is not None:
        values[:, split_col:] = 10 ** (east_db / 10)
    meta = RasterMeta(
        300, 200, DType.FLOAT32, -32768.0, Unit.LINEAR_POWER, "EPSG:32720", XY(-6479990.0, -340010.0), XY(20.0, -20.0)
    )
    return RasterRef(f"/internal/worker/rasters/{href}", meta), Raster(meta, values.tobytes())


def assess(*tiles, area: AreaSpec = AREA):
    inputs = AssessSceneInputs(area, Sentinel1Date(DAY, tuple(ref for ref, _ in tiles)))
    rasters = FakeRasters({ref.href: raster for ref, raster in tiles})
    return Sentinel1SceneAnalyzer(factory, clock=iter([10.0, 12.5]).__next__).assess(inputs, rasters)


def statuses(result) -> dict[str, RouteStatus]:
    return {c.community_id: c.route.status for c in result.communities}


def test_water_in_the_west_links_the_community_on_the_river_and_leaves_the_inland_one_cut_off():
    result = assess(vv("a", -22.0, -6.0))

    assert result.date == DAY and result.coverage == pytest.approx(1.0)
    assert statuses(result) == {"on_the_river": RouteStatus.CONNECTED, "inland": RouteStatus.ISOLATED}
    assert result.hub_link.status == RouteStatus.CONNECTED
    assert result.water_km2 == pytest.approx(150 * 200 * 0.0004, rel=0.05)
    assert result.seconds == 2.5


def test_a_drained_bed_bright_in_c_band_is_land():
    # -10 dB everywhere: mud and land alike, no water at all
    result = assess(vv("a", -10.0, -10.0))

    assert statuses(result) == {"on_the_river": RouteStatus.ISOLATED, "inland": RouteStatus.ISOLATED}
    assert result.water_km2 == 0


def test_where_the_scene_saw_nothing_a_route_is_no_data():
    # Water in the west, nothing seen in the east: the inland community has no coverage around it
    result = assess(vv("a", -22.0, None))

    assert result.coverage == pytest.approx(0.5, abs=0.01)
    assert statuses(result) == {"on_the_river": RouteStatus.CONNECTED, "inland": RouteStatus.NO_DATA}


def test_a_scene_that_saw_none_of_the_area_has_every_route_as_no_data():
    result = assess(vv("a", None, None))

    assert result.coverage == 0.0 and result.hub_link is None
    assert set(statuses(result).values()) == {RouteStatus.NO_DATA}


def test_the_first_tile_with_data_wins():
    result = assess(vv("dry", -6.0, None), vv("wet", -22.0, -22.0))

    # the west is the first tile's land, the east the second tile's water
    assert statuses(result)["on_the_river"] == RouteStatus.ISOLATED


def test_an_area_without_a_sentinel1_method_cannot_judge_a_scene():
    with pytest.raises(InvalidJob):
        assess(vv("a", -22.0, -6.0), area=replace(AREA, method=replace(METHOD, sentinel1=None)))
