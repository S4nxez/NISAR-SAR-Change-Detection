"""The OpenStreetMap places of an area, with the water access people use: the generator of the area's first community
list, recovered from processing/src/lifeline/sources/places.py (removed in #27) and kept here so the snapshot in
sources/ can be refreshed and audited.

  - Places are OSM nodes tagged place=town|village|hamlet|isolated_dwelling|locality with a name, inside the area.
  - A place node marks the middle of a settlement, which for a town can be a kilometre or more from its waterfront.
    Each place gets the access people use: a place called "Porto de X" / "Porto X" near X (within PORT_MAX_M) is X's
    port, becomes X's access point and is dropped as a community; otherwise the nearest landing (ferry terminal, pier,
    harbour) within the area's `access_snap_m` for the place kind.
  - The hub town is taken out of the list; its access goes to "hub_access".

The paths (every highway) and waterways of the area are a second snapshot (`fetch_access`, `access_collection`),
read by access.py.
"""

import json
import math
import urllib.parse
import urllib.request
from collections.abc import Callable

from area_data.geo import M_PER_DEG_LAT, M_PER_DEG_LON_EQUATOR, in_circle, metres
from area_data.model import Circle
from area_data.text import fold

PLACE_TYPES = "town|village|hamlet|isolated_dwelling|locality"
PORT_PREFIXES = ("PORTO DE ", "PORTO DO ", "PORTO DA ", "PORTO ")
PORT_MAX_M = 5000  # a "Porto de X" further than this from X is another place
OVERPASS_MIRRORS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
ATTRIBUTION = "© OpenStreetMap contributors (ODbL)"
USER_AGENT = "area-data/0.1 (study area checks)"

Query = Callable[[str], dict]


def overpass(query: str, post: Callable[[str, bytes], dict] | None = None) -> dict:
    """The JSON answer of an Overpass query, trying each mirror in turn."""
    post = post or _post
    last: Exception | None = None
    for url in OVERPASS_MIRRORS:
        try:
            return post(url, urllib.parse.urlencode({"data": query}).encode())
        except (OSError, ValueError) as error:
            last = error
    raise SystemExit(f"OpenStreetMap (Overpass) is not answering: {last}")


def _post(url: str, body: bytes) -> dict:
    request = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def circle_box(circle: Circle) -> str:
    """Overpass bounding box (south, west, north, east) of the circle."""
    dlat = circle.radius_m / M_PER_DEG_LAT
    dlon = circle.radius_m / (M_PER_DEG_LON_EQUATOR * math.cos(math.radians(circle.lat)))
    return f"({circle.lat - dlat:.4f},{circle.lon - dlon:.4f},{circle.lat + dlat:.4f},{circle.lon + dlon:.4f})"


def place_from_element(element: dict) -> dict | None:
    """Overpass place node -> place dict, None when it has no name."""
    tags = element.get("tags", {})
    if not tags.get("name"):
        return None
    place = {
        "id": f"osm{element['id']}",
        "name": tags["name"],
        "place": tags.get("place"),
        "lon": round(element["lon"], 6),
        "lat": round(element["lat"], 6),
    }
    if tags.get("population", "").isdigit():
        place["population"] = int(tags["population"])
    return place


def landing_from_element(element: dict) -> dict:
    """Overpass ferry terminal, pier or harbour (node, way or relation) -> {lon, lat, kind}."""
    tags, centre = element.get("tags", {}), element.get("center", element)
    if tags.get("amenity") == "ferry_terminal":
        kind = "ferry terminal"
    elif tags.get("man_made") == "pier":
        kind = "pier"
    else:
        kind = "harbour"
    return {"lon": round(centre["lon"], 6), "lat": round(centre["lat"], 6), "kind": kind}


def fetch(circle: Circle, query: Query = overpass) -> tuple[list[dict], list[dict], str]:
    """The named places and the landings of the area's box, and the date of the OSM data (Overpass osm_base)."""
    box = circle_box(circle)
    places = query(f'[out:json][timeout:90];(node["place"~"^({PLACE_TYPES})$"]{box};);out body;')
    landings = query(
        f'[out:json][timeout:90];(nwr["amenity"="ferry_terminal"]{box};nwr["harbour"]{box};'
        f'nwr["landuse"~"^(port|harbour)$"]{box};nwr["man_made"="pier"]{box};);out center tags;'
    )
    osm_base = places.get("osm3s", {}).get("timestamp_osm_base", "")
    named = [p for p in map(place_from_element, places.get("elements", [])) if p]
    return named, [landing_from_element(e) for e in landings.get("elements", [])], osm_base


def line_from_element(element: dict) -> dict | None:
    """Overpass way with its geometry -> GeoJSON LineString feature of the access snapshot: `kind` path (a highway)
    or waterway, its OSM `tag` value and `name`. None for a way that is neither or has fewer than two points."""
    tags = element.get("tags", {})
    if tags.get("highway"):
        kind, tag = "path", tags["highway"]
    elif tags.get("waterway"):
        kind, tag = "waterway", tags["waterway"]
    else:
        return None
    points = [[round(p["lon"], 7), round(p["lat"], 7)] for p in element.get("geometry", [])]
    if len(points) < 2:
        return None
    properties = {"id": f"osm-way-{element['id']}", "kind": kind, "tag": tag}
    if tags.get("name"):
        properties["name"] = tags["name"]
    return {"type": "Feature", "properties": properties, "geometry": {"type": "LineString", "coordinates": points}}


def fetch_access(circle: Circle, query: Query = overpass) -> tuple[list[dict], str]:
    """The paths (every highway) and waterways of the area's box as snapshot features, and the date of the data."""
    box = circle_box(circle)
    answer = query(f'[out:json][timeout:180];(way["highway"]{box};way["waterway"]{box};);out geom tags;')
    lines = [line for line in map(line_from_element, answer.get("elements", [])) if line]
    return lines, answer.get("osm3s", {}).get("timestamp_osm_base", "")


def access_collection(circle: Circle, lines: list[dict], osm_base: str = "") -> dict:
    """GeoJSON of the area's paths and waterways: the ways with a point within the circle, sorted by id, so the same
    data gives the same file."""
    kept = [line for line in lines if any(in_circle(circle, lon, lat) for lon, lat in line["geometry"]["coordinates"])]
    collection: dict = {"type": "FeatureCollection", "attribution": ATTRIBUTION}
    if osm_base:
        collection["osm_base"] = osm_base
    collection["features"] = sorted(kept, key=lambda line: line["properties"]["id"])
    return collection


def _port_owner(folded_name: str, by_name: dict[str, list[dict]]) -> str | None:
    for prefix in PORT_PREFIXES:
        if folded_name.startswith(prefix):
            owner = folded_name[len(prefix) :]
            return owner if owner in by_name else None
    return None


def assign_access(places: list[dict], landings: list[dict], snap_m: dict[str, float]) -> list[dict]:
    """The places with the water access people use (see the module doc); the ports that became one are left out."""
    by_name: dict[str, list[dict]] = {}
    for p in places:
        by_name.setdefault(fold(p["name"]), []).append(p)
    ports = set()
    for p in places:
        owner = _port_owner(fold(p["name"]), by_name)
        if owner is None:
            continue
        owners = [o for o in by_name[owner] if metres(o["lon"], o["lat"], p["lon"], p["lat"]) <= PORT_MAX_M]
        for o in owners:
            o["access"], o["access_source"] = [p["lon"], p["lat"]], f"port: {p['name']}"
        if owners:
            ports.add(id(p))
    kept = [p for p in places if id(p) not in ports]
    for p in kept:
        if "access" in p:
            continue
        limit = snap_m.get(p.get("place"), snap_m.get("default", 0))
        nearest = min(
            ((metres(p["lon"], p["lat"], ld["lon"], ld["lat"]), ld) for ld in landings),
            key=lambda t: t[0],
            default=None,
        )
        if nearest is not None and 0 < nearest[0] <= limit:
            p["access"], p["access_source"] = [nearest[1]["lon"], nearest[1]["lat"]], nearest[1]["kind"]
    return kept


def places_collection(circle: Circle, hub_name: str, places: list[dict], osm_base: str = "") -> dict:
    """GeoJSON of the area's places: the hub town is taken out (its access, if any, goes to "hub_access") and so are
    the places outside the area. Sorted by name, then id, so the same data gives the same file."""
    hub = next((p for p in places if fold(p["name"]) == fold(hub_name)), None)
    kept = [p for p in places if p is not hub and in_circle(circle, p["lon"], p["lat"])]
    features = [
        {
            "type": "Feature",
            "properties": {k: v for k, v in p.items() if k not in ("lon", "lat")},
            "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]},
        }
        for p in sorted(kept, key=lambda p: (p["name"], p["id"]))
    ]
    collection: dict = {"type": "FeatureCollection", "attribution": ATTRIBUTION}
    if osm_base:
        collection["osm_base"] = osm_base
    collection["features"] = features
    if hub and hub.get("access"):
        collection["hub_access"] = {"lon": hub["access"][0], "lat": hub["access"][1], "source": hub["access_source"]}
    return collection
