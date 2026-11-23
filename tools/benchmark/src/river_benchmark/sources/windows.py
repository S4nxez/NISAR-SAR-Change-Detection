"""The window of a product grid that covers the area's bbox, as the backend cuts it (ProductWindow.java)."""

import math

import numpy as np

EDGE_POINTS = 50
PAD_PIXELS = 8


def edge_lonlat(bbox, n: int = EDGE_POINTS) -> tuple[np.ndarray, np.ndarray]:
    """n points per side along the edge of a lon/lat box."""
    lon0, lat0, lon1, lat1 = bbox
    t = np.linspace(0.0, 1.0, n)
    lon = np.concatenate([lon0 + t * (lon1 - lon0), np.full(n, lon1), lon1 - t * (lon1 - lon0), np.full(n, lon0)])
    lat = np.concatenate([np.full(n, lat0), lat0 + t * (lat1 - lat0), np.full(n, lat1), lat1 - t * (lat1 - lat0)])
    return lon, lat


def projected_range(bbox, epsg: int) -> tuple[float, float, float, float]:
    """(min x, min y, max x, max y) of the box's edge in the product's projection."""
    if epsg == 4326:
        return tuple(bbox)
    from pyproj import Transformer

    x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(*edge_lonlat(bbox))
    return float(np.min(x)), float(np.min(y)), float(np.max(x)), float(np.max(y))


def product_window(bbox, epsg, x0, y0, dx, dy, width, height, pad_pixels=PAD_PIXELS) -> tuple[int, int, int, int]:
    """(r0, r1, c0, c1) of the product grid (first pixel centre x0, y0; signed steps) that holds the box plus
    pad_pixels; empty (r1 <= r0 or c1 <= c0) when the product does not reach it."""
    min_x, min_y, max_x, max_y = projected_range(bbox, epsg)
    pad_x, pad_y = pad_pixels * abs(dx), pad_pixels * abs(dy)
    ca, cb = (min_x - pad_x - x0) / dx, (max_x + pad_x - x0) / dx
    ra, rb = (min_y - pad_y - y0) / dy, (max_y + pad_y - y0) / dy
    c0 = max(0, math.floor(min(ca, cb)))
    c1 = min(width, math.ceil(max(ca, cb)) + 1)
    r0 = max(0, math.floor(min(ra, rb)))
    r1 = min(height, math.ceil(max(ra, rb)) + 1)
    return r0, max(r0, r1), c0, max(c0, c1)
