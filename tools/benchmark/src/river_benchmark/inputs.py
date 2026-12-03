"""The assess_pass job of an exam pass, built as the backend stages it (StagingService.inputs), with its rasters in
memory instead of the backend's raster store."""

import datetime as dt
import os

import numpy as np
from worker.domain.passes import AssessPassInputs, Granule, PassInfo, Sentinel1Date
from worker.domain.rasters import XY, Unit

from river_benchmark.area import Area
from river_benchmark.rasters import MemoryRasters, meta
from river_benchmark.sources import gauge as gauges
from river_benchmark.sources import nisar, sentinel1


class NoGranule(LookupError):
    """No granule of the pass has an HH window over the area (e.g. a VV-only DV acquisition): the backend would not
    stage the pass, so the exam skips it."""


class Inputs:
    """Where an exam pass's inputs come from: the cache folder and, for what it still misses, the Earthdata token
    (NISAR windows) and Planetary Computer (Sentinel-1, no account). Functions are injectable for the tests."""

    def __init__(self, cache_dir: str, token: str | None = None, window=nisar.granule_window, s1_tiles=None):
        self.cache_dir, self.token = cache_dir, token
        self._window = window
        self._s1_tiles = s1_tiles or sentinel1.pass_tiles

    def assess_pass(self, area: Area, p: dict, gauge_series: dict | None) -> tuple[AssessPassInputs, MemoryRasters]:
        """The job inputs of a frozen pass (nisar.frozen_passes); NoGranule when no HH window reaches the area."""
        rasters = MemoryRasters()
        day = dt.date.fromisoformat(p["date"])
        granules = []
        for g in p["granules"]:
            window = self._window(area.id, area.grid.bbox, g, self.cache_dir, self.token)
            if window is None or "HHHH" not in window["bands"]:
                continue
            crs, origin, step = f"EPSG:{window['epsg']}", XY(window["x0"], window["y0"]), XY(window["dx"], window["dy"])
            refs = {}
            for band, key in (("HHHH", "hh"), ("HVHV", "hv")):
                if band in window["bands"]:
                    arr = window["bands"][band]
                    refs[key] = rasters.add(
                        f"{p['id']}/{g['name']}/{band}", meta(arr, Unit.LINEAR_POWER, crs, origin, step), _const(arr)
                    )
            granules.append(Granule(g["name"], int(g.get("frame", 0)), refs["hh"], refs.get("hv")))
        if not granules:
            raise NoGranule(f"{p['id']}: no HH granule reaches the area")
        method = area.spec.method
        gauge_days = (method.sentinel1.max_days if method.sentinel1 else 0) + 1
        inputs = AssessPassInputs(
            area=area.spec,
            pass_info=PassInfo(p["id"], day, p.get("time_utc", ""), int(p["track"]), p["direction"]),
            granules=tuple(granules),
            gauge=gauges.pass_gauge(gauge_series, area.gauge_code, day, gauge_days),
            occurrence=self._occurrence(area, rasters),
            sentinel1_candidates=self._sentinel1(area, day, rasters),
        )
        return inputs, rasters

    def _occurrence(self, area: Area, rasters: MemoryRasters):
        occ = area.occurrence()
        if occ is None:
            return None
        g = area.grid
        return rasters.add("occurrence", meta(occ, Unit.PERCENT, g.crs, g.origin, g.step, 255.0), _const(occ))

    def _sentinel1(self, area: Area, day: dt.date, rasters: MemoryRasters) -> tuple[Sentinel1Date, ...]:
        s1 = area.spec.method.sentinel1
        if s1 is None:
            return ()
        pixel_m = s1.pixel_m or area.grid.pixel_m  # the backend's Method.Sentinel1Method.stagingPixelM
        tiles = self._s1_tiles(area.id, area.grid.bbox, pixel_m, day, s1.max_days, self.cache_dir)
        dates = []
        for date, paths in tiles.items():
            refs = []
            for path in paths:
                tile = sentinel1.load_tile(path)
                m = meta(
                    tile["vv"],
                    Unit.LINEAR_POWER,
                    f"EPSG:{tile['epsg']}",
                    XY(tile["x0"], tile["y0"]),
                    XY(tile["dx"], tile["dy"]),
                )
                refs.append(rasters.add(f"sentinel1/{os.path.basename(path)}", m, _loader(path)))
            dates.append(Sentinel1Date(dt.date.fromisoformat(date), tuple(refs)))
        return tuple(dates)


def _const(arr: np.ndarray):
    return lambda: arr


def _loader(path: str):
    return lambda: sentinel1.load_tile(path)["vv"]
