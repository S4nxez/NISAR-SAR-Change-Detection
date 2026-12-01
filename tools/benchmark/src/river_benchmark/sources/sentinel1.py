"""Sentinel-1 VV tiles near a pass, as the backend stages them (PlanetaryComputerSentinel1.java, StagingService.java).

Microsoft Planetary Computer, collection sentinel-1-rtc (radiometrically terrain corrected, linear power, public with
an anonymous token). For a pass the backend searches the scenes within the method's `sentinel1.maxDays`, groups them
by date (dates and scenes in order) and sends, per scene, the window of its VV COG over the area at the coarsest
overview whose pixel is no larger than the area's, in the product's projection. The worker averages, filters and
classes them itself.

The search of every pass and every window are kept in the cache (`sentinel1_tiles/<area>/`), so later runs read
nothing remote. The cache of the former monitor (`sentinel1/<area>/<date>.npz`) holds VV already filtered on the area
grid and cannot be used: the worker would filter it twice.
"""

import datetime as dt
import math
import os

import numpy as np
import requests

from river_benchmark.sources.cache import cached_json, log, save_npz
from river_benchmark.sources.windows import PAD_PIXELS, product_window

STAC_SEARCH = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
COLLECTION = "sentinel-1-rtc"
SAS_TOKEN = f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{COLLECTION}"
MAX_PAGES = 20


def tiles_dir(area_id: str, cache_dir: str) -> str:
    return os.path.join(cache_dir, "sentinel1_tiles", area_id)


def search_scenes(bbox, first: dt.date, last: dt.date, post=requests.post, get=requests.get) -> list[dict]:
    """[{id, date, href}] of the VV scenes over the bbox between two days, ordered by date and id."""
    body = {
        "collections": [COLLECTION],
        "bbox": list(bbox),
        "datetime": f"{first.isoformat()}T00:00:00Z/{last.isoformat()}T23:59:59Z",
        "limit": 100,
    }
    r = post(STAC_SEARCH, json=body, timeout=120)
    r.raise_for_status()
    page, scenes = r.json(), []
    for _ in range(MAX_PAGES):
        for item in page.get("features", []):
            href = item.get("assets", {}).get("vv", {}).get("href")
            when = item.get("properties", {}).get("datetime", "")
            if href and len(when) >= 10:
                scenes.append({"id": item["id"], "date": when[:10], "href": href})
        nxt = next((link for link in page.get("links", []) if link.get("rel") == "next"), None)
        if nxt is None:
            break
        if nxt.get("method", "GET").upper() == "POST" and "body" in nxt:
            r = post(nxt["href"], json=nxt["body"], timeout=120)
        else:
            r = get(nxt["href"], timeout=120)
        r.raise_for_status()
        page = r.json()
    return sorted(scenes, key=lambda s: (s["date"], s["id"]))


def access_token(get=requests.get) -> str:
    r = get(SAS_TOKEN, timeout=60)
    r.raise_for_status()
    return r.json()["token"]


def signed(href: str, token: str) -> str:
    return f"{href}{'&' if '?' in href else '?'}{token}"


def overview_for(width0: int, res0: float, factors: list[int], pixel_m: float) -> int:
    """The coarsest level (0 = full resolution, k = the k-th overview) whose pixel is no larger than pixel_m
    (Cog.levelFor)."""
    chosen = 0
    for k, f in enumerate(factors, start=1):
        if res0 * width0 / math.ceil(width0 / f) <= pixel_m * 1.0001:
            chosen = k
    return chosen


def read_tile(url: str, bbox, pixel_m: float) -> dict | None:
    """{epsg, x0, y0, dx, dy, vv} of the bbox's window of one VV COG (linear power, NaN no data); None when the scene
    has no data there."""
    import rasterio
    from rasterio.windows import Window

    env = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "2"}
    with rasterio.Env(**env):
        with rasterio.open(url) as src:
            level = overview_for(src.width, abs(src.res[0]), src.overviews(1), pixel_m)
        kwargs = {} if level == 0 else {"overview_level": level - 1}
        with rasterio.open(url, **kwargs) as src:
            t = src.transform
            epsg = src.crs.to_epsg()
            x0, y0 = t.c + t.a / 2, t.f + t.e / 2
            r0, r1, c0, c1 = product_window(bbox, epsg, x0, y0, t.a, t.e, src.width, src.height, PAD_PIXELS)
            if r1 <= r0 or c1 <= c0:
                return None
            vv = src.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype(np.float32)
            nodata = src.nodata
    if nodata is not None and not math.isnan(nodata):
        vv[vv == np.float32(nodata)] = np.nan
    if not np.isfinite(vv).any():
        return None
    return {"epsg": epsg, "x0": x0 + c0 * t.a, "y0": y0 + r0 * t.e, "dx": t.a, "dy": t.e, "vv": vv}


def tile_path(area_id: str, cache_dir: str, scene_id: str, pixel_m: float = 20.0) -> str:
    """Where a scene's window read for `pixel_m` is cached: `<scene>.npz` for the area's 20 m pixel (the files cached
    before other pixels were read), `<scene>_<pixel>m.npz` otherwise (10 m: `sentinel1.pixel_m`)."""
    suffix = "" if round(pixel_m) == 20 else f"_{round(pixel_m)}m"
    return os.path.join(tiles_dir(area_id, cache_dir), f"{scene_id}{suffix}.npz")


def cached_tile(area_id: str, cache_dir: str, scene: dict, bbox, pixel_m: float, token, read=read_tile):
    """A scene's window through the cache (None, stored too, when it has no data over the area)."""
    path = tile_path(area_id, cache_dir, scene["id"], pixel_m)
    if not os.path.exists(path):
        log.info("Sentinel-1: reading %s", scene["id"])
        tile = read(signed(scene["href"], token()), bbox, pixel_m)
        if tile is None:
            save_npz(path, empty=np.array(True))
        else:
            m = np.array([tile["x0"], tile["y0"], tile["dx"], tile["dy"]], np.float64)
            save_npz(path, empty=np.array(False), epsg=np.int32(tile["epsg"]), meta=m, vv=tile["vv"])
    return path


def load_tile(path: str) -> dict | None:
    with np.load(path) as z:
        if bool(z["empty"]):
            return None
        x0, y0, dx, dy = (float(v) for v in z["meta"])
        return {"epsg": int(z["epsg"]), "x0": x0, "y0": y0, "dx": dx, "dy": dy, "vv": z["vv"]}


def pass_scenes(area_id: str, bbox, day: dt.date, max_days: int, cache_dir: str, search=search_scenes) -> list[dict]:
    """The scenes the backend would find for a pass, frozen in the cache."""
    path = os.path.join(tiles_dir(area_id, cache_dir), f"search_{day.isoformat()}_{max_days}d.json")
    first, last = day - dt.timedelta(days=max_days), day + dt.timedelta(days=max_days)
    return cached_json(path, lambda: search(bbox, first, last))


def pass_tiles(
    area_id: str,
    bbox,
    pixel_m: float,
    day: dt.date,
    max_days: int,
    cache_dir: str,
    read=read_tile,
    search=search_scenes,
    token=access_token,
) -> dict[str, list[str]]:
    """{date: [cached tile paths with data]} of the scenes near a pass, dates and scenes in the backend's order."""
    box = {}

    def lazy_token():
        if "token" not in box:
            box["token"] = token()
        return box["token"]

    out: dict[str, list[str]] = {}
    for scene in pass_scenes(area_id, bbox, day, max_days, cache_dir, search):
        path = cached_tile(area_id, cache_dir, scene, bbox, pixel_m, lazy_token, read)
        with np.load(path) as z:
            has_data = not bool(z["empty"])
        if has_data:
            out.setdefault(scene["date"], []).append(path)
    return out
