"""Static maps that tell the exam where each reference can be trusted and why a disagreement happens.

  worldcover   ESA WorldCover 2021 v200, 10 m land cover (public COGs on AWS, no account). Herbaceous wetland (90)
               and mangroves (95): plants hide the water from optical sensors, so an optical "not water" there is
               not trusted.
  occurrence   JRC Global Surface Water 1984-2021, share of months with water (0-100 %; public COGs on Google Cloud
               Storage, no account). Seasonal ground (banks that dry out at low water) and permanent water explain mud
               and wind disagreements.

Both are read once onto the area grid and kept in the cache (`static/<area>_layers.npz`).
"""

import math
import os

import numpy as np
from worker.domain.area import AreaGrid

from river_benchmark.area import transform_of
from river_benchmark.sources.cache import cached_npz

WORLDCOVER_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
)
OCCURRENCE_URL = (
    "https://storage.googleapis.com/global-surface-water/downloads2021/occurrence/occurrence_{tile}v1_4_2021.tif"
)
WETLAND, MANGROVES = 90, 95
NO_DATA = 255


def worldcover_tiles(bbox) -> list[str]:
    """WorldCover tile names (3 x 3 degrees, named by the south-west corner, e.g. S06W066) covering a bbox."""
    lon0, lat0, lon1, lat1 = bbox

    def ns(lat):
        return f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}"

    def ew(lon):
        return f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}"

    lats = range(math.floor(lat0 / 3) * 3, math.ceil(lat1 / 3) * 3, 3)
    lons = range(math.floor(lon0 / 3) * 3, math.ceil(lon1 / 3) * 3, 3)
    return [f"{ns(la)}{ew(lo)}" for la in lats for lo in lons]


def occurrence_tiles(bbox) -> list[str]:
    """JRC Global Surface Water tile names (10 x 10 degrees, named by the north-west corner, e.g. 70W_0N)."""
    lon0, lat0, lon1, lat1 = bbox
    tops = range(math.ceil(lat1 / 10) * 10, math.floor(lat0 / 10) * 10, -10)
    lefts = range(math.floor(lon0 / 10) * 10, math.ceil(lon1 / 10) * 10, 10)

    def name(lo, la):
        return f"{abs(lo)}{'E' if lo >= 0 else 'W'}_{abs(la)}{'N' if la >= 0 else 'S'}"

    return [name(lo, la) for la in tops for lo in lefts]


def read_layer(url: str, grid: AreaGrid, src_nodata: int) -> np.ndarray:
    """One public COG on the area grid (nearest neighbour, NO_DATA outside it)."""
    import rasterio
    from rasterio.warp import Resampling, reproject

    out = np.full((grid.height, grid.width), NO_DATA, np.uint8)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
        with rasterio.open(url) as src:
            reproject(
                rasterio.band(src, 1),
                out,
                src_nodata=src_nodata,
                dst_nodata=NO_DATA,
                dst_transform=transform_of(grid),
                dst_crs=grid.crs,
                resampling=Resampling.nearest,
            )
    return out


def first_valid(arrays: list[np.ndarray]) -> np.ndarray:
    """Mosaic of uint8 layers: the first value that is not NO_DATA."""
    out = np.full(arrays[0].shape, NO_DATA, np.uint8)
    for a in arrays:
        take = (out == NO_DATA) & (a != NO_DATA)
        out[take] = a[take]
    return out


def load(area_id: str, grid: AreaGrid, cache_dir: str, read=read_layer) -> dict[str, np.ndarray]:
    """{worldcover, occurrence} on the area grid (uint8, NO_DATA where unknown), through the cache."""

    def build():
        # WorldCover marks no data with 0; the occurrence tiles with 255
        wc = first_valid([read(WORLDCOVER_URL.format(tile=t), grid, 0) for t in worldcover_tiles(grid.bbox)])
        occ = first_valid([read(OCCURRENCE_URL.format(tile=t), grid, NO_DATA) for t in occurrence_tiles(grid.bbox)])
        return {"worldcover": wc, "occurrence": occ}

    return cached_npz(os.path.join(cache_dir, "static", f"{area_id}_layers.npz"), build)


def optical_blind(worldcover: np.ndarray, classes=(WETLAND, MANGROVES)) -> np.ndarray:
    """Pixels where plants hide the water from optical sensors: their "not water" is not trusted."""
    return np.isin(worldcover, classes)
