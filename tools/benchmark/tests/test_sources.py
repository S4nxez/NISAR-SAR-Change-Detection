import datetime as dt
import json

import numpy as np
import pytest

from river_benchmark.sources import cache, gauge, nisar, sentinel1, windows


def test_product_window_in_lonlat_holds_the_box_plus_the_pad():
    # a 0.001 degree product grid starting at (-65, -3), first pixel centre at the origin
    r0, r1, c0, c1 = windows.product_window((-64.9, -3.2, -64.8, -3.1), 4326, -65.0, -3.0, 0.001, -0.001, 1000, 1000, 8)
    # the box spans columns and rows 100 to 200, plus 8 pixels of pad on every side (floor and ceil of the edges)
    assert c0 in (91, 92) and c1 == 209
    assert r0 in (91, 92) and r1 in (209, 210)


def test_product_window_is_empty_off_the_product():
    r0, r1, c0, c1 = windows.product_window((10, 10, 11, 11), 4326, -65.0, -3.0, 0.001, -0.001, 100, 100, 8)
    assert r1 <= r0 or c1 <= c0


def test_projected_range_of_a_utm_box():
    x0, y0, x1, y1 = windows.projected_range((-64.80, -3.42, -64.78, -3.40), 32720)
    assert 300_000 < x0 < x1 < 400_000 and 9_600_000 < y0 < y1 < 9_700_000


def feature(name, collection="NISAR_L2_GCOV_BETA_V1"):
    return {"properties": {"fileName": name, "url": "https://x/" + name, "collectionName": collection}}


def test_group_passes_keeps_the_best_granule_of_every_frame():
    beta = "NISAR_L2_PR_GCOV_033_161_A_176_2005_DHDH_A_20261023T100258_20261023T100332_X05009_N_F_J_001.h5"
    final = beta.replace("_001.h5", "_002.h5")
    other = "NISAR_L2_PR_GCOV_033_161_A_177_4005_SHSH_A_20261023T100330_20261023T100404_X05009_N_F_J_001.h5"
    passes = nisar.group_passes([feature(beta), feature(final, "NISAR_L2_GCOV_V1"), feature(other)])
    (p,) = passes.values()
    assert p["id"] == "2026-10-23_t161A" and p["direction"] == "ascending" and p["time_utc"] == "10:02"
    assert [g["name"] for g in p["granules"]] == [final, other]


def test_unusable_modes_are_dropped():
    assert nisar.granule_rank({"mode": "0005", "pol": "QPQP", "collection": "x"}) is None


def test_frozen_passes_are_searched_once(tmp_path):
    calls = []

    def search(bbox):
        calls.append(bbox)
        return {"b": {"id": "b", "date": "2026-01-02"}, "a": {"id": "a", "date": "2026-01-01"}}

    assert [p["id"] for p in nisar.frozen_passes("x", (0, 0, 1, 1), ["b", "a"], str(tmp_path), search)] == ["a", "b"]
    nisar.frozen_passes("x", (0, 0, 1, 1), ["a"], str(tmp_path), search)
    assert len(calls) == 1
    with pytest.raises(SystemExit):
        nisar.frozen_passes("x", (0, 0, 1, 1), ["c"], str(tmp_path), search)


def test_windows_round_trip_in_the_former_cache_format(tmp_path):
    path = nisar.window_path("tefe", (-65.24494, -3.89742, -64.25506, -2.90258), {"name": "G.h5"}, str(tmp_path))
    assert path.replace("\\", "/").endswith("windows/tefe_m65.24494_m3.89742_m64.25506_m2.90258/G.npz")
    hh = np.ones((3, 4), np.float32)
    nisar.save_window(path, {"epsg": 32720, "x0": 1.0, "y0": 2.0, "dx": 20.0, "dy": -20.0, "bands": {"HHHH": hh}})
    w = nisar.load_window(path)
    assert (w["epsg"], w["x0"], w["dy"]) == (32720, 1.0, -20.0) and w["bands"]["HHHH"].shape == (3, 4)
    nisar.save_window(path, None)
    assert nisar.load_window(path) is None


def test_a_missing_window_needs_the_token(tmp_path):
    with pytest.raises(SystemExit):
        nisar.granule_window("x", (0, 0, 1, 1), {"name": "G.h5", "url": "u"}, str(tmp_path), None)
    w = nisar.granule_window("x", (0, 0, 1, 1), {"name": "G.h5", "url": "u"}, str(tmp_path), "t", lambda *a: None)
    assert w is None


def test_overview_for_takes_the_coarsest_level_not_larger_than_the_pixel():
    assert sentinel1.overview_for(10000, 10.0, [2, 4, 8], 20.02) == 1
    assert sentinel1.overview_for(10000, 10.0, [2, 4, 8], 9.0) == 0
    assert sentinel1.overview_for(10000, 10.0, [2, 4, 8], 100.0) == 3


def test_pass_tiles_keep_the_order_and_skip_empty_scenes(tmp_path):
    scenes = [
        {"id": "s1", "date": "2026-10-10", "href": "h1"},
        {"id": "s2", "date": "2026-10-10", "href": "h2"},
        {"id": "s3", "date": "2026-10-12", "href": "h3"},
    ]
    reads = []

    def read(url, bbox, pixel_m):
        reads.append(url)
        if url.startswith("h2"):
            return None
        return {"epsg": 32720, "x0": 0.0, "y0": 0.0, "dx": 20.0, "dy": -20.0, "vv": np.ones((2, 2), np.float32)}

    def call():
        return sentinel1.pass_tiles("x", (0, 0, 1, 1), 20.0, dt.date(2026, 10, 11), 4, str(tmp_path), read,
                                    lambda *a: scenes, lambda: "tok")  # fmt: skip

    tiles = call()
    assert list(tiles) == ["2026-10-10", "2026-10-12"]
    assert len(tiles["2026-10-10"]) == 1
    assert reads == ["h1?tok", "h2?tok", "h3?tok"]
    call()
    assert len(reads) == 3  # the second run reads the cache only
    assert sentinel1.load_tile(tiles["2026-10-12"][0])["vv"].shape == (2, 2)


def test_signed_appends_the_token():
    assert sentinel1.signed("https://a/b.tif", "st=1") == "https://a/b.tif?st=1"
    assert sentinel1.signed("https://a/b.tif?x=1", "st=1") == "https://a/b.tif?x=1&st=1"


def test_gauge_parse_takes_the_daily_median():
    row = "<DadosHidrometereologicos><DataHora>{}</DataHora><Nivel>{}</Nivel></DadosHidrometereologicos>"
    rows = [("2026-10-01 10:00", "100"), ("2026-10-01 11:00", "110"), ("2026-10-02 10:00", "")]
    xml = ("<r>" + "".join(row.format(*r) for r in rows) + "</r>").encode()
    assert gauge.parse(xml) == {"2026-10-01": 105.0}


def test_pass_gauge_carries_the_days_around_the_pass():
    series = {"series": [["2026-10-0" + str(d), 100.0 + d] for d in range(1, 10)]}
    g = gauge.pass_gauge(series, "12900001", dt.date(2026, 10, 5), 2)
    assert [d.day.day for d in g.days] == [3, 4, 5, 6, 7]
    assert gauge.pass_gauge(series, None, dt.date(2026, 10, 5), 2) is None
    assert gauge.level_on(series, dt.date(2026, 10, 5)) == 105.0
    assert gauge.level_on(None, dt.date(2026, 10, 5)) is None


def test_series_for_uses_the_cache_when_it_covers_the_dates(tmp_path):
    series = {"source": "s", "series": [["2026-01-01", 1.0], ["2026-12-31", 2.0]]}
    (tmp_path / "gauge_box.json").write_text(json.dumps(series), encoding="utf-8")

    def get(*args, **kwargs):
        raise AssertionError("no network")

    file = {"id": "box", "gauge": {"ana_code": "1"}}
    assert gauge.series_for(file, str(tmp_path), dt.date(2026, 2, 1), dt.date(2026, 3, 1), get) == series
    assert gauge.series_for({"id": "box"}, str(tmp_path), dt.date(2026, 2, 1), dt.date(2026, 3, 1), get) is None


def test_cached_npz_builds_once(tmp_path):
    calls = []

    def build():
        calls.append(1)
        return {"a": np.arange(3)}

    path = str(tmp_path / "x" / "a.npz")
    assert cache.cached_npz(path, build)["a"].tolist() == [0, 1, 2]
    cache.cached_npz(path, build)
    assert len(calls) == 1


def test_earthdata_token_from_the_environment():
    assert cache.earthdata_token({"EARTHDATA_TOKEN": " t "}) == "t"
