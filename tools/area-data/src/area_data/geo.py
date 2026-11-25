"""Distances and grouping of points on the ground (lon/lat in degrees, distances in metres)."""

import math
from collections import defaultdict
from collections.abc import Sequence

from area_data.model import Circle

M_PER_DEG_LAT = 110_574.0
M_PER_DEG_LON_EQUATOR = 111_320.0


def metres(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Distance between two points, equirectangular: under 0.1% error at the few tens of km of an area."""
    x = (lon2 - lon1) * M_PER_DEG_LON_EQUATOR * math.cos(math.radians((lat1 + lat2) / 2))
    y = (lat2 - lat1) * M_PER_DEG_LAT
    return math.hypot(x, y)


def in_circle(circle: Circle, lon: float, lat: float, margin_m: float = 0.0) -> bool:
    return metres(circle.lon, circle.lat, lon, lat) <= circle.radius_m + margin_m


def _segment_distance_m(circle: Circle, a: Sequence[float], b: Sequence[float]) -> float:
    """Distance from the circle's centre to the segment a-b, on a local plane around the centre."""
    k = M_PER_DEG_LON_EQUATOR * math.cos(math.radians(circle.lat))
    ax, ay = (a[0] - circle.lon) * k, (a[1] - circle.lat) * M_PER_DEG_LAT
    bx, by = (b[0] - circle.lon) * k, (b[1] - circle.lat) * M_PER_DEG_LAT
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / length2))
    return math.hypot(ax + t * dx, ay + t * dy)


def _contains(ring: Sequence[Sequence[float]], lon: float, lat: float) -> bool:
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, list(ring[1:]) + [ring[0]], strict=True):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def polygon_meets_circle(polygons: Sequence[Sequence[Sequence[Sequence[float]]]], circle: Circle) -> bool:
    """Whether a (multi)polygon, as GeoJSON MultiPolygon coordinates, touches the circle."""
    for rings in polygons:
        outer = rings[0]
        if _contains(outer, circle.lon, circle.lat):
            return True
        for ring in rings:
            for a, b in zip(ring, list(ring[1:]) + [ring[0]], strict=True):
                if _segment_distance_m(circle, a, b) <= circle.radius_m:
                    return True
    return False


def single_link_groups(points: Sequence[tuple[float, float]], link_m: float) -> list[list[int]]:
    """Indices of the points grouped so that two points closer than `link_m` are always in the same group."""
    parent = list(range(len(points)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    # Cells at least link_m wide in both directions: neighbours closer than link_m are in adjacent cells
    cell = link_m / M_PER_DEG_LAT
    cells: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, (lon, lat) in enumerate(points):
        cells[(math.floor(lon / cell), math.floor(lat / cell))].append(i)
    for (cx, cy), members in cells.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cells.get((cx + dx, cy + dy), ()):
                    for i in members:
                        if i < j and metres(*points[i], *points[j]) <= link_m:
                            a, b = root(i), root(j)
                            if a != b:
                                parent[a] = b
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(points)):
        groups[root(i)].append(i)
    return sorted(groups.values(), key=lambda g: g[0])


def median_point(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
    """Coordinate-wise median: the middle of a settlement, not pulled by its few outlying houses."""
    lons = sorted(p[0] for p in points)
    lats = sorted(p[1] for p in points)
    mid = len(points) // 2
    if len(points) % 2:
        return lons[mid], lats[mid]
    return (lons[mid - 1] + lons[mid]) / 2, (lats[mid - 1] + lats[mid]) / 2


_GEOHASH_ALPHABET = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash(lon: float, lat: float, length: int = 8) -> str:
    """The standard geohash of a point: 8 characters are a cell of about 38 m x 19 m. Points close together share a
    prefix, and the hash decodes back to the cell."""
    lon_range, lat_range = [-180.0, 180.0], [-90.0, 90.0]
    chars, bits, value, even = [], 0, 0, True
    while len(chars) < length:
        ranges, coordinate = (lon_range, lon) if even else (lat_range, lat)
        middle = (ranges[0] + ranges[1]) / 2
        value <<= 1
        if coordinate >= middle:
            value |= 1
            ranges[0] = middle
        else:
            ranges[1] = middle
        even = not even
        bits += 1
        if bits == 5:
            chars.append(_GEOHASH_ALPHABET[value])
            bits, value = 0, 0
    return "".join(chars)
