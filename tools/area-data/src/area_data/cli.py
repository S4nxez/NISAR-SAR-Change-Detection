"""area-data: checks of an area's communities against the census and satellite imagery (see README.md).

check AREA_FILE     report how the communities match the census, and which have to travel to school
rebuild AREA_FILE   build a new community list from the most reliable sources, with a report of the changes
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from area_data.audit import Audit, AuditParams, audit
from area_data.model import Address, Area, Circle, Community
from area_data.rebuild import ID_PREFIX, RebuildParams, rebuild
from area_data.report import communities_collection, rebuild_report, write_all, write_id_map
from area_data.schools import locate, school_points, schooling
from area_data.sources import Downloads, area_municipalities, cnefe_addresses, inep_schools, open_buildings

TOOL_DIR = Path(__file__).resolve().parents[2]


@dataclass
class AreaFile:
    path: Path
    area: Area
    communities: list[Community]
    # Each feature's properties plus its "lon" and "lat"
    features: list[dict]
    hub_access: dict | None

    @property
    def communities_path(self) -> Path:
        spec = json.loads(self.path.read_text(encoding="utf-8"))
        return self.path.parent / spec["communities"]


def read_area(area_file: Path) -> AreaFile:
    spec = json.loads(area_file.read_text(encoding="utf-8"))
    circle = spec["circle"]
    hub = spec["hub"]
    area = Area(
        id=spec["id"],
        circle=Circle(circle["lon"], circle["lat"], circle["radius_km"] * 1000),
        hub_name=hub["name"],
        hub_lon=hub["lon"],
        hub_lat=hub["lat"],
        hub_radius_m=hub["radius_m"],
    )
    communities, features, hub_access = read_places(area_file.parent / spec["communities"])
    return AreaFile(area_file, area, communities, features, hub_access)


def read_places(path: Path) -> tuple[list[Community], list[dict], dict | None]:
    """The communities of a communities GeoJSON, its features' properties with "lon" and "lat", and its hub access."""
    collection = json.loads(path.read_text(encoding="utf-8"))
    features = [
        {**f["properties"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
        for f in collection["features"]
    ]
    communities = [
        Community(
            id=f["id"],
            name=f["name"],
            place=f.get("place", ""),
            lon=f["lon"],
            lat=f["lat"],
            has_access=bool(f.get("access")),
        )
        for f in features
    ]
    return communities, features, collection.get("hub_access")


def census(downloads: Downloads, area: Area, margin_m: float) -> tuple[list[str], list[Address]]:
    municipalities = area_municipalities(downloads, area.circle)
    print(f"{area.id}: municipalities {', '.join(municipalities)}")
    # Settlements and schools just outside the circle still serve the communities near its edge
    addresses = [a for m in municipalities for a in cnefe_addresses(downloads, m, area.circle, margin_m)]
    print(f"CNEFE 2022: {len(addresses)} addresses")
    return municipalities, addresses


def check(args, area_file: AreaFile, downloads: Downloads, params: AuditParams) -> None:
    municipalities, addresses = census(downloads, area_file.area, params.search_m + args.local_m)
    result = audit(area_file.area, area_file.communities, addresses, params)
    schools = inep_schools(downloads, args.school_year, set(municipalities))
    points = school_points(addresses)
    located = [locate(s, points, result.settlements, result.checks) for s in schools]
    access = schooling(result.checks, located, args.local_m)
    for path in write_all(args.out, area_file.area, result, located, access):
        print(f"Wrote {path}")


def rebuild_list(args, area_file: AreaFile, downloads: Downloads, params: AuditParams) -> None:
    """Rebuilds from the OSM snapshot, never from the area file itself: a rebuilt list has lost the OSM points. The
    area file only lends its ids, so running it twice gives the same list."""
    area = area_file.area
    osm_path = args.osm or TOOL_DIR / "sources" / f"{area.id}_osm_places.geojson"
    osm, osm_features, osm_hub_access = read_places(osm_path)
    if any(c.id.startswith(ID_PREFIX) for c in osm):
        raise SystemExit(f"{osm_path} is a rebuilt list, not OpenStreetMap places: pass the OSM snapshot with --osm")
    rebuild_params = RebuildParams()
    _, addresses = census(downloads, area, params.search_m)
    result: Audit = audit(area, osm, addresses, params)
    buildings = open_buildings(downloads, area.circle, params.search_m, rebuild_params.min_confidence)
    print(f"Open Buildings: {len(buildings)} buildings")
    rebuilt = rebuild(
        area, result.checks, result.settlements, buildings, rebuild_params, osm_features, area_file.features
    )
    collection = communities_collection(rebuilt, area_file.hub_access or osm_hub_access)
    target = area_file.communities_path if args.write else args.out / area_file.communities_path.name
    args.out.mkdir(parents=True, exist_ok=True)
    # LF on every system, like the rest of the repository
    text = json.dumps(collection, ensure_ascii=False, indent=1) + "\n"
    target.write_text(text, encoding="utf-8", newline="\n")
    report = args.out / "rebuild.md"
    report.write_text(rebuild_report(area, rebuilt, len(osm)), encoding="utf-8", newline="\n")
    write_id_map(args.out / "id_map.csv", rebuilt)
    print(f"{len(osm)} OSM places -> {len(rebuilt.communities)} communities")
    for path in (target, report, args.out / "id_map.csv"):
        print(f"Wrote {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="area-data", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {
        "check": sub.add_parser("check", help="check the communities and their access to school"),
        "rebuild": sub.add_parser("rebuild", help="build a new community list from the most reliable sources"),
    }
    defaults = AuditParams()
    for command in commands.values():
        command.add_argument("area_file", type=Path, help="e.g. server/src/main/resources/areas/tefe.json")
        command.add_argument("--out", type=Path, help="output folder (default: tools/area-data/out/<area id>)")
        command.add_argument("--cache", type=Path, default=TOOL_DIR / ".cache", help="downloaded sources")
        for name in ("link_m", "near_m", "search_m"):
            command.add_argument(f"--{name.replace('_', '-')}", type=float, default=getattr(defaults, name))
    commands["check"].add_argument("--school-year", type=int, default=2024, help="year of the INEP school census")
    commands["check"].add_argument("--local-m", type=float, default=1000.0, help="a school this close is local")
    commands["rebuild"].add_argument(
        "--osm", type=Path, help="OSM places snapshot (default: tools/area-data/sources/<area id>_osm_places.geojson)"
    )
    commands["rebuild"].add_argument(
        "--write", action="store_true", help="replace the area's communities file (default: write it to --out)"
    )
    args = parser.parse_args(argv)
    params = AuditParams(link_m=args.link_m, near_m=args.near_m, search_m=args.search_m)
    area_file = read_area(args.area_file)
    args.out = args.out or TOOL_DIR / "out" / area_file.area.id
    downloads = Downloads(args.cache)
    if args.command == "check":
        check(args, area_file, downloads, params)
    else:
        rebuild_list(args, area_file, downloads, params)


if __name__ == "__main__":
    main()
