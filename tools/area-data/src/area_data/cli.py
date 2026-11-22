"""area-data: builds and checks an area's community list from the census, satellite imagery and OpenStreetMap.

  osm AREA            refresh the OpenStreetMap snapshots of the area (sources/<id>_osm_places.geojson, and
                      sources/<id>_osm_access.geojson with its paths and waterways when the config names one)
  build AREA          build the area's community list, its report and its id map from the config areas/<id>.json
  build AREA --check  build in memory and fail if the committed files differ: the list is what its config gives
  check AREA          report how the list matches the census, and which communities have to travel to school

AREA is an area id (its config is areas/<id>.json) or the path of a config. See README.md.
"""

import argparse
import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path

from area_data import access, decisions, osm
from area_data.audit import AuditParams, audit
from area_data.config import TOOL_DIR, Config, canonical_sha256, file_sha256, load, repo_path, resolve
from area_data.model import Address, Area, Circle, Community
from area_data.rebuild import ID_PREFIX, Rebuild, rebuild
from area_data.report import AccessSummary, communities_collection, rebuild_report, write_all
from area_data.schools import locate, school_points, schooling
from area_data.sources import Downloads, area_municipalities, cnefe_addresses, inep_schools, open_buildings

# What each downloaded file is, for the provenance of a build
_INPUT_NOTES = {
    "cnefe_": "IBGE CNEFE 2022",
    "open_buildings_tiles": "Google Open Buildings v3, tile index",
    "open_buildings_": "Google Open Buildings v3",
    "ibge_municipalities": "IBGE municipal mesh",
}


@dataclass
class AreaFile:
    path: Path
    spec: dict
    area: Area
    communities: list[Community]
    # Each feature's properties plus its "lon" and "lat"
    features: list[dict]
    hub_access: dict | None

    @property
    def communities_path(self) -> Path:
        return self.path.parent / self.spec["communities"]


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
    return AreaFile(area_file, spec, area, communities, features, hub_access)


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


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=1) + "\n"


def write_text(path: Path, text: str) -> None:
    """LF on every system, like the rest of the repository."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


# --- osm ---


def refresh_osm(cfg: Config, only: str | None = None, query: osm.Query = osm.overpass) -> None:
    """Refreshes the places snapshot and, when the config names one, the paths and waterways snapshot (`only` one of
    them: "places" or "access")."""
    area_file = read_area(cfg.area_file)
    if only in (None, "places"):
        places, landings, osm_base = osm.fetch(area_file.area.circle, query)
        print(f"OpenStreetMap as of {osm_base}: {len(places)} named places, {len(landings)} landings")
        kept = osm.assign_access(places, landings, area_file.spec["access_snap_m"])
        collection = osm.places_collection(area_file.area.circle, area_file.area.hub_name, kept, osm_base)
        write_text(cfg.osm_snapshot, json_text(collection))
        print(f"Wrote {cfg.osm_snapshot}: {len(collection['features'])} places. Run `area-data build` to use it.")
    if only == "access" and cfg.access_snapshot is None:
        raise SystemExit(f"{cfg.path} names no access_snapshot")
    if only in (None, "access") and cfg.access_snapshot is not None:
        lines, access_base = osm.fetch_access(area_file.area.circle, query)
        paths = osm.access_collection(area_file.area.circle, lines, access_base)
        write_text(cfg.access_snapshot, json_text(paths))
        print(f"Wrote {cfg.access_snapshot}: {len(paths['features'])} paths and waterways.")


# --- build ---


@dataclass
class Built:
    files: dict[Path, str]
    result: Rebuild
    before: int


def build(cfg: Config, downloads: Downloads) -> Built:
    """The area's community list, report and id map, from the config, the OSM snapshot and the downloaded sources.
    Rebuilds from the OSM snapshot, never from the area file itself (a built list has lost the OSM points): the area
    file only lends its ids, so the same inputs always give the same files."""
    area_file = read_area(cfg.area_file)
    area = area_file.area
    places, osm_features, osm_hub_access = read_places(cfg.osm_snapshot)
    if any(c.id.startswith(ID_PREFIX) for c in places):
        raise SystemExit(f"{cfg.osm_snapshot} is a built list, not OpenStreetMap places")
    _, addresses = census(downloads, area, cfg.audit.search_m)
    checked = audit(area, places, addresses, cfg.audit)
    buildings = open_buildings(downloads, area.circle, cfg.audit.search_m, cfg.rebuild.min_confidence)
    print(f"Open Buildings: {len(buildings)} buildings")
    result = rebuild(
        area, checked.checks, checked.settlements, buildings, cfg.rebuild, osm_features, area_file.features
    )
    applied = decisions.apply(result, cfg.decisions, osm_features, area_file.features, cfg.rebuild)
    generator = provenance(cfg, area, downloads)
    collection = communities_collection(result, area_file.hub_access or osm_hub_access, generator)
    summary = annotate_access(cfg, area_file, collection["features"])
    files = {
        area_file.communities_path: json_text(collection),
        cfg.report: rebuild_report(area, result, len(places), applied, generator, summary),
        cfg.id_map: id_map_text(result),
    }
    return Built(files, result, len(places))


def annotate_access(cfg: Config, area_file: AreaFile, features: list[dict]) -> AccessSummary | None:
    """What the paths and waterways of the access snapshot say about each community (access.py), set on its
    feature; None when the config names no access snapshot."""
    if cfg.access_snapshot is None:
        return None
    snapshot = json.loads(cfg.access_snapshot.read_text(encoding="utf-8"))
    hub = access.Hub(area_file.area.hub_lon, area_file.area.hub_lat, area_file.area.hub_radius_m)
    access.annotate(features, hub, access.lines_of(snapshot), cfg.access)
    return AccessSummary.of(features, float(area_file.spec["access_radius_m"]), cfg.access)


def provenance(cfg: Config, area: Area, downloads: Downloads) -> dict:
    """What a build read, with hashes: anyone can tell whether the list still is what its inputs give."""
    snapshot = json.loads(cfg.osm_snapshot.read_text(encoding="utf-8"))
    inputs = [
        {
            "file": repo_path(cfg.osm_snapshot),
            "sha256": canonical_sha256(snapshot),
            "note": f"OpenStreetMap as of {snapshot.get('osm_base') or 'an unrecorded date'}",
        }
    ]
    if cfg.access_snapshot is not None:
        paths = json.loads(cfg.access_snapshot.read_text(encoding="utf-8"))
        inputs.append(
            {
                "file": repo_path(cfg.access_snapshot),
                "sha256": canonical_sha256(paths),
                "note": f"OpenStreetMap paths and waterways as of {paths.get('osm_base') or 'an unrecorded date'}",
            }
        )
    for path in sorted(downloads.used, key=lambda p: p.name):
        note = next((text for prefix, text in _INPUT_NOTES.items() if path.name.startswith(prefix)), "")
        inputs.append({"file": path.name, "sha256": file_sha256(path), "note": note})
    return {
        "tool": "tools/area-data",
        "command": f"area-data build {area.id}",
        "config": repo_path(cfg.path),
        "config_sha256": cfg.sha256,
        "inputs": inputs,
    }


def id_map_text(result: Rebuild) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["old_id", "new_id", "change"])
    writer.writerows(result.id_map())
    return out.getvalue()


def same(path: Path, text: str) -> bool:
    if not path.exists():
        return False
    committed = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if path.suffix in (".geojson", ".json"):
        return json.loads(committed) == json.loads(text)
    return committed == text


def build_command(cfg: Config, downloads: Downloads, check_only: bool) -> None:
    built = build(cfg, downloads)
    if check_only:
        stale = [path for path, text in built.files.items() if not same(path, text)]
        for path in built.files:
            print(f"{'DIFFERS' if path in stale else 'ok':8} {repo_path(path)}")
        if stale:
            raise SystemExit("The committed list is not what its config and sources give: run `area-data build`.")
        return
    for path, text in built.files.items():
        write_text(path, text)
        print(f"Wrote {repo_path(path)}")
    print(f"{built.before} OSM places -> {len(built.result.communities)} communities")


# --- check ---


def check_command(cfg: Config, downloads: Downloads, out: Path, school_year: int, local_m: float) -> None:
    area_file = read_area(cfg.area_file)
    params: AuditParams = cfg.audit
    municipalities, addresses = census(downloads, area_file.area, params.search_m + local_m)
    result = audit(area_file.area, area_file.communities, addresses, params)
    schools = inep_schools(downloads, school_year, set(municipalities))
    points = school_points(addresses)
    located = [locate(s, points, result.settlements, result.checks) for s in schools]
    access = schooling(result.checks, located, local_m)
    for path in write_all(out, area_file.area, result, located, access):
        print(f"Wrote {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="area-data", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {
        "osm": sub.add_parser("osm", help="refresh the OpenStreetMap snapshots of the area"),
        "build": sub.add_parser("build", help="build the area's community list from its config"),
        "check": sub.add_parser("check", help="check the list against the census, and access to school"),
    }
    for command in commands.values():
        command.add_argument("area", help="area id (config in tools/area-data/areas/) or path of a config")
        command.add_argument("--cache", type=Path, default=TOOL_DIR / ".cache", help="downloaded sources")
    commands["build"].add_argument("--check", action="store_true", help="fail if the committed files differ")
    commands["osm"].add_argument("--only", choices=["places", "access"], help="refresh only one of the snapshots")
    commands["check"].add_argument("--out", type=Path, help="output folder (default: tools/area-data/out/<area id>)")
    commands["check"].add_argument("--school-year", type=int, default=2024, help="year of the INEP school census")
    commands["check"].add_argument("--local-m", type=float, default=1000.0, help="a school this close is local")
    args = parser.parse_args(argv)
    cfg = load(resolve(args.area))
    downloads = Downloads(args.cache)
    if args.command == "osm":
        refresh_osm(cfg, args.only)
    elif args.command == "build":
        build_command(cfg, downloads, args.check)
    else:
        area_id = json.loads(cfg.area_file.read_text(encoding="utf-8"))["id"]
        check_command(cfg, downloads, args.out or TOOL_DIR / "out" / area_id, args.school_year, args.local_m)


if __name__ == "__main__":
    main()
