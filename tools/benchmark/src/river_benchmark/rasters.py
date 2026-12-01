"""Rasters handed to the worker in memory, as the backend's raster API would hand them.

The worker reads every raster a job references through a RasterSource port. Here the job's rasters are numpy arrays
(cached granule windows, Sentinel-1 tiles, the occurrence layer), registered under backend-like paths and turned into
contract rasters (raw little-endian bodies) only when the worker reads them.
"""

from collections.abc import Callable

import numpy as np
from worker.adapters.imaging.arrays import to_array
from worker.domain.area import AreaGrid
from worker.domain.rasters import RASTER_PATH, XY, DType, Raster, RasterMeta, RasterRef, Unit, WaterClass

_DTYPES = {DType.UINT8: "<u1", DType.FLOAT32: "<f4"}


def meta(array: np.ndarray, unit: Unit, crs: str, origin: XY, step: XY, nodata=None) -> RasterMeta:
    dtype = DType.UINT8 if array.dtype == np.uint8 else DType.FLOAT32
    if dtype == DType.FLOAT32 and nodata is None:
        nodata = "NaN"
    return RasterMeta(array.shape[1], array.shape[0], dtype, nodata, unit, crs, origin, step)


def to_raster(array: np.ndarray, m: RasterMeta) -> Raster:
    return Raster(m, np.ascontiguousarray(array, dtype=_DTYPES[m.dtype]).tobytes())


class MemoryRasters:
    """A RasterSource over arrays loaded on demand: `add` registers a loader and returns the reference a job carries."""

    def __init__(self) -> None:
        self._loaders: dict[str, tuple[RasterMeta, Callable[[], np.ndarray]]] = {}

    def add(self, name: str, m: RasterMeta, load: Callable[[], np.ndarray]) -> RasterRef:
        href = RASTER_PATH + name
        self._loaders[href] = (m, load)
        return RasterRef(href, m)

    def read(self, ref: RasterRef) -> Raster:
        m, load = self._loaders[ref.href]
        return to_raster(load(), m)


def water_layers(raster: Raster) -> dict[str, np.ndarray]:
    """water (open water: wide, narrow or only seen by Sentinel-1), valid, vegetated and sentinel1 (the open water only
    Sentinel-1 sees) masks of a `water` result raster."""
    codes = to_array(raster)
    sentinel1 = np.isin(codes, (WaterClass.SENTINEL1, WaterClass.SENTINEL1_IN_GAP))
    return {
        "water": np.isin(codes, (WaterClass.WIDE, WaterClass.NARROW)) | sentinel1,
        "valid": codes != WaterClass.NO_DATA,
        "vegetated": codes == WaterClass.VEGETATED,
        "sentinel1": sentinel1,
    }


def full_resolution(raster: Raster | None, grid: AreaGrid) -> np.ndarray | None:
    """The `radar` result raster (filtered HH in dB over 2 x 2 area pixels) back on the area grid, each value repeated
    over its four pixels; the odd last row and column the worker drops stay NaN."""
    if raster is None:
        return None
    half = to_array(raster).astype(np.float32)
    out = np.full((grid.height, grid.width), np.nan, np.float32)
    full = np.repeat(np.repeat(half, 2, axis=0), 2, axis=1)
    out[: full.shape[0], : full.shape[1]] = full
    return out
