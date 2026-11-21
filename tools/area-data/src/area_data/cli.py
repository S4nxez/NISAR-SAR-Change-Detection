"""area-data check AREA_FILE: checks an area's communities against the 2022 census and finds which have to travel
to school. Writes its files to --out (see README.md)."""

import argparse
import json
from pathlib import Path

from area_data.audit import AuditParams, audit
from area_data.model import Area, Circle, Community
from area_data.report import write_all
from area_data.schools import locate, school_points, schooling
from area_data.sources import Downloads, area_municipalities, cnefe_addresses, inep_schools

TOOL_DIR = Path(__file__).resolve().parents[2]


def read_area(area_file: Path) -> tuple[Area, list[Community]]:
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
    collection = json.loads((area_file.parent / spec["communities"]).read_text(encoding="utf-8"))
    communities = [
        Community(
            id=f["properties"]["id"],
            name=f["properties"]["name"],
            place=f["properties"].get("place", ""),
            lon=f["geometry"]["coordinates"][0],
            lat=f["geometry"]["coordinates"][1],
        )
        for f in collection["features"]
    ]
    return area, communities


def run(area_file: Path, out_dir: Path, cache_dir: Path, school_year: int, params: AuditParams, local_m: float):
    area, communities = read_area(area_file)
    downloads = Downloads(cache_dir)
    municipalities = area_municipalities(downloads, area.circle)
    print(f"{area.id}: {len(communities)} communities; municipalities {', '.join(municipalities)}")
    # Settlements and schools just outside the circle still serve the communities near its edge
    margin_m = params.search_m + local_m
    addresses = [a for m in municipalities for a in cnefe_addresses(downloads, m, area.circle, margin_m)]
    print(f"CNEFE 2022: {len(addresses)} addresses")
    result = audit(area, communities, addresses, params)
    schools = inep_schools(downloads, school_year, set(municipalities))
    points = school_points(addresses)
    located = [locate(s, points, result.settlements, result.checks) for s in schools]
    access = schooling(result.checks, located, local_m)
    for path in write_all(out_dir, area, result, located, access):
        print(f"Wrote {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="area-data", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check the communities of an area file and their access to school")
    check.add_argument("area_file", type=Path, help="e.g. server/src/main/resources/areas/tefe.json")
    check.add_argument("--out", type=Path, help="output folder (default: tools/area-data/out/<area id>)")
    check.add_argument("--cache", type=Path, default=TOOL_DIR / ".cache", help="downloaded sources")
    check.add_argument("--school-year", type=int, default=2024, help="year of the INEP school census")
    check.add_argument("--local-m", type=float, default=1000.0, help="a school this close is in the community")
    defaults = AuditParams()
    for name in ("link_m", "near_m", "search_m"):
        check.add_argument(f"--{name.replace('_', '-')}", type=float, default=getattr(defaults, name))
    args = parser.parse_args(argv)
    params = AuditParams(link_m=args.link_m, near_m=args.near_m, search_m=args.search_m)
    area_id = json.loads(args.area_file.read_text(encoding="utf-8"))["id"]
    out_dir = args.out or TOOL_DIR / "out" / area_id
    run(args.area_file, out_dir, args.cache, args.school_year, params, args.local_m)


if __name__ == "__main__":
    main()
