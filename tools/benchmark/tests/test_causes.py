import numpy as np
from factories import channel, channel_area

from river_benchmark import causes

RULES = {
    "cloud_near_m": 100,
    "level_change_cm": 20,
    "seasonal_occurrence": [5, 90],
    "permanent_occurrence": 90,
    "swath_edge_m": 40,
    "mixed_px": 1,
    "threshold_margin_db": 1.0,
    "max_bridge_px": 250,
}


def context(shape, **extra):
    ctx = {
        "ref_water": np.zeros(shape, bool),
        "ref_known": np.ones(shape, bool),
        "nisar_valid": np.ones(shape, bool),
        "in_area": np.ones(shape, bool),
        "strong_db": -16.0,
        "weak_db": -14.0,
    }
    ctx.update(extra)
    return ctx


def test_rules_without_inputs_are_empty():
    cond = causes.conditions(context((10, 10)), RULES, 20.0)
    assert not cond["cloud_edge"].any() and not cond["threshold_commission"].any()


def test_a_pixel_takes_the_first_cause_in_order():
    shape = (10, 10)
    cloudy = np.zeros(shape, bool)
    cloudy[0, 0] = True
    hh = np.full(shape, -15.5, np.float32)
    cond = causes.conditions(context(shape, cloudy=cloudy, hh=hh), RULES, 20.0)
    mask = np.zeros(shape, bool)
    mask[0, 1] = mask[9, 9] = True
    codes = causes.pixel_causes("commission", mask, cond)
    assert causes.NAME[codes[0, 1]] == "cloud_edge"
    assert causes.NAME[codes[9, 9]] == "threshold"
    assert causes.cause_counts(codes) == {"cloud_edge": 1, "threshold": 1}
    assert causes.by_family({"cloud_edge": 1, "threshold": 2}) == {"reference": 1, "processing": 2}


def test_bridge_pixels_find_the_fewest_crossings():
    path = np.ones((5, 20), bool)
    free = np.zeros((5, 20), bool)
    free[:, :9] = free[:, 11:] = True  # a two-pixel gap
    starts, ends = np.zeros_like(path), np.zeros_like(path)
    starts[2, 0] = ends[2, 19] = True
    culprits = causes.bridge_pixels(path, free, starts, ends)
    assert culprits.sum() == 2
    assert causes.bridge_pixels(path, path, starts, ends).sum() == 0
    blocked = path.copy()
    blocked[:, 10] = False
    assert causes.bridge_pixels(blocked, free, starts, ends) is None


def test_one_search_serves_every_end_as_separate_searches_would():
    rng = np.random.default_rng(7)
    path = rng.random((40, 60)) < 0.8
    free = path & (rng.random((40, 60)) < 0.6)
    starts = np.zeros_like(path)
    starts[18:22, :3] = True
    ends = []
    for r, c in ((5, 55), (35, 50), (20, 30), (2, 10), (38, 2)):
        e = np.zeros_like(path)
        e[max(0, r - 1) : r + 2, max(0, c - 1) : c + 2] = True
        ends.append(e)
    for order in (ends, ends[::-1]):  # the levels searched for one end never change another's answer
        shared = causes.BridgeSearch(path, free, starts)
        for e in order:
            alone = causes.bridge_pixels(path, free, starts, e)
            got = shared.culprits(e)
            assert (got is None and alone is None) or np.array_equal(got, alone)


def test_a_shared_search_searches_only_as_far_as_asked_and_never_past_max_px():
    path = np.ones((3, 30), bool)
    free = np.zeros_like(path)  # every pixel costs one
    starts, near, far = np.zeros_like(path), np.zeros_like(path), np.zeros_like(path)
    starts[1, 0] = near[1, 3] = far[1, 29] = True
    search = causes.BridgeSearch(path, free, starts, max_px=10)
    assert search.culprits(near).sum() == 3
    assert search.level.max() == 3
    assert search.culprits(far) is None
    assert search.level.max() == 10


def test_case_kinds():
    assert causes.case_kind("connected", "isolated") == "false_route"
    assert causes.case_kind("isolated", "at_risk") == "false_isolated"
    assert causes.case_kind("connected", "at_risk") == "overconfident"
    assert causes.case_kind("at_risk", "connected") == "underconfident"
    assert causes.case_kind("at_risk", "at_risk") is None


def test_a_false_route_is_located_on_the_culprit_pixels():
    area = channel_area()
    nisar = channel()
    ref = nisar.copy()
    ref[:, 60:62] = False  # the reference cuts the channel
    hub = (30, 2, 60.0)
    targets = [area.pixel(c.lon, c.lat) for c in area.spec.communities]
    cond = causes.conditions(context(nisar.shape, ref_water=ref), RULES, area.grid.pixel_m)
    pred = {"east": ["connected", 100, 0], "dry": ["isolated", None, 400]}
    ref_st = {"east": ["isolated", None, 0], "dry": ["isolated", None, 400]}
    (case,) = causes.cases(area, pred, ref_st, nisar, ref, cond, targets, hub, "2026-10-11")
    assert case["community_id"] == "east" and case["kind"] == "false_route"
    assert case["review"] is True
    assert case["culprit_px"] == 2
    col = area.pixel(case["lon"], case["lat"])[1]
    assert col in (60, 61)
    assert "sentinel2" in case["links"] and "sentinel1" not in case["links"]


def test_sites_group_close_cases_and_name_them():
    area = channel_area()
    base = {"kind": "false_route", "cause": "cloud_edge", "review": True, "community": "East", "community_id": "east"}
    lon, lat = area.lonlat(30, 60)
    found = [
        {**base, "pass": "p1", "lon": lon, "lat": lat, "links": {"a": "1"}},
        {**base, "pass": "p2", "lon": lon + 0.001, "lat": lat, "links": {"a": "2"}},
        {**base, "kind": "false_isolated", "pass": "p3", "lon": lon, "lat": lat, "links": {}, "review": False},
    ]
    sites = causes.sites(found, area.spec.communities)
    assert len(sites) == 2
    assert sites[0]["passes"] == ["p1", "p2"] and sites[0]["side"] == "dangerous"
    assert sites[0]["near"] in ("East", "Dry")
