import json

import numpy as np
import pytest
from factories import area_file, communities
from PIL import Image
from worker.domain.rasters import XY

from river_benchmark import area as areas


def test_the_grid_of_a_circle_is_the_backends():
    # AreaGrid.of for Tefé: the square around the circle rounded to 1e-5 degrees, 0.00018 degree pixels
    grid = areas.grid_of({"circle": {"lon": -64.75, "lat": -3.4, "radius_km": 55}, "step_deg": 0.00018})
    assert grid.bbox == (-65.24494, -3.89742, -64.25506, -2.90258)
    assert (grid.width, grid.height) == (5499, 5527)
    assert grid.origin == XY(-65.24494 + 0.00009, -2.90258 - 0.00009)
    assert grid.step == XY(0.00018, -0.00018)
    assert grid.pixel_m == pytest.approx(20.02, abs=0.01)
    assert grid.circle.radius_km == 55


def test_the_grid_of_a_box_uses_its_bbox():
    grid = areas.grid_of(area_file())
    assert (grid.width, grid.height) == (100, 60)
    assert grid.circle is None


def test_the_method_takes_the_backends_defaults():
    method = areas.method_of(area_file())
    assert method.valid_floor_db == -40.0
    assert method.edge_margin_m == 0
    assert method.speckle.window_m == 60.0
    assert method.water_db_adaptive is None and method.low_water is None and method.sentinel1 is None


def test_the_method_reads_every_optional_block():
    method = areas.method_of(
        area_file(
            water_db_adaptive={"range_db": [-20, -13], "tile_m": 2000, "min_tiles": 5},
            vegetated_water={"hh_min_db": -4, "ratio_min_db": 7, "near_water_m": 1000},
            low_water={"gauge_max_cm": 1200, "seasonal_pct": [30, 90], "patch_radius_m": 60, "veto_radius_m": 20},
            sentinel1={"max_days": 4, "water_db": -18, "weak_db": -16, "land_db": -16},
        )
    )
    assert method.water_db_adaptive.range_db == (-20.0, -13.0)
    assert method.vegetated_water.near_water_m == 1000
    assert method.low_water.seasonal_pct == (30.0, 90.0)
    assert method.sentinel1.level_tolerance_cm == 0
    assert method.sentinel1.max_days == 4


def test_communities_keep_their_access_and_properties():
    geojson = communities(("a", "A", 10, 10, {"osm_ids": ["osm7"], "access": [-64.79, -3.401]}))
    area = areas.from_file(area_file(), geojson)
    (c,) = area.spec.communities
    assert (c.access.lon, c.access.lat) == (-64.79, -3.401)
    assert areas.water_access(c) == (-64.79, -3.401)
    assert area.properties["a"]["osm_ids"] == ["osm7"]


def test_pixel_and_lonlat_are_inverse():
    area = areas.from_file(area_file(), None)
    assert area.pixel(*area.lonlat(12, 34)) == (12, 34)


def test_load_reads_the_area_files_and_the_occurrence(tmp_path):
    file = area_file(communities="box_communities.geojson", occurrence="box_occurrence.png", gauge={"ana_code": "1"})
    (tmp_path / "box.json").write_text(json.dumps(file), encoding="utf-8")
    (tmp_path / "box_communities.geojson").write_text(json.dumps(communities(("a", "A", 1, 1))), encoding="utf-8")
    occ = np.full((60, 100), 255, np.uint8)
    occ[0, 0] = 40
    Image.fromarray(occ).save(tmp_path / "box_occurrence.png")
    area = areas.load("box", str(tmp_path))
    assert area.gauge_code == "1"
    assert [c.id for c in area.spec.communities] == ["a"]
    assert area.occurrence()[0, 0] == 40


def test_an_occurrence_off_the_grid_is_an_error(tmp_path):
    Image.fromarray(np.zeros((5, 5), np.uint8)).save(tmp_path / "o.png")
    area = areas.from_file(area_file(), None, str(tmp_path / "o.png"))
    with pytest.raises(ValueError):
        area.occurrence()


def test_the_real_area_file_loads():
    area = areas.load("tefe")
    assert area.grid.width == 5499
    assert area.spec.method.sentinel1 is not None
    assert len(area.spec.communities) > 0


def test_distance_is_about_a_kilometre_per_hundredth_of_a_degree_of_latitude():
    assert areas.distance_m(0, 0, 0, 0.01) == pytest.approx(1105.7, abs=0.5)


def test_the_method_reads_the_sentinel1_channels_rule():
    method = areas.method_of(
        area_file(
            sentinel1={
                "max_days": 4,
                "water_db": -18,
                "land_db": -16,
                "pixel_m": 10,
                "channels": {"max_dates": 2, "looks": 4.4, "water_db": -18, "weak_db": -16, "min_fraction": 0.5},
            }
        )
    )

    s1 = method.sentinel1
    assert s1.pixel_m == 10
    assert (s1.channels.max_dates, s1.channels.speckle_filter, s1.channels.weak_db) == (2, "none", -16)
    assert (s1.channels.min_patch_m2, s1.channels.max_gap_m, s1.channels.water_db_adaptive) == (0, 0, None)


def test_the_method_reads_the_sentinel1_land_min_fraction():
    s1 = {"max_days": 4, "water_db": -18, "land_db": -16, "pixel_m": 10}

    assert areas.method_of(area_file(sentinel1={**s1, "land_min_fraction": 0.5})).sentinel1.land_min_fraction == 0.5
    assert areas.method_of(area_file(sentinel1=s1)).sentinel1.land_min_fraction is None
