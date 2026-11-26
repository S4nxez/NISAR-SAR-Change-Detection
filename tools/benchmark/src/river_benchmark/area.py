"""A study area as the backend hands it to the worker, read from the same area files.

The backend reads `server/src/main/resources/areas/<id>.json` (AreaFiles.java) and derives the area grid
(AreaGrid.of): for a circle, the square around it rounded to 1e-5 degrees, `width = round((lon1 - lon0) / step)`,
origin at the centre of the north-west pixel. This module does the same, so the worker receives exactly what it
receives in production. Values the area file leaves out take the backend's defaults.
"""

import json
import math
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from worker.adapters.imaging.grid import area_mask, to_pixel
from worker.domain.area import (
    AdaptiveThreshold,
    AreaGrid,
    AreaSpec,
    Circle,
    Community,
    LonLat,
    LowWater,
    Method,
    Sentinel1Channels,
    Sentinel1Method,
    Speckle,
    Target,
    VegetatedWater,
)
from worker.domain.rasters import XY

M_PER_DEG_LON_EQUATOR = 111_320.0
M_PER_DEG_LAT = 110_570.0
CRS = "EPSG:4326"
# AreaFiles.java defaults
DEFAULT_VALID_FLOOR_DB = -40.0
DEFAULT_SPECKLE_M = 60.0

REPO_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
AREAS_DIR = os.path.join(REPO_DIR, "server", "src", "main", "resources", "areas")


@dataclass(frozen=True)
class Area:
    """The worker's AreaSpec plus what the exam needs from the area files around it."""

    spec: AreaSpec
    # Raw area file
    file: dict
    # Every property of each community in the GeoJSON (osm_ids, other names...), by id
    properties: dict[str, dict] = field(default_factory=dict)
    occurrence_path: str | None = None

    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def grid(self) -> AreaGrid:
        return self.spec.grid

    @property
    def gauge_code(self) -> str | None:
        gauge = self.file.get("gauge")
        return gauge.get("ana_code") if gauge else None

    def in_area(self) -> np.ndarray:
        return area_mask(self.grid)

    def pixel(self, lon: float, lat: float) -> tuple[int, int]:
        return to_pixel(self.grid, lon, lat)

    def lonlat(self, row: int, col: int) -> tuple[float, float]:
        """Centre of a grid pixel."""
        return self.grid.origin.x + col * self.grid.step.x, self.grid.origin.y + row * self.grid.step.y

    def occurrence(self) -> np.ndarray | None:
        """The occurrence PNG the backend sends with every pass (percent of months with water, 255 no data)."""
        if self.occurrence_path is None or not os.path.exists(self.occurrence_path):
            return None
        with Image.open(self.occurrence_path) as image:
            occ = np.asarray(image, dtype=np.uint8)
        if occ.shape != (self.grid.height, self.grid.width):
            raise ValueError(
                f"{self.occurrence_path} is {occ.shape}, the area grid {self.grid.height, self.grid.width}"
            )
        return occ


def bbox_around(lon: float, lat: float, radius_km: float) -> tuple[float, float, float, float]:
    """The square around a circle, rounded to 1e-5 degrees (Bbox.around)."""
    r = radius_km * 1000.0
    dlat = r / M_PER_DEG_LAT
    dlon = r / (M_PER_DEG_LON_EQUATOR * math.cos(math.radians(lat)))
    return tuple(round(v, 5) for v in (lon - dlon, lat - dlat, lon + dlon, lat + dlat))


def grid_of(file: dict) -> AreaGrid:
    """The area grid (AreaGrid.of)."""
    step = float(file["step_deg"])
    circle = None
    if file.get("circle"):
        c = file["circle"]
        circle = Circle(float(c["lon"]), float(c["lat"]), float(c["radius_km"]))
        bbox = bbox_around(circle.lon, circle.lat, circle.radius_km)
    else:
        bbox = tuple(float(v) for v in file["bbox"])
    lon0, lat0, lon1, lat1 = bbox
    width = int(round((lon1 - lon0) / step))
    height = int(round((lat1 - lat0) / step))
    pixel_m = step * M_PER_DEG_LON_EQUATOR * math.sqrt(math.cos(math.radians((lat0 + lat1) / 2)))
    return AreaGrid(
        crs=CRS,
        width=width,
        height=height,
        origin=XY(lon0 + step / 2, lat1 - step / 2),
        step=XY(step, -step),
        pixel_m=pixel_m,
        bbox=bbox,
        circle=circle,
    )


def _point(value) -> LonLat | None:
    if value is None:
        return None
    if isinstance(value, list | tuple):
        return LonLat(float(value[0]), float(value[1]))
    return LonLat(float(value["lon"]), float(value["lat"]))


def _target(t: dict) -> Target:
    return Target(t["name"], float(t["lon"]), float(t["lat"]), float(t["radius_m"]), _point(t.get("access")))


def _optional(value, convert):
    return None if value is None else convert(value)


def method_of(a: dict) -> Method:
    """The method parameters (AreaFiles.method)."""
    adaptive, vegetated, low, s1 = (
        a.get(k) for k in ("water_db_adaptive", "vegetated_water", "low_water", "sentinel1")
    )
    return Method(
        access_radius_m=float(a["access_radius_m"]),
        min_coverage=float(a["min_coverage"]),
        min_coverage_shown=float(a["min_coverage_shown"]),
        valid_floor_db=float(a.get("valid_floor_db", DEFAULT_VALID_FLOOR_DB)),
        edge_margin_m=float(a.get("edge_margin_m", 0)),
        water_db=float(a["water_db"]),
        water_db_weak=_optional(a.get("water_db_weak"), float),
        water_db_adaptive=_adaptive(adaptive),
        speckle=Speckle(
            a.get("speckle_filter", "refined_lee"),
            _optional(a.get("speckle_looks"), float),
            float(a.get("speckle_m", DEFAULT_SPECKLE_M)),
        ),
        widths_m=tuple(float(w) for w in a["widths_m"]),
        safe_width_m=float(a["safe_width_m"]),
        vegetated_water=None
        if vegetated is None
        else VegetatedWater(
            float(vegetated["hh_min_db"]), float(vegetated["ratio_min_db"]), float(vegetated["near_water_m"])
        ),
        low_water=None
        if low is None
        else LowWater(
            float(low["gauge_max_cm"]),
            (float(low["seasonal_pct"][0]), float(low["seasonal_pct"][1])),
            float(low["patch_radius_m"]),
            float(low["veto_radius_m"]),
        ),
        sentinel1=None
        if s1 is None
        else Sentinel1Method(
            int(s1["max_days"]),
            float(s1.get("level_tolerance_cm", 0)),
            float(s1["water_db"]),
            _optional(s1.get("weak_db"), float),
            float(s1["land_db"]),
            _optional(s1.get("pixel_m"), float),
            _optional(s1.get("channels"), _channels),
            _optional(s1.get("land_min_fraction"), float),
        ),
    )


def _adaptive(a: dict | None) -> AdaptiveThreshold | None:
    if a is None:
        return None
    return AdaptiveThreshold(
        (float(a["range_db"][0]), float(a["range_db"][1])), float(a["tile_m"]), int(a["min_tiles"])
    )


def _channels(c: dict) -> Sentinel1Channels:
    """The Sentinel-1 channels rule (AreaFiles.channels)."""
    return Sentinel1Channels(
        max_dates=int(c["max_dates"]),
        speckle_filter=c.get("speckle_filter", "none"),
        looks=float(c["looks"]),
        water_db=float(c["water_db"]),
        weak_db=_optional(c.get("weak_db"), float),
        water_db_adaptive=_adaptive(c.get("water_db_adaptive")),
        min_fraction=float(c["min_fraction"]),
        min_patch_m2=float(c.get("min_patch_m2", 0)),
        max_gap_m=float(c.get("max_gap_m", 0)),
    )


def communities_of(geojson: dict) -> tuple[tuple[Community, ...], dict[str, dict]]:
    out, props = [], {}
    for f in geojson["features"]:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"][:2]
        out.append(Community(str(p["id"]), p["name"], p.get("place", "unknown"), lon, lat, _point(p.get("access"))))
        props[str(p["id"])] = p
    return tuple(out), props


def from_file(file: dict, geojson: dict | None, occurrence_path: str | None = None) -> Area:
    communities, props = communities_of(geojson) if geojson else ((), {})
    spec = AreaSpec(
        id=file["id"],
        name=file["name"],
        grid=grid_of(file),
        hub=_target(file["hub"]),
        river=_target(file["river"]),
        communities=communities,
        method=method_of(file),
    )
    return Area(spec, file, props, occurrence_path)


def load(area_id: str, areas_dir: str = AREAS_DIR) -> Area:
    """The area `<areas_dir>/<area_id>.json` with its communities and occurrence, as the backend reads them."""
    with open(os.path.join(areas_dir, area_id + ".json"), encoding="utf-8") as f:
        file = json.load(f)
    geojson = None
    if file.get("communities"):
        with open(os.path.join(areas_dir, file["communities"]), encoding="utf-8") as f:
            geojson = json.load(f)
    occurrence = os.path.join(areas_dir, file["occurrence"]) if file.get("occurrence") else None
    return from_file(file, geojson, occurrence)


def water_access(community_or_target) -> tuple[float, float]:
    """Where routes start: the water access when known, else the place itself."""
    access = community_or_target.access
    return (access.lon, access.lat) if access is not None else (community_or_target.lon, community_or_target.lat)


def distance_m(lon0: float, lat0: float, lon1: float, lat1: float) -> float:
    """Ground distance (m) between two nearby points (equirectangular: exact enough within an area)."""
    kx = M_PER_DEG_LON_EQUATOR * math.cos(math.radians((lat0 + lat1) / 2))
    return math.hypot((lon1 - lon0) * kx, (lat1 - lat0) * M_PER_DEG_LAT)


def transform_of(grid: AreaGrid):
    """Affine transform of the area grid for rasterio (outer corner of the north-west pixel)."""
    from rasterio.transform import from_origin

    return from_origin(grid.bbox[0], grid.bbox[3], grid.step.x, -grid.step.y)
