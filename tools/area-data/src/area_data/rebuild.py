"""A new community list for an area, built from the most reliable source that knows each place.

Sources, most reliable first:
  1. IBGE CNEFE 2022: the census enumerator's GPS point at every dwelling, and the locality name the residents gave.
     It decides where a community is and whether it exists.
  2. Google Open Buildings v3: buildings detected in satellite imagery. Physical evidence of houses, without names; it
     misses many small houses under the canopy, so it only rescues places the census does not show.
  3. OpenStreetMap (the current area file): names with their accents, piers and ports, the town kind.

How each place ends up:
  - An OSM community whose name the census has (confirmed, misplaced, ambiguous in audit.py) moves to the dwellings of
    that census locality. Confidence high.
  - One standing on census houses of another name (other_name) moves there and takes the census name, keeping the OSM
    name as another name, unless the census only names a river, a street or a farm. Confidence medium.
  - Several OSM communities on the same census locality are one place: the best match stays, the others are merged
    into it and reported.
  - An OSM community the census does not show stays only if the satellite sees at least `min_buildings` buildings
    around it; it moves to their middle. Confidence low. Otherwise it is dropped and reported as suspicious.
  - A census locality of at least `min_new` dwellings that no community stands for is added. Confidence medium.

Each community gets an id derived from where it was first placed: "geo-" and the 8-character geohash of that point
(a cell of about 38 m x 19 m). Once given, an id never changes, even when a later rebuild moves the community: a
rebuild reuses the id of the community it finds in the current file (same OSM id, or same name within `reuse_m`).
"""

from collections import defaultdict
from dataclasses import dataclass, field

from area_data.audit import CommunityCheck
from area_data.geo import geohash, in_circle, median_point, metres
from area_data.model import Area, Building, Community, Settlement, SettlementPart
from area_data.text import display_name, is_proper_name, place_core, similarity

TOWN_PLACES = ("city", "town")
ID_PREFIX = "geo-"
# A census locality with fewer dwellings is a house or two, too few to stand for a community under another name
MIN_PART_DWELLINGS = 3
_RANK = {"confirmed": 0, "misplaced": 1, "ambiguous": 2, "other_name": 3}


@dataclass(frozen=True)
class RebuildParams:
    name_match: float = 0.85
    near_m: float = 500.0  # as in the audit: census houses this close stand at the community's point
    min_new: int = 10  # census localities from this many dwellings up become communities
    min_buildings: int = 5  # satellite buildings around an OSM point the census does not show, to keep it
    building_radius_m: float = 300.0
    min_confidence: float = 0.7  # of an Open Buildings footprint
    village_dwellings: int = 50  # a new community this large is a village, smaller ones hamlets
    duplicate_m: float = 1000.0  # a new census locality this close to a kept community of the same name is that one
    reuse_m: float = 300.0  # a community of the current file this close, with the same name, gives its id


@dataclass
class RebuiltCommunity:
    name: str
    place: str
    lon: float
    lat: float
    confidence: str  # high, medium, low
    evidence: list[str]
    location_source: str  # census, satellite, or osm (the census names it but has too few houses to place it)
    dwellings: int | None = None
    census_locality: str = ""
    other_names: list[str] = field(default_factory=list)
    osm_ids: list[str] = field(default_factory=list)
    osm_point: tuple[float, float] | None = None
    osm_name: str = ""
    access: list[float] | None = None
    access_source: str | None = None
    population: int | None = None
    satellite_buildings: int = 0
    id: str = ""
    # Set by decisions (decisions.py): why, and where and how it was before
    decisions: list[str] = field(default_factory=list)
    moved_from: list[float] | None = None
    renamed_from: str | None = None

    @property
    def moved_m(self) -> float | None:
        return None if self.osm_point is None else metres(*self.osm_point, self.lon, self.lat)


@dataclass(frozen=True)
class Dropped:
    """An OSM community left out of the new list, and why."""

    community: Community
    reason: str  # no_evidence, merged, or decision
    detail: str
    merged_into: str = ""
    buildings_near: int = 0
    buildings_1km: int = 0
    # The OSM points of a community dropped by a decision
    osm_ids: tuple[str, ...] = ()


@dataclass
class Rebuild:
    communities: list[RebuiltCommunity]
    dropped: list[Dropped]
    # Census groups large enough to be communities but named only after a river or a street
    unnamed: list[SettlementPart]

    def id_map(self) -> list[tuple[str, str, str]]:
        """(old id, new id, what happened) for every community of the old file."""
        rows = [(osm_id, c.id, "kept") for c in self.communities for osm_id in c.osm_ids[:1]]
        rows += [(osm_id, c.id, "merged") for c in self.communities for osm_id in c.osm_ids[1:]]
        rows += [(d.community.id, "", d.reason) for d in self.dropped if d.reason == "no_evidence"]
        rows += [(osm_id, "", d.reason) for d in self.dropped if d.reason == "decision" for osm_id in d.osm_ids]
        return sorted(rows)


class BuildingIndex:
    """Buildings on a grid of cells, to count those around a point quickly."""

    CELL_DEG = 0.01

    def __init__(self, buildings: list[Building]):
        self.cells: dict[tuple[int, int], list[Building]] = defaultdict(list)
        for b in buildings:
            self.cells[self._cell(b.lon, b.lat)].append(b)

    def _cell(self, lon: float, lat: float) -> tuple[int, int]:
        return int(lon // self.CELL_DEG), int(lat // self.CELL_DEG)

    def around(self, lon: float, lat: float, radius_m: float) -> list[Building]:
        reach = int(radius_m / (self.CELL_DEG * 110_000)) + 1
        cx, cy = self._cell(lon, lat)
        return [
            b
            for dx in range(-reach, reach + 1)
            for dy in range(-reach, reach + 1)
            for b in self.cells.get((cx + dx, cy + dy), ())
            if metres(lon, lat, b.lon, b.lat) <= radius_m
        ]


def _target_part(check: CommunityCheck, params: RebuildParams) -> SettlementPart:
    """The census locality an OSM community stands for: the closest one with its name, or else the closest one."""
    c, s = check.community, check.settlement
    core = place_core(c.name)
    parts = list(s.parts)
    named = [p for p in parts if similarity(core, place_core(p.locality)) >= params.name_match]
    if check.verdict != "other_name" and named:
        pool = named
    else:
        # Under another name: the closest locality with a few houses, not a lone house that happens to be closer
        pool = [p for p in parts if p.dwellings >= MIN_PART_DWELLINGS] or [max(parts, key=lambda p: p.dwellings)]
    return min(pool, key=lambda p: metres(c.lon, c.lat, p.lon, p.lat))


def _lone_namesake_away(check: CommunityCheck, part: SettlementPart, distance: float, params: RebuildParams) -> bool:
    """A house or two with the community's name far from its point, while the census has houses at the point: the
    name alone does not move it (most of its houses are filed under another locality)."""
    houses_at_point = check.verdict in ("confirmed", "ambiguous")
    return houses_at_point and part.dwellings < MIN_PART_DWELLINGS and distance > params.near_m


def _on_osm_point(check: CommunityCheck, part: SettlementPart) -> RebuiltCommunity:
    c = check.community
    return RebuiltCommunity(
        name=c.name,
        place=c.place,
        lon=c.lon,
        lat=c.lat,
        confidence="medium",
        evidence=["census", "osm"],
        location_source="osm",
        census_locality=part.locality,
        osm_ids=[c.id],
        osm_point=(c.lon, c.lat),
        osm_name=c.name,
    )


def _whole(s: Settlement) -> SettlementPart:
    return SettlementPart(s.name, s.lon, s.lat, s.dwellings)


def _from_census(check: CommunityCheck, part: SettlementPart, params: RebuildParams) -> RebuiltCommunity:
    c = check.community
    named = check.verdict != "other_name"
    town = c.place in TOWN_PLACES
    proper = is_proper_name(part.locality)
    # The census name replaces the OSM one only for a community-sized locality the residents named
    if not named and not town and proper and part.dwellings >= params.min_new:
        name, other = display_name(part.locality), c.name
    else:
        name, other = c.name, display_name(part.locality) if proper else ""
    return RebuiltCommunity(
        name=name,
        place=c.place,
        lon=part.lon,
        lat=part.lat,
        confidence="high" if named or town else "medium",
        evidence=["census", "osm"],
        location_source="census",
        dwellings=part.dwellings,
        census_locality=part.locality,
        other_names=[other] if other and place_core(other) != place_core(name) else [],
        osm_ids=[c.id],
        osm_point=(c.lon, c.lat),
        osm_name=c.name,
    )


def rebuild(
    area: Area,
    checks: list[CommunityCheck],
    settlements: list[Settlement],
    buildings: list[Building],
    params: RebuildParams,
    osm: list[dict] | None = None,
    current: list[dict] | None = None,
) -> Rebuild:
    """The new community list from the audit of the OSM places. `osm` are the OSM features' properties and
    coordinates ({"id", "access", "access_source", "population", ...}), for their piers and population; `current`
    those of the area file as it is ({"id", "name", "lon", "lat", "osm_ids"}), for their ids."""
    index = BuildingIndex([b for b in buildings if b.confidence >= params.min_confidence])
    extras = {f["id"]: f for f in osm or []}

    # 1. OSM communities on census houses: one community per census locality, the best match first
    claims: dict[tuple[int, str], list[tuple[tuple, CommunityCheck, SettlementPart]]] = defaultdict(list)
    kept: list[RebuiltCommunity] = []
    for check in checks:
        if check.settlement is None or check.verdict not in _RANK:
            continue
        c = check.community
        town = c.place in TOWN_PLACES
        part = _whole(check.settlement) if town else _target_part(check, params)
        distance = metres(c.lon, c.lat, part.lon, part.lat)
        if not town and _lone_namesake_away(check, part, distance, params):
            kept.append(_on_osm_point(check, part))
            continue
        key = (id(check.settlement), "" if town else part.locality)
        rank = (_RANK[check.verdict], -check.name_score, distance)
        claims[key].append((rank, check, part))

    dropped: list[Dropped] = []
    claimed_parts: set[tuple[int, str]] = set()
    for key, group in claims.items():
        group.sort(key=lambda g: g[0])
        _, best, part = group[0]
        community = _from_census(best, part, params)
        kept.append(community)
        claimed_parts.add(key)
        if not key[1]:  # a town takes every locality of its settlement
            claimed_parts.update((key[0], p.locality) for p in best.settlement.parts)
        for _, other, _ in group[1:]:
            community.osm_ids.append(other.community.id)
            if place_core(other.community.name) not in {
                place_core(n) for n in [community.name, *community.other_names]
            }:
                community.other_names.append(other.community.name)
            dropped.append(
                Dropped(other.community, "merged", f"same census locality {part.locality}", merged_into=community.name)
            )

    # 2. OSM communities the census does not show: kept only where the satellite sees houses
    for check in checks:
        if check.verdict != "not_found":
            continue
        c = check.community
        near = index.around(c.lon, c.lat, params.building_radius_m)
        wide = len(index.around(c.lon, c.lat, 1_000))
        if len(near) < params.min_buildings:
            detail = f"{len(near)} buildings within {params.building_radius_m:.0f} m, no census dwelling within 500 m"
            dropped.append(Dropped(c, "no_evidence", detail, buildings_near=len(near), buildings_1km=wide))
            continue
        lon, lat = median_point([(b.lon, b.lat) for b in near])
        twin = _namesake(kept, c.name, lon, lat, params)
        if twin is not None:
            twin.osm_ids.append(c.id)
            dropped.append(Dropped(c, "merged", "same name nearby", merged_into=twin.name, buildings_near=len(near)))
            continue
        kept.append(
            RebuiltCommunity(
                name=c.name,
                place=c.place,
                lon=lon,
                lat=lat,
                confidence="low",
                evidence=["osm", "satellite"],
                location_source="satellite",
                osm_ids=[c.id],
                osm_point=(c.lon, c.lat),
                osm_name=c.name,
            )
        )

    # 3. Census localities no community stands for
    unnamed: list[SettlementPart] = []
    for s in settlements:
        if s.urban_share >= 0.5 or not in_circle(area.circle, s.lon, s.lat):
            continue
        for p in s.parts:
            if (id(s), p.locality) in claimed_parts or p.dwellings < params.min_new:
                continue
            if metres(area.hub_lon, area.hub_lat, p.lon, p.lat) <= area.hub_radius_m:
                continue
            if not is_proper_name(p.locality):
                unnamed.append(p)
                continue
            name = display_name(p.locality)
            if _namesake(kept, name, p.lon, p.lat, params) is not None:
                continue
            kept.append(
                RebuiltCommunity(
                    name=name,
                    place="village" if p.dwellings >= params.village_dwellings else "hamlet",
                    lon=p.lon,
                    lat=p.lat,
                    confidence="medium",
                    evidence=["census"],
                    location_source="census",
                    dwellings=p.dwellings,
                    census_locality=p.locality,
                )
            )

    # 4. Piers, population and satellite evidence of everything kept, then the ids
    for community in kept:
        for osm_id in community.osm_ids:
            extra = extras.get(osm_id, {})
            if community.access is None and extra.get("access"):
                community.access, community.access_source = extra["access"], extra.get("access_source")
            if community.population is None and extra.get("population"):
                community.population = extra["population"]
        community.satellite_buildings = len(index.around(community.lon, community.lat, params.building_radius_m))
        if community.satellite_buildings and "satellite" not in community.evidence:
            community.evidence.append("satellite")
    assign_ids(kept, current or [], params)
    kept.sort(key=lambda c: (c.name, c.id))
    return Rebuild(kept, dropped, sorted(unnamed, key=lambda p: -p.dwellings))


def _namesake(kept: list[RebuiltCommunity], name: str, lon: float, lat: float, params: RebuildParams):
    core = place_core(name)
    for community in kept:
        names = [community.name, *community.other_names]
        if metres(lon, lat, community.lon, community.lat) <= params.duplicate_m and any(
            max(similarity(core, place_core(n)), similarity(place_core(n), core)) >= params.name_match for n in names
        ):
            return community
    return None


def assign_ids(kept: list[RebuiltCommunity], current: list[dict], params: RebuildParams) -> None:
    """Give an id to the communities that have none: the id of the current file's community each one comes from (same
    OSM point, or same census locality or name close to where it was built), else a new geohash id."""
    given = [f for f in current if str(f.get("id", "")).startswith(ID_PREFIX)]
    taken = {c.id for c in kept if c.id}
    for community in kept:
        if community.id:
            continue
        for f in given:
            if f["id"] not in taken and _same_community(f, community, params):
                community.id = f["id"]
                taken.add(f["id"])
                break
    for community in kept:
        if community.id:
            continue
        base = ID_PREFIX + geohash(community.lon, community.lat)
        candidate, n = base, 2
        while candidate in taken:
            candidate, n = f"{base}-{n}", n + 1
        community.id = candidate
        taken.add(candidate)


def _same_community(feature: dict, community: RebuiltCommunity, params: RebuildParams) -> bool:
    if set(feature.get("osm_ids") or []) & set(community.osm_ids):
        return True
    # Where the build put it, before a decision moved or renamed it
    lon, lat = feature.get("moved_from") or (feature["lon"], feature["lat"])
    if metres(lon, lat, community.lon, community.lat) > params.reuse_m:
        return False
    if community.census_locality and feature.get("census_locality") == community.census_locality:
        return True
    names = {place_core(feature["name"]), place_core(feature.get("renamed_from") or "")}
    return place_core(community.name) in names
