"""OPERA Dynamic Surface Water Extent (DSWx) water maps as references of the exam.

NASA/JPL products, free with an Earthdata account (EARTHDATA_TOKEN), found through the CMR catalogue and read from
their B01_WTR layer (30 m, UTM tiles of the MGRS grid):

  dswx_hls  OPERA_L3_DSWX-HLS_V1   Landsat 8/9 and Sentinel-2 optical water, with its own cloud mask and classifier
  dswx_s1   OPERA_L3_DSWX-S1_V1    Sentinel-1 C-band radar; not a reference since exam 3, because the method itself
                                   uses Sentinel-1 (kept for exams that ask for it)

B01_WTR classes used: 0 not water, 1 open water, 2 partial surface water (HLS: a mixed pixel), 3 inundated vegetation
(S1). Every other value (HAND or layover masks, snow, cloud, ocean, fill) is no data. Tiles, per-date mosaics on the
area grid and the search of every pass are kept in the cache.
"""

import datetime as dt
import os

import numpy as np
import requests
from worker.domain.area import AreaGrid

from river_benchmark.area import transform_of
from river_benchmark.sources.cache import cached_json, cached_npz

CMR_GRANULES = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
PRODUCTS = {
    "dswx_s1": {"short_name": "OPERA_L3_DSWX-S1_V1", "family": "sar", "title": "OPERA DSWx-S1 (Sentinel-1)"},
    "dswx_hls": {
        "short_name": "OPERA_L3_DSWX-HLS_V1",
        "family": "optical",
        "title": "OPERA DSWx-HLS (Landsat / Sentinel-2)",
    },
}
NOT_WATER, OPEN_WATER, PARTIAL_WATER, INUNDATED_VEGETATION = 0, 1, 2, 3
NO_DATA = 255
LAYER_SUFFIX = "_B01_WTR.tif"


def granules_from_umm(items: list[dict]) -> list[dict]:
    """[{date, name, url}] of the CMR UMM items that carry an https B01_WTR file."""
    out = []
    for it in items:
        u = it.get("umm", {})
        start = (u.get("TemporalExtent", {}).get("RangeDateTime", {}) or {}).get("BeginningDateTime", "")
        urls = [
            x["URL"]
            for x in u.get("RelatedUrls", [])
            if x.get("Type") == "GET DATA" and x.get("URL", "").startswith("https") and x["URL"].endswith(LAYER_SUFFIX)
        ]
        if start and urls:
            out.append({"date": start[:10], "name": u.get("GranuleUR", ""), "url": urls[0]})
    return out


def search_granules(short_name: str, bbox, day: dt.date, max_days: int, get=requests.get) -> list[dict]:
    """CMR granules of a product over the bbox within max_days of `day`."""
    lon0, lat0, lon1, lat1 = bbox
    a, b = day - dt.timedelta(days=max_days), day + dt.timedelta(days=max_days)
    params = {
        "short_name": short_name,
        "bounding_box": f"{lon0},{lat0},{lon1},{lat1}",
        "temporal": f"{a.isoformat()}T00:00:00Z,{b.isoformat()}T23:59:59Z",
        "page_size": 200,
    }
    r = get(CMR_GRANULES, params=params, timeout=120)
    r.raise_for_status()
    return granules_from_umm(r.json().get("items", []))


def class_masks(wtr: np.ndarray) -> dict[str, np.ndarray]:
    """Masks of a B01_WTR array: water (open water), land (not water, and inundated vegetation, which is no boat
    route), partial (mixed pixel), vegetated and valid (any of them)."""
    water = wtr == OPEN_WATER
    partial = wtr == PARTIAL_WATER
    vegetated = wtr == INUNDATED_VEGETATION
    land = (wtr == NOT_WATER) | vegetated
    return {"water": water, "land": land, "partial": partial, "vegetated": vegetated, "valid": water | land | partial}


def download(url: str, path: str, token: str | None, get=requests.get) -> str:
    """Download one file to path (atomic), once. Earthdata redirects to a signed location; requests drops the
    Authorization header on that redirect, as the signed location requires."""
    if os.path.exists(path):
        return path
    if not token:
        raise PermissionError(f"EARTHDATA_TOKEN is needed to download {os.path.basename(path)}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = get(url, headers={"Authorization": "Bearer " + token}, timeout=300)
    if r.status_code in (401, 403):
        raise PermissionError(f"Earthdata refused the token (HTTP {r.status_code}) for {os.path.basename(path)}")
    r.raise_for_status()
    with open(path + ".part", "wb") as f:
        f.write(r.content)
    os.replace(path + ".part", path)
    return path


def read_classes(path: str, grid: AreaGrid) -> np.ndarray:
    """One B01_WTR tile reprojected onto the area grid (nearest neighbour; NO_DATA outside the tile)."""
    import rasterio
    from rasterio.warp import Resampling, reproject

    out = np.full((grid.height, grid.width), NO_DATA, np.uint8)
    with rasterio.open(path) as src:
        reproject(
            rasterio.band(src, 1),
            out,
            src_nodata=NO_DATA,
            dst_nodata=NO_DATA,
            dst_transform=transform_of(grid),
            dst_crs=grid.crs,
            resampling=Resampling.nearest,
        )
    return out


def mosaic(arrays: list[np.ndarray]) -> np.ndarray:
    """Mosaic of class arrays on the same grid: the first array with a class (not NO_DATA) wins."""
    out = arrays[0].copy()
    for a in arrays[1:]:
        take = (out == NO_DATA) & (a != NO_DATA)
        out[take] = a[take]
    return out


def reference_for_pass(
    product,
    area_id,
    grid,
    pass_date,
    in_area,
    cache_dir,
    max_days,
    token,
    get=requests.get,
    read=read_classes,
    search=search_granules,
):
    """The best date of an OPERA product near a pass: the largest valid share of the area within max_days (ties: the
    closest). None when the product has no granule then. Returns {product, date, days_apart, coverage, masks}."""
    short = PRODUCTS[product]["short_name"]
    day = dt.date.fromisoformat(pass_date)
    folder = os.path.join(cache_dir, "opera", area_id)
    found = cached_json(
        os.path.join(folder, f"search_{product}_{pass_date}_{max_days}d.json"),
        lambda: search(short, grid.bbox, day, max_days, get),
    )
    by_date: dict[str, list[dict]] = {}
    for g in found:
        by_date.setdefault(g["date"], []).append(g)
    n_area = max(1, int(in_area.sum()))
    best = None
    for date, granules in sorted(by_date.items()):

        def build(granules=granules):
            tiles = [
                download(g["url"], os.path.join(cache_dir, "opera", short, os.path.basename(g["url"])), token, get)
                for g in granules
            ]
            return {"wtr": mosaic([read(t, grid) for t in tiles])}

        masks = class_masks(cached_npz(os.path.join(folder, f"{product}_{date}.npz"), build)["wtr"])
        share = float((masks["valid"] & in_area).sum() / n_area)
        key = (share, -abs((dt.date.fromisoformat(date) - day).days))
        if share > 0 and (best is None or key > best[0]):
            best = (key, date, masks)
    if best is None:
        return None
    (share, neg_gap), date, masks = best
    return {
        "product": product,
        "date": date,
        "days_apart": -neg_gap,
        "coverage": round(share, 4),
        **{k: v & in_area for k, v in masks.items()},
    }
