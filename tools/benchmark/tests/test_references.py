import numpy as np
from factories import area_file

from river_benchmark import area as areas
from river_benchmark.references import opera, optical, static_layers


def grid():
    return areas.grid_of(area_file())


def test_otsu_splits_two_classes():
    values = np.concatenate([np.full(100, -0.5), np.full(100, 0.5)])
    assert -0.5 < optical.otsu_threshold(values) < 0.5
    assert np.isnan(optical.otsu_threshold(np.full(10, 0.2)))


def test_clear_mask_keeps_a_margin_around_clouds():
    scl = np.full((20, 20), 4, np.uint8)
    scl[0, 0] = 9
    clear = optical.clear_mask(scl)
    assert not clear[0, 0] and not clear[3, 0] and clear[10, 10]


def test_reflectance_does_not_apply_the_offset_twice():
    asset = {"raster:bands": [{"scale": 0.0001, "offset": -0.1}]}
    assert optical.reflectance(np.array([2000.0]), asset)[0] == np.float32(0.1)
    assert optical.reflectance(np.array([2000.0]), asset, offset_applied=True)[0] == np.float32(0.2)


def test_reference_water_drops_specks():
    mndwi = np.full((20, 20), -0.5, np.float32)
    mndwi[:, :10] = 0.6
    mndwi[15, 15] = 0.6
    water, valid, t = optical.reference_water(mndwi, np.ones((20, 20), bool), np.ones((20, 20), bool))
    assert water[:, :10].all() and not water[15, 15]
    assert -0.2 <= t <= 0.3


def test_the_sentinel2_reference_takes_the_clearest_date(tmp_path, monkeypatch):
    g = grid()
    shape = (g.height, g.width)
    scenes = {
        "2026-10-10": [{"id": "cloudy", "boa_offset_applied": True, "assets": {}}],
        "2026-10-12": [{"id": "clear", "boa_offset_applied": True, "assets": {}}],
    }
    mndwi = np.full(shape, -0.5, np.float32)
    mndwi[:, :30] = 0.5
    monkeypatch.setattr(
        optical, "mosaic_scl", lambda g_, s, read: np.full(shape, 9 if s[0]["id"] == "cloudy" else 4, np.uint8)
    )
    monkeypatch.setattr(optical, "mosaic_date", lambda g_, s, read: (mndwi, np.full(shape, 4, np.uint8)))

    ref = optical.reference_for_pass(
        "box", g, "2026-10-11", np.ones(shape, bool), str(tmp_path), 2, 0.3, lambda *a: scenes
    )
    assert ref["date"] == "2026-10-12" and ref["days_apart"] == 1
    assert ref["water"][:, :30].all() and not ref["cloudy"].any()
    assert (tmp_path / "sentinel2" / "box" / "search_2026-10-11_2d.json").exists()


def test_granules_from_umm_take_the_water_layer():
    items = [
        {
            "umm": {
                "GranuleUR": "G",
                "TemporalExtent": {"RangeDateTime": {"BeginningDateTime": "2026-10-11T14:00:00Z"}},
                "RelatedUrls": [
                    {"Type": "GET DATA", "URL": "https://x/G_B02_BWTR.tif"},
                    {"Type": "GET DATA", "URL": "https://x/G_B01_WTR.tif"},
                ],
            }
        },
        {"umm": {"RelatedUrls": []}},
    ]
    assert opera.granules_from_umm(items) == [{"date": "2026-10-11", "name": "G", "url": "https://x/G_B01_WTR.tif"}]


def test_class_masks_and_mosaic():
    wtr = np.array([0, 1, 2, 3, 255], np.uint8)
    m = opera.class_masks(wtr)
    assert m["water"].tolist() == [False, True, False, False, False]
    assert m["land"].tolist() == [True, False, False, True, False]
    assert m["valid"].tolist() == [True, True, True, True, False]
    assert opera.mosaic([np.array([255, 1], np.uint8), np.array([0, 0], np.uint8)]).tolist() == [0, 1]


def test_the_opera_reference_takes_the_best_covered_date(tmp_path):
    g = grid()
    found = [
        {"date": "2026-10-10", "url": "https://x/a_B01_WTR.tif"},
        {"date": "2026-10-12", "url": "https://x/b_B01_WTR.tif"},
    ]
    for name, value in (("a", 255), ("b", 1)):
        (tmp_path / "opera" / "OPERA_L3_DSWX-HLS_V1").mkdir(parents=True, exist_ok=True)
        (tmp_path / "opera" / "OPERA_L3_DSWX-HLS_V1" / f"{name}_B01_WTR.tif").write_bytes(bytes([value]))

    def read(path, g_):
        with open(path, "rb") as f:
            return np.full((g.height, g.width), f.read()[0], np.uint8)

    in_area = np.ones((g.height, g.width), bool)
    ref = opera.reference_for_pass("dswx_hls", "box", g, "2026-10-11", in_area, str(tmp_path), 2, None, read=read,
                                   search=lambda *a: found)  # fmt: skip
    assert ref["date"] == "2026-10-12" and ref["coverage"] == 1.0 and ref["water"].all()


def test_tiles_of_the_static_maps():
    bbox = (-65.24494, -3.89742, -64.25506, -2.90258)
    assert static_layers.worldcover_tiles(bbox) == ["S06W066", "S03W066"]
    assert static_layers.occurrence_tiles(bbox) == ["70W_0N"]
    wc = np.array([90, 95, 10], np.uint8)
    assert static_layers.optical_blind(wc).tolist() == [True, True, False]


def test_static_layers_are_read_once(tmp_path):
    g = grid()
    calls = []

    def read(url, g_, nodata):
        calls.append(url)
        return np.full((g.height, g.width), 7, np.uint8)

    layers = static_layers.load("box", g, str(tmp_path), read)
    assert (layers["worldcover"] == 7).all() and (layers["occurrence"] == 7).all()
    static_layers.load("box", g, str(tmp_path), read)
    assert len(calls) == 2
