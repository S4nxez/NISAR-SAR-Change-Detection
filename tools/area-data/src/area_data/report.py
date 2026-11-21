"""The files the checks write: CSV for spreadsheets, GeoJSON for a GIS, and a short Markdown summary."""

import csv
import json
from collections import Counter
from pathlib import Path

from area_data.audit import Audit, CommunityCheck
from area_data.geo import in_circle, metres
from area_data.model import Area, LocatedSchool, Settlement
from area_data.schools import STAGES, CommunitySchooling, is_mediated_aggregate

ATTRIBUTION = "IBGE CNEFE 2022; INEP Censo Escolar; © OpenStreetMap contributors (ODbL)"


def check_row(check: CommunityCheck) -> dict:
    c, s = check.community, check.settlement
    lon, lat = check.location
    return {
        "id": c.id,
        "name": c.name,
        "place": c.place,
        "verdict": check.verdict,
        "osm_lon": c.lon,
        "osm_lat": c.lat,
        "census_locality": s.name if s else "",
        "census_dwellings": s.dwellings if s else "",
        "offset_m": "" if check.offset_m is None else check.offset_m,
        "name_score": check.name_score if s else "",
        "suggested_lon": round(lon, 6),
        "suggested_lat": round(lat, 6),
        "duplicate_of": " ".join(check.duplicate_of),
    }


def settlement_row(s: Settlement, area: Area) -> dict:
    return {
        "census_locality": s.name,
        "other_localities": " | ".join(s.localities[1:3]),
        "dwellings": s.dwellings,
        "municipality": s.municipality,
        # Settlements a few km from the hub are its outskirts along roads, not riverside communities
        "km_from_hub": round(metres(area.hub_lon, area.hub_lat, s.lon, s.lat) / 1000, 1),
        "lon": round(s.lon, 6),
        "lat": round(s.lat, 6),
    }


def school_row(located: LocatedSchool) -> dict:
    s = located.school
    return {
        "inep_code": s.code,
        "name": s.name,
        "municipality": s.municipality,
        "rural": s.rural,
        "active": s.active,
        "indigenous": s.indigenous,
        "state_run": s.state_run,
        "address": s.address,
        **{stage: getattr(s, stage) for stage in STAGES},
        "public_transport": s.public_transport,
        "method": located.method,
        "note": located.note,
        "lon": "" if located.lon is None else round(located.lon, 6),
        "lat": "" if located.lat is None else round(located.lat, 6),
    }


def schooling_row(item: CommunitySchooling) -> dict:
    row = {
        "id": item.check.community.id,
        "name": item.check.community.name,
        "verdict": item.check.verdict,
        "dwellings": item.check.dwellings or "",
    }
    for access in item.stages:
        row[f"{access.stage}_local"] = access.local
        row[f"{access.stage}_school"] = access.school.school.name if access.school else ""
        row[f"{access.stage}_distance_m"] = "" if access.distance_m is None else access.distance_m
    return row


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with open(path, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_geojson(path: Path, rows: list[dict], lon_key: str, lat_key: str) -> None:
    features = [
        {
            "type": "Feature",
            "properties": {k: v for k, v in row.items() if k not in (lon_key, lat_key)},
            "geometry": {"type": "Point", "coordinates": [row[lon_key], row[lat_key]]},
        }
        for row in rows
        if row[lon_key] != ""
    ]
    collection = {"type": "FeatureCollection", "attribution": ATTRIBUTION, "features": features}
    path.write_text(json.dumps(collection, ensure_ascii=False, indent=1), encoding="utf-8")


def summary(area: Area, audit: Audit, schools: list[LocatedSchool], access: list[CommunitySchooling]) -> str:
    counts = audit.counts()
    total = len(audit.checks)
    lines = [
        f"# Communities and schools of `{area.id}`",
        "",
        f"Sources: {ATTRIBUTION}.",
        "",
        "## Communities of the area file against the 2022 census",
        "",
        "| Verdict | Communities |",
        "|---|---|",
        *(f"| {verdict} | {counts.get(verdict, 0)} |" for verdict in _VERDICTS),
        f"| **total** | **{total}** |",
        "",
        f"Possible duplicates: {sum(1 for c in audit.checks if c.duplicate_of)} communities.",
        f"Census settlements no community stands for: {len(audit.unlisted)} "
        f"({sum(s.dwellings for s in audit.unlisted)} dwellings).",
        "",
        "Largest missing settlements:",
        "",
        "| Census locality | Dwellings | km from hub | Lon | Lat |",
        "|---|---|---|---|---|",
        *(
            f"| {s.name} | {s.dwellings} | {settlement_row(s, area)['km_from_hub']} | {s.lon:.5f} | {s.lat:.5f} |"
            for s in audit.unlisted[:20]
        ),
        "",
        "## Schools",
        "",
    ]
    active = [s for s in schools if s.school.active]
    inside = [s for s in active if s.located and in_circle(area.circle, s.lon, s.lat)]
    methods = Counter(s.method for s in inside)
    lines += [
        f"Active schools in the area's municipalities: {len(active)}; placed inside the area: {len(inside)} ("
        + ", ".join(f"{k} {v}" for k, v in sorted(methods.items()))
        + f"); unlocated: {sum(1 for s in active if not s.located)} (mostly outside the area).",
        "Upper secondary pupils of the state's municipality-wide schools (mediated technology, indigenous education; "
        "taught in the communities, not placeable): "
        f"{sum(s.school.upper_secondary for s in active if is_mediated_aggregate(s.school))}.",
        "",
        "## Communities that have to travel to school",
        "",
        "| Stage | With a school nearby | Have to travel | No school found |",
        "|---|---|---|---|",
    ]
    for stage in STAGES:
        local = sum(1 for a in access if a.stage(stage).local)
        none = sum(1 for a in access if a.stage(stage).school is None)
        lines.append(f"| {stage} | {local} | {len(access) - local - none} | {none} |")
    travelling = sorted(
        (a for a in access if not a.stage("primary").local and a.check.dwellings),
        key=lambda a: -(a.check.dwellings or 0),
    )
    lines += [
        "",
        "Largest communities (census dwellings) with no primary school nearby:",
        "",
        "| Community | Dwellings | Nearest primary school | km (straight line) | Its pupils on public transport |",
        "|---|---|---|---|---|",
    ]
    for a in travelling[:20]:
        school = a.stage("primary").school
        lines.append(
            f"| {a.check.community.name} | {a.check.dwellings} | {school.school.name} | "
            f"{a.stage('primary').distance_m / 1000:.1f} | {school.school.public_transport} |"
        )
    return "\n".join(lines) + "\n"


_VERDICTS = ("confirmed", "misplaced", "ambiguous", "other_name", "not_found")


def write_all(
    out_dir: Path, area: Area, audit: Audit, schools: list[LocatedSchool], access: list[CommunitySchooling]
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    checks = [check_row(c) for c in audit.checks]
    unlisted = [settlement_row(s, area) for s in audit.unlisted]
    school_rows = [school_row(s) for s in schools]
    access_rows = [schooling_row(a) for a in access]
    files = {
        "communities_check.csv": lambda p: write_csv(p, checks),
        "communities_check.geojson": lambda p: write_geojson(p, checks, "suggested_lon", "suggested_lat"),
        "unlisted_settlements.csv": lambda p: write_csv(p, unlisted),
        "unlisted_settlements.geojson": lambda p: write_geojson(p, unlisted, "lon", "lat"),
        "schools.csv": lambda p: write_csv(p, school_rows),
        "schools.geojson": lambda p: write_geojson(p, school_rows, "lon", "lat"),
        "school_access.csv": lambda p: write_csv(p, access_rows),
        "summary.md": lambda p: p.write_text(summary(area, audit, schools, access), encoding="utf-8"),
    }
    for name, write in files.items():
        write(out_dir / name)
    return [out_dir / name for name in files]
