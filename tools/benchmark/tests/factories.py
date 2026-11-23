"""Small areas, passes and results for the tests: no network, no cache of real data."""

import numpy as np
from worker.adapters.imaging.arrays import class_raster
from worker.domain.passes import CommunityRoute, PassAssessment, RouteResult, RouteStatus, Threshold
from worker.domain.rasters import WaterClass

from river_benchmark.area import Area, from_file

STEP = 0.00018


def area_file(**overrides) -> dict:
    """A 100 x 60 pixel box area with a hub on its west edge."""
    lon0, lat1 = -64.80, -3.40
    file = {
        "id": "box",
        "name": "Box",
        "bbox": [lon0, lat1 - 60 * STEP, lon0 + 100 * STEP, lat1],
        "step_deg": STEP,
        "hub": {"name": "Hub", "lon": lon0 + 2.5 * STEP, "lat": lat1 - 30.5 * STEP, "radius_m": 60},
        "river": {"name": "River", "lon": lon0 + 2.5 * STEP, "lat": lat1 - 30.5 * STEP, "radius_m": 60},
        "access_radius_m": 60,
        "min_coverage": 0.8,
        "min_coverage_shown": 0.05,
        "water_db": -16.0,
        "water_db_weak": -14.0,
        "speckle_filter": "refined_lee",
        "speckle_looks": 9,
        "widths_m": [40, 60, 100],
        "safe_width_m": 60,
    }
    file.update(overrides)
    return file


def communities(*points) -> dict:
    """A GeoJSON of communities at (id, name, col, row) pixel positions of area_file()."""
    lon0, lat1 = -64.80, -3.40
    features = [
        {
            "type": "Feature",
            "properties": {"id": cid, "name": name, "place": "hamlet", **extra},
            "geometry": {"type": "Point", "coordinates": [lon0 + (col + 0.5) * STEP, lat1 - (row + 0.5) * STEP]},
        }
        for cid, name, col, row, *rest in points
        for extra in [rest[0] if rest else {}]
    ]
    return {"type": "FeatureCollection", "features": features}


def channel_area() -> Area:
    """The box area with one community at the east end of a channel along row 30 and one in the forest."""
    return from_file(area_file(), communities(("east", "East", 95, 30, {"osm_ids": ["osm1"]}), ("dry", "Dry", 50, 5)))


def channel(shape=(60, 100), rows=(27, 34)) -> np.ndarray:
    """A channel 7 pixels (140 m) wide across the whole box."""
    water = np.zeros(shape, bool)
    water[rows[0] : rows[1], :] = True
    return water


def assessment(area: Area, water: np.ndarray, statuses: dict[str, RouteStatus], valid=None) -> PassAssessment:
    """A PassAssessment whose water raster holds `water` (wide) and the given community statuses."""
    g = area.grid
    codes = np.full(water.shape, WaterClass.DRY, np.uint8)
    codes[water] = WaterClass.WIDE
    if valid is not None:
        codes[~valid] = WaterClass.NO_DATA
    return PassAssessment(
        pass_id="2026-10-11_t161A",
        coverage=1.0,
        shown=True,
        evaluated=True,
        water_km2=round(float(water.sum()) * g.pixel_km2, 2),
        narrow_km2=0.0,
        vegetated_km2=None,
        threshold=Threshold("fixed", -16.0, -14.0),
        river_level_cm=900.0,
        low_water=None,
        hub_link=RouteResult(RouteStatus.CONNECTED, 100, 0),
        communities=tuple(
            CommunityRoute(cid, RouteResult(s, 100 if s != RouteStatus.ISOLATED else None, 0))
            for cid, s in statuses.items()
        ),
        unverified_route=(),
        sentinel1=None,
        rasters={"water": class_raster(codes, g.origin, g.step, g.crs)},
    )
