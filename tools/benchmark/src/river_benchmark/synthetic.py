"""Synthetic part of the exam: radar scenes whose answer is known, judged by the worker as a real pass.

The scene is a set of horizontal lanes on a 20 m UTM grid (like a GCOV product over Tefé). A wide river with the hub
runs along the west edge; in every lane a channel leaves the river eastwards and ends in a small lake with one
community. Each lane tests one thing (LANES). The backscatter of every surface (SURFACES, HH and HV in dB) is an
assumption taken from L-band literature for the Amazon floodplain (see docs/river-monitor-benchmark.md); speckle is
gamma distributed with the number of looks of the exam.

The scene goes to the worker as the granule window of an assess_pass job, on an area with the method parameters of
the real area: whatever the worker of this checkout does (filter, threshold, classes, routes) is what gets graded.
The synthetic area has no gauge, no occurrence and no Sentinel-1, so the low-water rule is off: the `mud_bar` lane
measures the bare L-band method.
"""

import datetime as dt

import numpy as np
from pyproj import Transformer
from worker.adapters.imaging.pass_analyzer import RadarPassAnalyzer
from worker.domain.passes import AssessPassInputs, Granule, PassInfo
from worker.domain.rasters import XY, Unit

from river_benchmark.area import Area, from_file
from river_benchmark.rasters import MemoryRasters, meta, water_layers
from river_benchmark.scoring import grade

EPSG = 32720  # UTM 20S, the projection of the GCOV products over Tefé
PIXEL_M = 20.0
SURFACES = {  # mean HH, HV backscatter (dB)
    "forest": (-7.0, -12.5),
    "water": (-23.0, -30.0),
    "wind": (-13.0, -26.0),  # wind-roughened open water
    "flooded_vegetation": (-1.0, -9.5),  # double bounce: brighter HH than dry forest, HV only a little brighter
    "mud": (-17.0, -27.0),  # smooth wet mud or sand bar
}
SURFACE_CODE = {name: i for i, name in enumerate(SURFACES)}
# name, expected status (scoring.grade), channel width (m), shape, obstacle across the channel or None
LANES = [
    ("channel_20m", "narrow", 20, "straight", None),
    ("channel_40m", "narrow", 40, "straight", None),
    ("channel_60m", "connected", 60, "straight", None),
    ("channel_100m", "connected", 100, "straight", None),
    ("channel_200m", "connected", 200, "straight", None),
    ("zigzag_100m", "connected", 100, "zigzag", None),
    ("vegetation_block", "isolated", 200, "straight", "flooded_vegetation"),
    ("mud_bar", "isolated", 200, "straight", "mud"),
    ("wind_stretch", "connected", 200, "straight", "wind"),
    ("channel_400m", "connected", 400, "straight", None),
]
LANE_M = 600.0
MARGIN_M = 300.0
RIVER = (100.0, 700.0)  # x range of the river from the west edge (m)
CHANNEL = (700.0, 3700.0)  # x range of every channel
LAKE = (3700.0, 4300.0, 200.0)  # x range and half height of every lake
COMMUNITY_X = 4000.0
OBSTACLES = {"flooded_vegetation": (1800.0, 2200.0), "mud": (1850.0, 2150.0), "wind": (1600.0, 2400.0)}
ZIGZAG_STEP = 300.0  # 45 degree legs of 300 m
ORIGIN_LONLAT = (-64.80, -3.40)


def scene_size() -> tuple[float, float]:
    """(width_m, height_m) of the scene."""
    return LAKE[1] + 300.0, 2 * MARGIN_M + LANE_M * len(LANES)


def lane_centre(i: int) -> float:
    """y of lane i, metres south of the north edge."""
    return MARGIN_M + LANE_M * (i + 0.5)


def segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))


def zigzag_points(yc: float) -> list[tuple[float, float]]:
    xs = np.arange(CHANNEL[0], CHANNEL[1] + ZIGZAG_STEP, ZIGZAG_STEP)
    ys = yc + np.where(np.arange(len(xs)) % 2 == 0, -ZIGZAG_STEP / 2, ZIGZAG_STEP / 2)
    return list(zip(xs, ys, strict=True))


def surfaces_at(e: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Surface code at points e metres east of the west edge and s metres south of the north edge."""
    out = np.full(np.shape(e), SURFACE_CODE["forest"], np.uint8)
    out[(e >= RIVER[0]) & (e < RIVER[1])] = SURFACE_CODE["water"]
    for i, (_, _, width, shape, obstacle) in enumerate(LANES):
        yc = lane_centre(i)
        if shape == "straight":
            channel = (e >= CHANNEL[0] - PIXEL_M) & (e < CHANNEL[1]) & (np.abs(s - yc) <= width / 2)
        else:
            pts = zigzag_points(yc)
            d = np.min([segment_distance(e, s, *a, *b) for a, b in zip(pts[:-1], pts[1:], strict=True)], axis=0)
            channel = (d <= width / 2) & (e >= CHANNEL[0] - PIXEL_M) & (e < CHANNEL[1] + width)
        out[channel] = SURFACE_CODE["water"]
        out[(e >= LAKE[0]) & (e < LAKE[1]) & (np.abs(s - yc) <= LAKE[2])] = SURFACE_CODE["water"]
        if obstacle:
            a, b = OBSTACLES[obstacle]
            out[channel & (e >= a) & (e < b)] = SURFACE_CODE[obstacle]
    return out


def speckled(mean_db: np.ndarray, looks: float, rng: np.random.Generator) -> np.ndarray:
    """Linear power with gamma speckle of `looks` looks around the mean (dB)."""
    mean = np.power(10.0, mean_db / 10.0)
    return (rng.gamma(looks, 1.0 / looks, size=mean.shape) * mean).astype(np.float32)


def scene_area(base: dict, origin_lonlat=ORIGIN_LONLAT) -> tuple[Area, tuple[float, float]]:
    """The synthetic area: the method parameters of the real area file on a box that covers the scene, with its own
    hub, river, one community per lane and a short access radius (lanes are only LANE_M apart). Gauge, occurrence and
    Sentinel-1 are left out: the scene simulates NISAR only."""
    to_ll = Transformer.from_crs(EPSG, 4326, always_xy=True)
    to_xy = Transformer.from_crs(4326, EPSG, always_xy=True)
    x0, y0 = to_xy.transform(*origin_lonlat)
    w, h = scene_size()
    lon0, lat1 = origin_lonlat
    lon1, _ = to_ll.transform(x0 + w, y0)
    _, lat0 = to_ll.transform(x0, y0 - h)
    hub_lon, hub_lat = to_ll.transform(x0 + sum(RIVER) / 2, y0 - h / 2)
    drop = ("circle", "gauge", "sentinel1", "occurrence", "low_water", "communities")
    file = {k: v for k, v in base.items() if k not in drop}
    file.update(
        id="synthetic",
        name="Synthetic lanes",
        bbox=[lon0, round(lat0, 6), round(lon1, 6), lat1],
        hub={"name": "Hub", "lon": hub_lon, "lat": hub_lat, "radius_m": 250},
        river={"name": "River", "lon": hub_lon, "lat": hub_lat, "radius_m": 250},
        access_radius_m=150,
    )
    features = []
    for i, (name, *_rest) in enumerate(LANES):
        lon, lat = to_ll.transform(x0 + COMMUNITY_X, y0 - lane_centre(i))
        features.append(
            {
                "type": "Feature",
                "properties": {"id": name, "name": name, "place": "hamlet"},
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
            }
        )
    return from_file(file, {"type": "FeatureCollection", "features": features}), (x0, y0)


def product_window(origin_xy, looks: float, seed: int) -> dict:
    """The scene with speckle as a granule window: a 20 m grid that covers the scene plus 1 km."""
    x0, y0 = origin_xy
    w, h = scene_size()
    pad = 1000.0
    xs = np.arange(x0 - pad, x0 + w + pad, PIXEL_M) + PIXEL_M / 2
    ys = np.arange(y0 + pad, y0 - h - pad, -PIXEL_M) - PIXEL_M / 2
    e, s = np.meshgrid(xs - x0, y0 - ys)
    codes = surfaces_at(e, s)
    hh_db = np.array([v[0] for v in SURFACES.values()], np.float32)[codes]
    hv_db = np.array([v[1] for v in SURFACES.values()], np.float32)[codes]
    rng = np.random.default_rng(seed)
    return {
        "x0": float(xs[0]),
        "y0": float(ys[0]),
        "hh": speckled(hh_db, looks, rng),
        "hv": speckled(hv_db, looks, rng),
    }


def truth_on_grid(area: Area, origin_xy) -> np.ndarray:
    """Surface code of every pixel of the area grid."""
    to_xy = Transformer.from_crs(4326, EPSG, always_xy=True)
    g = area.grid
    lon, lat = np.meshgrid(g.origin.x + np.arange(g.width) * g.step.x, g.origin.y + np.arange(g.height) * g.step.y)
    x, y = to_xy.transform(lon, lat)
    return surfaces_at(x - origin_xy[0], origin_xy[1] - y)


def scene_inputs(area: Area, window: dict, seed: int, k: int) -> tuple[AssessPassInputs, MemoryRasters]:
    rasters = MemoryRasters()
    crs, origin, step = f"EPSG:{EPSG}", XY(window["x0"], window["y0"]), XY(PIXEL_M, -PIXEL_M)
    hh = rasters.add(
        f"synthetic/{seed}/HH", meta(window["hh"], Unit.LINEAR_POWER, crs, origin, step), lambda: window["hh"]
    )
    hv = rasters.add(
        f"synthetic/{seed}/HV", meta(window["hv"], Unit.LINEAR_POWER, crs, origin, step), lambda: window["hv"]
    )
    pass_id = f"2026-01-{k + 1:02d}_t001A"
    inputs = AssessPassInputs(
        area=area.spec,
        pass_info=PassInfo(pass_id, dt.date(2026, 1, k + 1), "10:00", 1, "ascending"),
        granules=(Granule(f"SYNTHETIC_{seed}", 1, hh, hv),),
        gauge=None,
        occurrence=None,
        sentinel1_candidates=(),
    )
    return inputs, rasters


def surface_scores(truth: np.ndarray, layers: dict, in_area: np.ndarray) -> dict:
    """Per surface: pixels, share mapped as open water and as water under vegetation."""
    out = {}
    for name, code in SURFACE_CODE.items():
        m = in_area & (truth == code)
        n = int(m.sum())
        out[name] = {
            "pixels": n,
            "as_water": round(float(layers["water"][m].mean()), 4) if n else None,
            "as_vegetated_water": round(float(layers["vegetated"][m].mean()), 4) if n else None,
        }
    return out


def run(base_file: dict, looks: float, seeds, analyzer=None) -> dict:
    """Judge the synthetic scene once per seed and grade it: the synthetic section of the result."""
    analyzer = analyzer or RadarPassAnalyzer()
    area, origin_xy = scene_area(base_file)
    truth = truth_on_grid(area, origin_xy)
    in_area = area.in_area()
    lanes = {name: {"expected": exp, "grades": {}} for name, exp, *_ in LANES}
    surfaces = []
    for k, seed in enumerate(seeds):
        inputs, rasters = scene_inputs(area, product_window(origin_xy, looks, seed), seed, k)
        result = analyzer.assess(inputs, rasters)
        surfaces.append(surface_scores(truth, water_layers(result.rasters["water"]), in_area))
        status = {c.community_id: c.route.status.value for c in result.communities}
        for name, exp, *_ in LANES:
            g = grade(exp, status.get(name, "no_data"))
            lanes[name]["grades"][g] = lanes[name]["grades"].get(g, 0) + 1
    totals = {"correct": 0, "conservative": 0, "dangerous": 0, "no_data": 0}
    for lane in lanes.values():
        for g, n in lane["grades"].items():
            totals[g] += n
    graded = sum(totals.values())
    surface_mean = {}
    for name in SURFACES:
        rows = [s[name] for s in surfaces if s[name]["pixels"]]
        surface_mean[name] = (
            {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0] if k != "pixels"} if rows else {}
        )
    return {
        "looks": looks,
        "seeds": list(seeds),
        "surfaces_db": {k: list(v) for k, v in SURFACES.items()},
        "lanes": lanes,
        "totals": totals,
        "correct_share": round(totals["correct"] / graded, 4) if graded else None,
        "surfaces": surface_mean,
    }
