"""Sentinel-2 reference water: MNDWI of the clearest L2A date near a pass, on the area grid.

Scenes come from the Earth Search STAC catalogue (Element 84, public Sentinel-2 L2A COGs on AWS; no account).
MNDWI = (green - SWIR1) / (green + SWIR1) with B03 (read at its 20 m overview) and B11 (20 m). Water is MNDWI above
an Otsu threshold computed on the clear pixels of the area. Clouds, cirrus, cloud shadows, saturated and missing
pixels (scene classification, SCL) are masked, with a CLOUD_MARGIN_PX margin around clouds and shadows.

The search of every pass is frozen in the cache with the per-date mosaics, so a run without network sees the same
references.
"""

import datetime as dt
import os

import numpy as np
import requests
from scipy import ndimage
from worker.domain.area import AreaGrid

from river_benchmark.area import transform_of
from river_benchmark.sources.cache import cached_json, cached_npz

STAC_SEARCH = "https://earth-search.aws.element84.com/v1/search"
COLLECTION = "sentinel-2-l2a"
CLEAR_SCL = (2, 4, 5, 6, 7)  # dark area, vegetation, bare soil, water, unclassified
CLOUDY_SCL = (3, 8, 9, 10)  # cloud shadow, cloud medium / high probability, thin cirrus
CLOUD_MARGIN_PX = 5  # 100 m at 20 m
OTSU_RANGE = (-0.2, 0.3)  # an Otsu threshold outside this range means the scene is not bimodal: clamp it
MIN_REF_WATER_PX = 5  # reference specks smaller than this are dropped


def _scene(item: dict) -> dict:
    """What the exam needs of a STAC item: the hrefs and scale/offset of its bands, and whether the catalogue already
    removed the reflectance offset."""
    a = item["assets"]
    return {
        "id": item["id"],
        "boa_offset_applied": bool(item["properties"].get("earthsearch:boa_offset_applied", False)),
        "assets": {
            k: {"href": a[k]["href"], "raster:bands": a[k].get("raster:bands")} for k in ("green", "swir16", "scl")
        },
    }


def search_scenes(bbox, day: dt.date, max_days: int, post=requests.post) -> dict[str, list[dict]]:
    """{date: [scenes]} of Sentinel-2 L2A over the bbox within max_days of `day`."""
    a, b = day - dt.timedelta(days=max_days), day + dt.timedelta(days=max_days)
    body = {
        "collections": [COLLECTION],
        "bbox": list(bbox),
        "limit": 100,
        "datetime": f"{a.isoformat()}T00:00:00Z/{b.isoformat()}T23:59:59Z",
    }
    r = post(STAC_SEARCH, json=body, timeout=120)
    r.raise_for_status()
    out: dict[str, list[dict]] = {}
    for item in r.json().get("features", []):
        out.setdefault(item["properties"]["datetime"][:10], []).append(_scene(item))
    return out


def otsu_threshold(values: np.ndarray, bins: int = 256) -> float:
    """Threshold that maximises the between-class variance of `values` (Otsu, 1979)."""
    v = values[np.isfinite(values)]
    if v.size == 0:
        return float("nan")
    hist, edges = np.histogram(v, bins=bins)
    centres = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m = np.cumsum(hist * centres)
    with np.errstate(divide="ignore", invalid="ignore"):
        mu0 = m / w0
        mu1 = (m[-1] - m) / w1
        between = w0 * w1 * (mu0 - mu1) ** 2
    between[~np.isfinite(between)] = -1
    if between.max() <= 0:
        return float("nan")  # a single value: no cut separates two classes
    # between two well separated classes every cut in the empty gap is equally good: take the middle of that plateau
    top = np.flatnonzero(between >= between.max() * (1 - 1e-9))
    return float((centres[top[0]] + centres[top[-1]]) / 2)


def clear_mask(scl: np.ndarray) -> np.ndarray:
    """Pixels fit for the reference: a clear scene class and away from clouds and shadows."""
    cloudy = np.isin(scl, CLOUDY_SCL)
    near = ndimage.binary_dilation(cloudy, iterations=CLOUD_MARGIN_PX) if cloudy.any() else cloudy
    return np.isin(scl, CLEAR_SCL) & ~near


def reference_water(mndwi: np.ndarray, clear: np.ndarray, in_area: np.ndarray):
    """(water, valid, threshold) of a reference MNDWI: Otsu threshold on the clear pixels of the area, clamped to
    OTSU_RANGE, specks under MIN_REF_WATER_PX dropped."""
    valid = clear & in_area & np.isfinite(mndwi)
    t = otsu_threshold(mndwi[valid]) if valid.any() else float("nan")
    t = float(np.clip(t, *OTSU_RANGE)) if np.isfinite(t) else OTSU_RANGE[1]
    water = valid & (mndwi > t)
    lab, n = ndimage.label(water)
    if n:
        water &= np.bincount(lab.ravel())[lab] >= MIN_REF_WATER_PX
    return water, valid, round(t, 4)


def read_band(url: str, grid: AreaGrid, resampling: str, overview_level: int | None = None) -> np.ndarray:
    """One COG band reprojected onto the area grid (float32, 0 = no data)."""
    import rasterio
    from rasterio.warp import Resampling, reproject

    out = np.zeros((grid.height, grid.width), np.float32)
    kw = {} if overview_level is None else {"overview_level": overview_level}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
        with rasterio.open(url, **kw) as src:
            reproject(
                rasterio.band(src, 1),
                out,
                src_nodata=0,
                dst_nodata=0,
                dst_transform=transform_of(grid),
                dst_crs=grid.crs,
                resampling=getattr(Resampling, resampling),
            )
    return out


def reflectance(dn: np.ndarray, asset: dict, offset_applied: bool = False) -> np.ndarray:
    """Surface reflectance from digital numbers with the asset's scale and offset (processing baseline 04.00 and later
    store reflectance with a -0.1 offset; ignoring it biases MNDWI). When the catalogue already removed that offset
    from the pixels (earthsearch:boa_offset_applied) the band metadata still lists it and it must not be applied again:
    dark forest and water would go negative."""
    band = (asset.get("raster:bands") or [{}])[0]
    scale = float(band.get("scale", 1e-4))
    offset = 0.0 if offset_applied else float(band.get("offset", 0.0))
    return (dn * scale + offset).astype(np.float32)


def mndwi_of(green: np.ndarray, swir: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """MNDWI clipped to [-1, 1]; NaN outside `ok` or where green + SWIR is not positive."""
    with np.errstate(divide="ignore", invalid="ignore"):
        m = np.where(ok & ((green + swir) > 0), (green - swir) / (green + swir), np.nan)
    return np.clip(m, -1.0, 1.0).astype(np.float32)


def mosaic_scl(grid: AreaGrid, scenes: list[dict], read=read_band) -> np.ndarray:
    """Scene classification of one date on the area grid (first tile wins): enough to rank the dates by clear share
    before reading the reflectance bands."""
    scl = np.zeros((grid.height, grid.width), np.uint8)
    for s in scenes:
        band = read(s["assets"]["scl"]["href"], grid, "nearest").astype(np.uint8)
        take = (scl == 0) & (band > 0)
        scl[take] = band[take]
    return scl


def mosaic_date(grid: AreaGrid, scenes: list[dict], read=read_band) -> tuple[np.ndarray, np.ndarray]:
    """(mndwi, scl) of one date: its tiles on the area grid (first tile wins)."""
    green = np.zeros((grid.height, grid.width), np.float32)
    swir = np.zeros_like(green)
    scl = np.zeros(green.shape, np.uint8)
    for s in scenes:
        a = s["assets"]
        band = read(a["scl"]["href"], grid, "nearest").astype(np.uint8)
        g_dn = read(a["green"]["href"], grid, "average", overview_level=0)
        w_dn = read(a["swir16"]["href"], grid, "average")
        take = (scl == 0) & (band > 0) & (g_dn > 0) & (w_dn > 0)  # digital number 0 = no data
        scl[take] = band[take]
        green[take] = reflectance(g_dn, a["green"], s["boa_offset_applied"])[take]
        swir[take] = reflectance(w_dn, a["swir16"], s["boa_offset_applied"])[take]
    return mndwi_of(green, swir, scl > 0), scl


def reference_for_pass(
    area_id, grid, pass_date, in_area, cache_dir, max_days, min_clear, search=search_scenes, read=read_band
):
    """The best Sentinel-2 reference near a pass: the date with the largest clear share of the area within max_days
    (ties: the closest date), ranked on the scene classification alone; only that date's reflectance is read. None
    when no date reaches min_clear. Returns {date, days_apart, clear_share, threshold, water, valid, cloudy}; `cloudy`
    marks the clouds, cirrus and shadows themselves (no margin)."""
    day = dt.date.fromisoformat(pass_date)
    folder = os.path.join(cache_dir, "sentinel2", area_id)
    dates = cached_json(
        os.path.join(folder, f"search_{pass_date}_{max_days}d.json"), lambda: search(grid.bbox, day, max_days)
    )
    n_area = max(1, int(in_area.sum()))
    ranked = []
    for date, scenes in sorted(dates.items()):
        scl = cached_npz(os.path.join(folder, date + "_scl.npz"), lambda s=scenes: {"scl": mosaic_scl(grid, s, read)})
        share = float((clear_mask(scl["scl"]) & in_area).sum() / n_area)
        ranked.append((share, -abs((dt.date.fromisoformat(date) - day).days), date, scenes))
    if not ranked:
        return None
    share, neg_gap, date, scenes = max(ranked, key=lambda r: (r[0], r[1]))
    if share < min_clear:
        return None

    def build():
        mndwi, scl = mosaic_date(grid, scenes, read)
        return {"mndwi": mndwi.astype(np.float16), "scl": scl}

    z = cached_npz(os.path.join(folder, date + ".npz"), build)
    mndwi, scl = z["mndwi"].astype(np.float32), z["scl"]
    clear = clear_mask(scl)
    water, valid, t = reference_water(mndwi, clear, in_area)
    return {
        "date": date,
        "days_apart": -neg_gap,
        "clear_share": round(float((clear & in_area).sum() / n_area), 4),
        "threshold": t,
        "water": water,
        "valid": valid,
        "cloudy": np.isin(scl, CLOUDY_SCL) & in_area,
    }
