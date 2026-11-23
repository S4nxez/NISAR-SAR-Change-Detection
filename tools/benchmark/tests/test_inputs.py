import numpy as np
import pytest
from factories import area_file, communities
from PIL import Image
from worker.domain.rasters import DType, Unit

from river_benchmark import area as areas
from river_benchmark import rasters
from river_benchmark.inputs import Inputs, NoGranule
from river_benchmark.sources import sentinel1

PASS = {
    "id": "2026-10-11_t161A",
    "date": "2026-10-11",
    "track": 161,
    "direction": "ascending",
    "time_utc": "10:02",
    "granules": [{"name": "G1", "frame": 176}, {"name": "G2", "frame": 177}],
}


def window(name, *_):
    if name == "G2":
        return None  # misses the area
    hh = np.full((4, 5), 0.01, np.float32)
    return {"epsg": 32720, "x0": 1.0, "y0": 2.0, "dx": 20.0, "dy": -20.0, "bands": {"HHHH": hh, "HVHV": hh / 10}}


def test_an_exam_pass_becomes_the_job_the_backend_stages(tmp_path):
    Image.fromarray(np.full((60, 100), 50, np.uint8)).save(tmp_path / "occ.png")
    file = area_file(gauge={"ana_code": "12900001"}, sentinel1={"max_days": 2, "water_db": -18, "land_db": -16})
    area = areas.from_file(file, communities(("a", "A", 1, 1)), str(tmp_path / "occ.png"))
    tile = {"epsg": 32720, "x0": 0.0, "y0": 0.0, "dx": 20.0, "dy": -20.0, "vv": np.ones((3, 3), np.float32)}
    sentinel1.cached_tile("box", str(tmp_path), {"id": "S", "href": "h"}, None, 20.0, lambda: "t", lambda *a: tile)
    path = sentinel1.tile_path("box", str(tmp_path), "S")
    series = {"series": [["2026-10-08", 900.0], ["2026-10-11", 910.0], ["2026-10-20", 950.0]]}

    inputs = Inputs(str(tmp_path), None, window=lambda area_id, bbox, g, *a: window(g["name"]),
                    s1_tiles=lambda *a: {"2026-10-10": [path]})  # fmt: skip
    job, source = inputs.assess_pass(area, PASS, series)

    assert job.pass_info.id == PASS["id"] and job.pass_info.track == 161
    (g,) = job.granules
    assert g.id == "G1" and g.frame == 176 and g.hv is not None
    hh = source.read(g.hh)
    assert hh.meta.unit == Unit.LINEAR_POWER and hh.meta.crs == "EPSG:32720" and hh.meta.dtype == DType.FLOAT32
    assert [d.day.isoformat() for d in job.gauge.days] == ["2026-10-08", "2026-10-11"]
    assert job.occurrence.meta.nodata == 255.0 and source.read(job.occurrence).data[:1] == bytes([50])
    (date,) = job.sentinel1_candidates
    assert date.date.isoformat() == "2026-10-10" and len(date.tiles) == 1


def test_a_pass_with_no_granule_on_the_area_cannot_be_staged(tmp_path):
    area = areas.from_file(area_file(), None)
    inputs = Inputs(str(tmp_path), None, window=lambda *a: None)
    with pytest.raises(NoGranule):
        inputs.assess_pass(area, PASS, None)


def test_a_granule_without_hh_is_left_out_like_one_off_the_area(tmp_path):
    area = areas.from_file(area_file(), None)
    vv_only = {"epsg": 32720, "x0": 1.0, "y0": 2.0, "dx": 20.0, "dy": -20.0, "bands": {}}
    inputs = Inputs(str(tmp_path), None, window=lambda *a: vv_only)
    with pytest.raises(NoGranule):
        inputs.assess_pass(area, PASS, None)


def test_full_resolution_repeats_the_half_resolution_radar():
    from worker.adapters.imaging.arrays import db_raster

    area = areas.from_file(area_file(), None)
    g = area.grid
    half = np.arange(30 * 50, dtype=np.float32).reshape(30, 50)
    full = rasters.full_resolution(db_raster(half, g.origin, g.step, g.crs), g)
    assert full.shape == (60, 100)
    assert full[0, 0] == full[1, 1] == 0 and full[2, 2] == 51
    assert rasters.full_resolution(None, g) is None


def test_sentinel1_is_staged_at_the_pixel_the_area_asks_for(tmp_path):
    file = area_file(sentinel1={"max_days": 2, "water_db": -18, "land_db": -16, "pixel_m": 10})
    area = areas.from_file(file, communities(("a", "A", 1, 1)))
    asked = []

    def tiles(area_id, bbox, pixel_m, *rest):
        asked.append(pixel_m)
        return {}

    Inputs(str(tmp_path), None, window=lambda area_id, bbox, g, *a: window(g["name"]), s1_tiles=tiles).assess_pass(
        area, PASS, None
    )

    assert asked == [10.0]


def test_windows_read_at_another_pixel_are_cached_apart(tmp_path):
    assert sentinel1.tile_path("box", "c", "S").endswith("S.npz")
    assert sentinel1.tile_path("box", "c", "S", 20.02).endswith("S.npz")
    assert sentinel1.tile_path("box", "c", "S", 10.0).endswith("S_10m.npz")


def test_the_water_sentinel1_adds_counts_as_water():
    from worker.adapters.imaging.arrays import class_raster
    from worker.domain.rasters import XY

    codes = np.array([[0, 1, 2, 3, 4, 5, 255]], np.uint8)
    layers = rasters.water_layers(class_raster(codes, XY(0, 0), XY(1, -1), "EPSG:4326"))

    assert layers["water"].tolist() == [[False, True, True, False, True, True, False]]
    assert layers["sentinel1"].tolist() == [[False, False, False, False, True, True, False]]
    assert layers["valid"].tolist() == [[True, True, True, True, True, True, False]]
