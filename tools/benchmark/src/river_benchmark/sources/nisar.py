"""NISAR GCOV passes of the exam and the area's window of each granule.

The exam's passes are searched at ASF once and frozen in the cache (`asf_passes_<area>.json`): later runs see the same
granules even when ASF publishes a newer product of the same frame. The window of each granule (frequency A, HH and
HV in linear power, the centre of its first pixel and its step in the product's projection) is read over HTTP range
requests the first time (EARTHDATA_TOKEN) and kept in `windows/<area key>/<granule>.npz`; these files keep the format
of the cache of the former monitor, so its downloads are reused.
"""

import datetime as dt
import io
import os
import time

import numpy as np
import requests

from river_benchmark.sources.cache import USER_AGENT, cached_json, log, save_npz
from river_benchmark.sources.windows import product_window

ASF_SEARCH = "https://api.daac.asf.alaska.edu/services/search/param"
GRID = "science/LSAR/GCOV/grids/frequencyA"
BANDS = ("HHHH", "HVHV")
BLOCK = 4 * 1024 * 1024
ATTEMPTS = 5


# --- Search -----------------------------------------------------------------------------------------------------


def parse_name(name: str) -> dict:
    """NISAR_L2_PR_GCOV_033_161_A_176_2005_DHDH_A_20261023T100258_... -> fields."""
    p = name.split("_")
    return {
        "cycle": int(p[4]),
        "track": int(p[5]),
        "direction": p[6],
        "frame": int(p[7]),
        "mode": p[8],
        "pol": p[9],
        "start": dt.datetime.strptime(p[11], "%Y%m%dT%H%M%S"),
    }


def granule_rank(g: dict) -> tuple | None:
    """Sort key of the granules of one frame and day (lower is better), as the backend ranks them
    (GranuleChoice.java): final before provisional before beta, 20 MHz before 40 MHz, HH before other polarisations.
    None for unusable modes."""
    mode = g["mode"]
    if len(mode) < 2 or mode.startswith("00"):
        return None
    collection = g["collection"].upper()
    product = 2 if "BETA" in collection else 1 if "PROVISIONAL" in collection else 0
    return product, {"20": 0, "40": 1}.get(mode[:2], 2), 0 if g["pol"] in ("DHDH", "SHSH") else 1


def group_passes(features: list[dict]) -> dict[str, dict]:
    """ASF search features -> passes (the best granule of every frame of one track on one day), by pass id."""
    best = {}
    for feat in features:
        p = feat["properties"]
        name = p["fileName"]
        if not name.endswith(".h5"):
            continue
        g = parse_name(name)
        g.update(name=name, url=p["url"], collection=p["collectionName"])
        rank = granule_rank(g)
        if rank is None:
            continue
        key = (g["start"].date(), g["track"], g["frame"])
        if key not in best or rank < best[key][0]:
            best[key] = (rank, g)
    passes = {}
    for _, g in best.values():
        day = g["start"].date()
        pid = f"{day.isoformat()}_t{g['track']:03d}{g['direction']}"
        ps = passes.setdefault(
            pid,
            {
                "id": pid,
                "date": day.isoformat(),
                "track": g["track"],
                "direction": "ascending" if g["direction"] == "A" else "descending",
                "granules": [],
            },
        )
        ps["granules"].append(g)
    for ps in passes.values():
        ps["granules"].sort(key=lambda g: g["frame"])
        ps["time_utc"] = ps["granules"][0]["start"].strftime("%H:%M")
        for g in ps["granules"]:
            g["start"] = g["start"].strftime("%Y-%m-%d %H:%M:%S")
    return passes


def search(bbox, get=requests.get) -> dict[str, dict]:
    lon0, lat0, lon1, lat1 = bbox
    wkt = f"POLYGON(({lon0} {lat0},{lon1} {lat0},{lon1} {lat1},{lon0} {lat1},{lon0} {lat0}))"
    params = {
        "dataset": "NISAR",
        "processingLevel": "GCOV",
        "output": "geojson",
        "maxResults": "5000",
        "intersectsWith": wkt,
    }
    r = get(ASF_SEARCH, params=params, timeout=180, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    return group_passes(r.json().get("features", []))


def frozen_passes(area_id: str, bbox, pass_ids: list[str], cache_dir: str, search=search) -> list[dict]:
    """The exam's passes, oldest first, as frozen in the cache (searched at ASF on the first run)."""
    found = cached_json(os.path.join(cache_dir, f"asf_passes_{area_id}.json"), lambda: search(bbox))
    missing = sorted(set(pass_ids) - set(found))
    if missing:
        raise SystemExit(f"passes of the exam not found at ASF: {missing}")
    return sorted((found[pid] for pid in pass_ids), key=lambda p: (p["date"], p["id"]))


# --- Windows ----------------------------------------------------------------------------------------------------


def window_dir(area_id: str, bbox, cache_dir: str) -> str:
    """Folder of the windows of an area (a window depends on the area's bbox only)."""
    lon0, lat0, lon1, lat1 = bbox
    key = f"{area_id}_{lon0:.5f}_{lat0:.5f}_{lon1:.5f}_{lat1:.5f}".replace("-", "m")
    return os.path.join(cache_dir, "windows", key)


def window_path(area_id: str, bbox, granule: dict, cache_dir: str) -> str:
    name = os.path.basename(granule.get("name") or granule["url"]).removesuffix(".h5")
    return os.path.join(window_dir(area_id, bbox, cache_dir), name + ".npz")


def load_window(path: str) -> dict | None:
    """{epsg, x0, y0, dx, dy, bands: {HHHH, HVHV?}} of a cached window; None when the granule misses the area."""
    with np.load(path) as z:
        if bool(z["empty"]):
            return None
        x0, y0, dx, dy = (float(v) for v in z["meta"])
        bands = {k[5:]: z[k] for k in z.files if k.startswith("band_")}
        return {"epsg": int(z["epsg"]), "x0": x0, "y0": y0, "dx": dx, "dy": dy, "bands": bands}


def save_window(path: str, window: dict | None) -> None:
    """Store a window (None too, so a granule that misses the area is not opened again)."""
    if window is None:
        save_npz(path, compressed=False, empty=np.array(True))
        return
    m = np.array([window["x0"], window["y0"], window["dx"], window["dy"]], np.float64)
    bands = {"band_" + b: a for b, a in window["bands"].items()}
    save_npz(path, compressed=False, empty=np.array(False), epsg=np.int32(window["epsg"]), meta=m, **bands)


class RemoteFile(io.RawIOBase):
    """Seekable read-only view of a remote file through HTTP range requests (block cache). The product URL redirects
    to a signed location that expires: on 401/403 the file is signed again."""

    def __init__(self, url: str, token: str, session=None, retry_wait: float = 2.0) -> None:
        super().__init__()
        self.src, self.token, self.retry_wait = url, token, retry_wait
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.pos, self.blocks = 0, {}
        self._sign()

    def _sign(self) -> None:
        r = self.session.get(
            self.src, headers={"Range": "bytes=0-0", "Authorization": "Bearer " + self.token}, timeout=90
        )
        if r.status_code in (401, 403):
            raise PermissionError(f"Earthdata refused the token (HTTP {r.status_code}); check that it has not expired")
        r.raise_for_status()
        self.url = r.url
        self.size = int(r.headers["Content-Range"].split("/")[1])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, off: int, whence: int = io.SEEK_SET) -> int:
        self.pos = off if whence == io.SEEK_SET else self.pos + off if whence == io.SEEK_CUR else self.size + off
        return self.pos

    def _block(self, i: int) -> bytes:
        if i in self.blocks:
            return self.blocks[i]
        a, b = i * BLOCK, min(self.size, (i + 1) * BLOCK) - 1
        last = None
        for attempt in range(ATTEMPTS):
            try:
                r = self.session.get(self.url, headers={"Range": f"bytes={a}-{b}"}, timeout=180)
                if r.status_code in (401, 403):
                    last = PermissionError(f"HTTP {r.status_code} reading {self.src}")
                    self._sign()
                    continue
                r.raise_for_status()
                if len(r.content) != b - a + 1:
                    raise OSError(f"short read: {len(r.content)} of {b - a + 1} bytes")
                self.blocks[i] = r.content
                return r.content
            except (requests.RequestException, OSError) as e:
                last = e
                if attempt < ATTEMPTS - 1:
                    time.sleep(self.retry_wait * (1 + 1.5 * attempt))
        raise OSError(f"could not read bytes {a}-{b} of {self.src}") from last

    def readinto(self, buf) -> int:
        n = max(0, min(len(buf), self.size - self.pos))
        out, done = memoryview(buf).cast("B"), 0
        while done < n:
            i, off = divmod(self.pos + done, BLOCK)
            blk = self._block(i)
            k = min(n - done, len(blk) - off)
            out[done : done + k] = blk[off : off + k]
            done += k
        self.pos += n
        return n


def read_window(bbox, url: str, token: str, open_remote=RemoteFile) -> dict | None:
    """The bbox's window of one granule, cut as the backend cuts it (GcovGranuleWindows.java); None when the granule
    has no HH or does not reach the area."""
    import h5py

    with open_remote(url, token) as remote, h5py.File(remote, "r") as f:
        fa = f[GRID]
        if "HHHH" not in fa:
            return None
        epsg = int(np.asarray(fa["projection"][()]).ravel()[0])
        xs, ys = fa["xCoordinates"][()], fa["yCoordinates"][()]
        dx, dy = float(xs[1] - xs[0]), float(ys[1] - ys[0])
        r0, r1, c0, c1 = product_window(bbox, epsg, float(xs[0]), float(ys[0]), dx, dy, len(xs), len(ys))
        if c1 - c0 < 10 or r1 - r0 < 10:
            return None
        bands = {b: fa[b][r0:r1, c0:c1].astype(np.float32) for b in BANDS if b in fa}
    return {"epsg": epsg, "x0": float(xs[c0]), "y0": float(ys[r0]), "dx": dx, "dy": dy, "bands": bands}


def granule_window(area_id: str, bbox, granule: dict, cache_dir: str, token: str | None, read=read_window):
    """A granule's window through the cache; downloading it needs the Earthdata token."""
    path = window_path(area_id, bbox, granule, cache_dir)
    if not os.path.exists(path):
        if not token:
            raise SystemExit(f"{granule['name']} is not in the cache: set EARTHDATA_TOKEN to download its window")
        log.info("NISAR: reading the window of %s", granule["name"])
        save_window(path, read(bbox, granule["url"], token))
    return load_window(path)
