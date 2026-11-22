"""What the maps say about each community's access besides the radar (docs/community-classes.md), from the
OpenStreetMap snapshot of the area's paths and waterways (sources/<id>_osm_access.geojson, `area-data osm`):

  - `mapped_water_m`: distance from the community to the nearest mapped waterway (river, stream, canal), when one is
    within `water_search_m`. The worker compares it with the area's access radius: a waterway the radar never saw
    near a community makes it `unresolved` (unseen channel) instead of `inland`.
  - `land_links`: the hub and the other communities it reaches along mapped land paths (roads, tracks, paths), each
    with the length of the way there, nearest first, up to `max_path_km`. A community joins the paths when one passes
    within `snap_m`; the hub when a path enters its radius. The worker makes a community linked to the hub `road`,
    and one linked to monitored communities `dependent` on them.

Missing paths are the usual case in the rural Amazon (trails under the canopy are seldom mapped), so a missing link
proves nothing; a mapped one is evidence of a way, not of supplies travelling along it.
"""

import heapq
import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from area_data.geo import M_PER_DEG_LAT, M_PER_DEG_LON_EQUATOR, metres

HUB = "hub"
# OpenStreetMap highway values that are not a way people travel along today
NOT_A_WAY = {"proposed", "construction", "abandoned", "disused", "razed", "platform", "raceway", "bus_stop", "no"}
# OpenStreetMap waterway values that can carry a boat (ditches and drains can't)
WATERWAYS = {"river", "stream", "canal", "tidal_channel"}
# Side of the cells of the spatial index, in degrees (about 1.1 km)
_CELL_DEG = 0.01
# Coordinates are compared at this many decimals (about 1 cm): shared OSM nodes have the same ones
_DECIMALS = 7


@dataclass(frozen=True)
class AccessParams:
    # A community this close to a mapped path is on it
    snap_m: float = 300.0
    # Land links longer than this along the paths are not kept
    max_path_km: float = 30.0
    # Waterways farther than this are not recorded
    water_search_m: float = 2000.0


@dataclass(frozen=True)
class Hub:
    lon: float
    lat: float
    radius_m: float


@dataclass(frozen=True)
class Line:
    """A mapped way: `path` (land) or `waterway`, with its OSM tag value and points as (lon, lat)."""

    kind: str
    tag: str
    points: tuple[tuple[float, float], ...]


def lines_of(collection: dict) -> list[Line]:
    """The lines of an access snapshot (GeoJSON LineStrings with `kind` and `tag`)."""
    return [
        Line(
            f["properties"]["kind"],
            f["properties"].get("tag", ""),
            tuple((float(lon), float(lat)) for lon, lat, *_ in f["geometry"]["coordinates"]),
        )
        for f in collection["features"]
    ]


def is_path(line: Line) -> bool:
    return line.kind == "path" and line.tag not in NOT_A_WAY


def is_waterway(line: Line) -> bool:
    return line.kind == "waterway" and line.tag in WATERWAYS


# --- geometry -------------------------------------------------------------------------------------------------------


def _key(point: tuple[float, float]) -> tuple[float, float]:
    return round(point[0], _DECIMALS), round(point[1], _DECIMALS)


def _project(
    lon: float, lat: float, a: tuple[float, float], b: tuple[float, float]
) -> tuple[float, tuple[float, float]]:
    """Distance in metres from the point to the segment a-b, and the closest point of the segment."""
    k = M_PER_DEG_LON_EQUATOR * math.cos(math.radians(lat))
    ax, ay = (a[0] - lon) * k, (a[1] - lat) * M_PER_DEG_LAT
    bx, by = (b[0] - lon) * k, (b[1] - lat) * M_PER_DEG_LAT
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / length2))
    closest = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    return math.hypot(ax + t * dx, ay + t * dy), closest


def _cell(lon: float, lat: float) -> tuple[int, int]:
    return math.floor(lon / _CELL_DEG), math.floor(lat / _CELL_DEG)


class _Segments:
    """The segments of some lines, indexed by the cells they cross, for nearest-segment searches."""

    def __init__(self, lines: Iterable[Line]):
        self.segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
        self.cells: dict[tuple[int, int], list[int]] = defaultdict(list)
        for line in lines:
            for a, b in zip(line.points, line.points[1:], strict=False):
                index = len(self.segments)
                self.segments.append((a, b))
                (x0, y0), (x1, y1) = _cell(*a), _cell(*b)
                for x in range(min(x0, x1), max(x0, x1) + 1):
                    for y in range(min(y0, y1), max(y0, y1) + 1):
                        self.cells[(x, y)].append(index)

    def nearest(self, lon: float, lat: float, within_m: float):
        """(distance, closest point, segment) of the nearest segment within `within_m`, or None."""
        ring = math.ceil(within_m / (_CELL_DEG * M_PER_DEG_LAT)) + 1
        cx, cy = _cell(lon, lat)
        seen: set[int] = set()
        best = None
        for x in range(cx - ring, cx + ring + 1):
            for y in range(cy - ring, cy + ring + 1):
                for index in self.cells.get((x, y), ()):
                    if index in seen:
                        continue
                    seen.add(index)
                    a, b = self.segments[index]
                    distance, closest = _project(lon, lat, a, b)
                    if distance <= within_m and (best is None or (distance, index) < (best[0], best[2])):
                        best = (distance, closest, index)
        return best


# --- mapped waterways -----------------------------------------------------------------------------------------------


def mapped_water(points: dict[str, tuple[float, float]], lines: Sequence[Line], params: AccessParams) -> dict[str, int]:
    """Metres from each community to the nearest mapped waterway, for those with one within `water_search_m`."""
    segments = _Segments(line for line in lines if is_waterway(line))
    out = {}
    for cid, (lon, lat) in points.items():
        found = segments.nearest(lon, lat, params.water_search_m)
        if found is not None:
            out[cid] = round(found[0])
    return out


# --- land links -----------------------------------------------------------------------------------------------------


def land_links(
    points: dict[str, tuple[float, float]], hub: Hub, lines: Sequence[Line], params: AccessParams
) -> dict[str, list[dict]]:
    """The hub and the communities each community reaches along mapped paths, nearest first, up to `max_path_km`:
    {id: [{"to": id or "hub", "km": 12.3}]}, only for communities with at least one link."""
    paths = [line for line in lines if is_path(line)]
    graph: dict[object, list[tuple[object, float]]] = defaultdict(list)

    def connect(u, v, length: float) -> None:
        graph[u].append((v, length))
        graph[v].append((u, length))

    for line in paths:
        for a, b in zip(line.points, line.points[1:], strict=False):
            connect(_key(a), _key(b), metres(a[0], a[1], b[0], b[1]))
    hub_node = ("hub",)
    for node in list(graph):
        if metres(hub.lon, hub.lat, node[0], node[1]) <= hub.radius_m:
            connect(hub_node, node, 0.0)

    # Each community joins the paths at its closest point, through both ends of that segment
    segments = _Segments(paths)
    joined = []
    for cid, (lon, lat) in sorted(points.items()):
        found = segments.nearest(lon, lat, params.snap_m)
        if found is None:
            continue
        distance, closest, index = found
        a, b = segments.segments[index]
        node = ("community", cid)
        connect(node, _key(a), distance + metres(closest[0], closest[1], a[0], a[1]))
        connect(node, _key(b), distance + metres(closest[0], closest[1], b[0], b[1]))
        joined.append(cid)

    limit_m = params.max_path_km * 1000.0
    out: dict[str, list[dict]] = {}
    for cid in joined:
        reached = _reached(graph, ("community", cid), limit_m)
        links = []
        for node, distance in reached.items():
            if node == hub_node:
                links.append((distance, HUB))
            elif isinstance(node, tuple) and node[0] == "community" and node[1] != cid:
                links.append((distance, node[1]))
        if links:
            out[cid] = [{"to": to, "km": round(distance / 1000.0, 1)} for distance, to in sorted(links)]
    return out


def _reached(graph: dict, source, limit_m: float) -> dict:
    """Shortest distance to every node within `limit_m` of `source` (Dijkstra). Communities and the hub are ends of
    a way, never crossings: a link never runs through another community's point or through the hub's town."""
    best = {source: 0.0}
    queue = [(0.0, 0, source)]
    counter = 1
    done = set()
    while queue:
        distance, _, node = heapq.heappop(queue)
        if node in done:
            continue
        done.add(node)
        if node != source and isinstance(node, tuple) and isinstance(node[0], str):
            continue
        for neighbour, length in graph[node]:
            candidate = distance + length
            if candidate <= limit_m and candidate < best.get(neighbour, math.inf):
                best[neighbour] = candidate
                heapq.heappush(queue, (candidate, counter, neighbour))
                counter += 1
    return {node: distance for node, distance in best.items() if node in done}


# --- the communities file -------------------------------------------------------------------------------------------


def annotate(features: list[dict], hub: Hub, lines: Sequence[Line], params: AccessParams) -> None:
    """Sets `mapped_water_m` and `land_links` on the features of a communities collection (only where there is
    something to say), replacing what a previous run set."""
    points = {
        f["properties"]["id"]: (f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][1]) for f in features
    }
    water = mapped_water(points, lines, params)
    links = land_links(points, hub, lines, params)
    for f in features:
        properties = f["properties"]
        properties.pop("mapped_water_m", None)
        properties.pop("land_links", None)
        cid = properties["id"]
        if cid in water:
            properties["mapped_water_m"] = water[cid]
        if cid in links:
            properties["land_links"] = links[cid]
