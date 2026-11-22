"""The files the checks write: CSV for spreadsheets, GeoJSON for a GIS, and a short Markdown summary."""

import csv
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from area_data.access import AccessParams
from area_data.audit import Audit, CommunityCheck
from area_data.geo import in_circle, metres
from area_data.model import Area, LocatedSchool, Settlement
from area_data.rebuild import Rebuild, RebuiltCommunity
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
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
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


# --- The rebuilt community list ---

REBUILD_ATTRIBUTION = "IBGE CNEFE 2022; Google Open Buildings v3 (CC BY 4.0, ODbL); © OpenStreetMap contributors (ODbL)"


def community_feature(c: RebuiltCommunity) -> dict:
    properties = {"id": c.id, "name": c.name, "place": c.place}
    if c.population is not None:
        properties["population"] = c.population
    if c.access is not None:
        properties["access"] = c.access
        properties["access_source"] = c.access_source
    properties.update(
        {
            "confidence": c.confidence,
            "evidence": c.evidence,
            "location_source": c.location_source,
            "dwellings": c.dwellings,
            "census_locality": c.census_locality or None,
            "other_names": c.other_names,
            "osm_ids": c.osm_ids,
            "satellite_buildings": c.satellite_buildings,
        }
    )
    if c.decisions:
        properties["decisions"] = c.decisions
    if c.moved_from is not None:
        properties["moved_from"] = c.moved_from
    if c.renamed_from is not None:
        properties["renamed_from"] = c.renamed_from
    return {
        "type": "Feature",
        "properties": properties,
        "geometry": {"type": "Point", "coordinates": [round(c.lon, 6), round(c.lat, 6)]},
    }


def communities_collection(result: Rebuild, hub_access: dict | None, generator: dict | None = None) -> dict:
    collection: dict = {"type": "FeatureCollection", "attribution": REBUILD_ATTRIBUTION}
    if generator:
        collection["generator"] = generator
    collection["features"] = [community_feature(c) for c in result.communities]
    if hub_access:
        collection["hub_access"] = hub_access
    return collection


def _km(m: float | None) -> str:
    return "" if m is None else f"{m / 1000:.2f}"


@dataclass(frozen=True)
class AccessSummary:
    """What the paths and waterways of the maps say about the communities of a built list (access.py)."""

    access_radius_m: float
    params: AccessParams
    # (name, id, metres) of the communities with a waterway mapped within the area's access radius
    near_water: list[tuple[str, str, int]]
    # (name, id, km) of the communities a mapped path links to the hub
    to_hub: list[tuple[str, str, float]]
    # (name, id, names of the communities it reaches) of those linked only to other communities
    to_communities: list[tuple[str, str, list[str]]]

    @classmethod
    def of(cls, features: list[dict], access_radius_m: float, params: AccessParams) -> "AccessSummary":
        names = {f["properties"]["id"]: f["properties"]["name"] for f in features}
        near_water, to_hub, to_communities = [], [], []
        for f in features:
            p = f["properties"]
            if p.get("mapped_water_m") is not None and p["mapped_water_m"] <= access_radius_m:
                near_water.append((p["name"], p["id"], p["mapped_water_m"]))
            links = p.get("land_links", [])
            hub = next((link["km"] for link in links if link["to"] == "hub"), None)
            if hub is not None:
                to_hub.append((p["name"], p["id"], hub))
            elif links:
                to_communities.append((p["name"], p["id"], [names.get(link["to"], link["to"]) for link in links]))
        return cls(
            access_radius_m,
            params,
            sorted(near_water, key=lambda t: (t[2], t[1])),
            sorted(to_hub, key=lambda t: (t[2], t[1])),
            sorted(to_communities, key=lambda t: (t[0], t[1])),
        )

    def lines(self) -> list[str]:
        def names(items: list[str]) -> str:
            shown = ", ".join(items[:5])
            return shown + (f" and {len(items) - 5} more" if len(items) > 5 else "")

        return [
            "## Access from the maps",
            "",
            "From the OpenStreetMap paths and waterways of the area (`access_snapshot`), set on each community as "
            "`mapped_water_m` and `land_links`. The worker reads them only for communities the radar never saw near "
            "water (docs/community-classes.md): a waterway within the access radius makes them `unresolved` "
            "(unseen channel), a path to the hub `road`, a path to monitored communities `dependent`.",
            "",
            f"Rules: a community joins the paths within {self.params.snap_m:g} m, links run up to "
            f"{self.params.max_path_km:g} km along them, waterways are searched within "
            f"{self.params.water_search_m:g} m.",
            "",
            "| What the maps show | Communities |",
            "|---|---|",
            f"| A waterway within the access radius ({self.access_radius_m:g} m) | {len(self.near_water)} |",
            f"| A path to the hub | {len(self.to_hub)} |",
            f"| Paths only to other communities | {len(self.to_communities)} |",
            "",
            "### Linked to the hub by a mapped path",
            "",
            "| Name | Id | Km |",
            "|---|---|---|",
            *(f"| {name} | {cid} | {km:.1f} |" for name, cid, km in self.to_hub),
            "",
            "### Linked by mapped paths only to other communities",
            "",
            "| Name | Id | Reaches (nearest first) |",
            "|---|---|---|",
            *(f"| {name} | {cid} | {names(reached)} |" for name, cid, reached in self.to_communities),
            "",
        ]


def rebuild_report(
    area: Area,
    result: Rebuild,
    before: int,
    applied: Sequence[str] = (),
    generator: dict | None = None,
    access: AccessSummary | None = None,
) -> str:
    kept = result.communities
    by_confidence = Counter(c.confidence for c in kept)
    from_osm = [c for c in kept if c.osm_ids and c.confidence != "manual"]
    new = [c for c in kept if not c.osm_ids and c.confidence != "manual"]
    by_decision = [d for d in result.dropped if d.reason == "decision"]
    suspicious = [d for d in result.dropped if d.reason == "no_evidence"]
    merged = [d for d in result.dropped if d.reason == "merged"]
    moved = sorted((c for c in from_osm if (c.moved_m or 0) > 500), key=lambda c: -(c.moved_m or 0))
    renamed = [c for c in from_osm if c.name != c.osm_name]
    other_name = [c for c in from_osm if c.confidence == "medium" and c.name == c.osm_name]
    lines = [
        f"# Community list of `{area.id}`: rebuild",
        "",
        f"Sources: {REBUILD_ATTRIBUTION}. Generated by `tools/area-data` (`area-data build {area.id}`) from "
        f"`{(generator or {}).get('config', 'its config')}`: do not edit by hand, change the config and build again.",
        "",
        f"Before: {before} communities (OpenStreetMap). After: {len(kept)} communities "
        f"(high confidence {by_confidence['high']}, medium {by_confidence['medium']}, low {by_confidence['low']}, "
        f"set by a person's decision {by_confidence['manual']}).",
        "",
        "| What happened | Communities |",
        "|---|---|",
        f"| Kept, placed at the census dwellings of the same name | "
        f"{sum(1 for c in from_osm if c.confidence == 'high')} |",
        f"| Kept, renamed after the census locality they stand on | {len(renamed)} |",
        "| Kept with their OSM name: few census houses of another name, or too few of their own to place them | "
        f"{len(other_name)} |",
        f"| Kept on satellite evidence only, the census shows no house | {by_confidence['low']} |",
        f"| Merged into another community (same place) | {len(merged)} |",
        f"| Dropped: suspicious, no house in the census nor the satellite | {len(suspicious)} |",
        f"| Added from the census | {len(new)} |",
        f"| Restored or added by a decision | {by_confidence['manual']} |",
        f"| Dropped by a decision | {len(by_decision)} |",
        "",
        "Confidence: **high** the census has houses with the community's name; **medium** census houses under another",
        "name, or a census locality OpenStreetMap lacks; **low** only OpenStreetMap and buildings seen by satellite.",
        "",
        "## Suspicious points (dropped)",
        "",
        "OpenStreetMap points with no census dwelling within 500 m, no census locality of that name within 3 km and",
        "fewer than the minimum satellite buildings within 300 m. They may be abandoned, seasonal, not settlements, or",
        "far off. To restore one, add a `keep` decision with its OSM id to `tools/area-data/areas/<area>.json`.",
        "",
        "| Name | OSM id | Lon | Lat | Buildings ≤300 m | Buildings ≤1 km | Pier/port |",
        "|---|---|---|---|---|---|---|",
    ]
    for d in sorted(suspicious, key=lambda d: d.community.name):
        c = d.community
        lines.append(
            f"| {c.name} | {c.id} | {c.lon:.5f} | {c.lat:.5f} | {d.buildings_near} | {d.buildings_1km} | "
            f"{'yes' if c.has_access else ''} |"
        )
    lines += [
        "",
        "## Kept on satellite evidence only (low confidence)",
        "",
        "| Name | New id | Buildings ≤300 m | Moved km |",
        "|---|---|---|---|",
        *(f"| {c.name} | {c.id} | {c.satellite_buildings} | {_km(c.moved_m)} |" for c in kept if c.confidence == "low"),
        "",
        "## Merged (two points for one place)",
        "",
        "| Name | OSM id | Merged into | Why |",
        "|---|---|---|---|",
        *(f"| {d.community.name} | {d.community.id} | {d.merged_into} | {d.detail} |" for d in merged),
        "",
        "## Renamed after the census",
        "",
        "| New name | Was (OSM) | New id | Dwellings |",
        "|---|---|---|---|",
        *(f"| {c.name} | {c.osm_name} | {c.id} | {c.dwellings} |" for c in renamed),
        "",
        "## Moved more than 500 m",
        "",
        "| Name | New id | Moved km | Placed by |",
        "|---|---|---|---|",
        *(f"| {c.name} | {c.id} | {_km(c.moved_m)} | {c.location_source} |" for c in moved),
        "",
        "## Added from the census",
        "",
        "| Name | New id | Dwellings | Lon | Lat |",
        "|---|---|---|---|---|",
        *(
            f"| {c.name} | {c.id} | {c.dwellings} | {c.lon:.5f} | {c.lat:.5f} |"
            for c in sorted(new, key=lambda c: -(c.dwellings or 0))
        ),
        "",
        "## Census groups named only after a river or a street (not added)",
        "",
        "| Census locality | Dwellings | Lon | Lat |",
        "|---|---|---|---|",
        *(f"| {p.locality} | {p.dwellings} | {p.lon:.5f} | {p.lat:.5f} |" for p in result.unnamed),
        "",
        "## Decisions",
        "",
        "Taken by people, with their reason, in the area's config; applied after the rules above.",
        "",
        *([f"- {line}" for line in applied] or ["None."]),
    ]
    if access is not None:
        lines += ["", *access.lines()[:-1]]
    if generator:
        lines += [
            "",
            "## Inputs",
            "",
            f"Config `{generator['config']}` (sha256 `{generator['config_sha256'][:16]}`).",
            "",
            "| Input | sha256 | Note |",
            "|---|---|---|",
            *(f"| {i['file']} | `{i['sha256'][:16]}` | {i.get('note', '')} |" for i in generator["inputs"]),
        ]
    return "\n".join(lines) + "\n"
