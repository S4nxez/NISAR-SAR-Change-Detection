"""Checks the communities of an area file against the settlements the 2022 census found on the ground.

The census enumerators took a GPS point at every dwelling they visited (CNEFE). Grouping those points gives the
settlements as they are, with their size; their locality names say what people call them. Each community of the area
file (an OpenStreetMap place point) is compared with them:

  confirmed    a settlement with the same name within `near_m`: the point is right
  misplaced    the same name only further away, and nothing nearer: the point should move to the settlement
  ambiguous    the same name further away, but another settlement within `near_m`: needs a person to decide
  other_name   no settlement with that name, but one within `near_m` under another name (an alias, or a part of it)
  not_found    no dwelling within `near_m` and no settlement with that name within `search_m`: abandoned, a place
               that is not a settlement (a lake, a beach), or a point far off

Settlements with at least `min_unlisted` dwellings that no community stands for are reported as missing from the file.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

from area_data.geo import in_circle, median_point, metres, single_link_groups
from area_data.model import Address, Area, Community, Settlement, SettlementPart
from area_data.text import place_core, similarity

# Precision levels of a CNEFE coordinate taken at the address (original, adjusted or estimated); 4 to 6 are the
# centre of a block face, a locality or a census tract, too coarse to place a house
ADDRESS_PRECISION_MAX = 3


@dataclass(frozen=True)
class AuditParams:
    link_m: float = 300.0  # dwellings closer than this belong to the same settlement
    near_m: float = 500.0  # a settlement this close stands for the community
    search_m: float = 3000.0  # how far to look for a settlement with the community's name
    min_dwellings: int = 3  # smaller groups are isolated houses: they confirm a name, but stand for no other place
    min_unlisted: int = 10  # report missing settlements from this size up
    name_match: float = 0.85  # similarity of the name cores to call two names the same
    duplicate_m: float = 1000.0  # two communities with the same name this close are the same place


@dataclass(frozen=True)
class CommunityCheck:
    community: Community
    verdict: str
    settlement: Settlement | None = None
    offset_m: float | None = None
    name_score: float = 0.0
    duplicate_of: tuple[str, ...] = ()

    @property
    def location(self) -> tuple[float, float]:
        """Where the community is best placed: its settlement when the check found one, else the area file's point."""
        if self.settlement is not None and self.verdict in ("confirmed", "misplaced", "other_name"):
            return self.settlement.lon, self.settlement.lat
        return self.community.lon, self.community.lat

    @property
    def dwellings(self) -> int | None:
        return self.settlement.dwellings if self.settlement is not None and self.verdict != "ambiguous" else None


@dataclass
class Audit:
    checks: list[CommunityCheck]
    unlisted: list[Settlement]
    settlements: list[Settlement] = field(default_factory=list)

    def counts(self) -> Counter:
        return Counter(check.verdict for check in self.checks)


def settlements_from(addresses: list[Address], params: AuditParams) -> list[Settlement]:
    dwellings = [a for a in addresses if a.is_dwelling and a.precision <= ADDRESS_PRECISION_MAX]
    points = [(a.lon, a.lat) for a in dwellings]
    out = []
    for group in single_link_groups(points, params.link_m):
        lon, lat = median_point([points[i] for i in group])
        by_locality: dict[str, list[int]] = defaultdict(list)
        for i in group:
            by_locality[dwellings[i].locality].append(i)
        parts = sorted(
            (
                SettlementPart(name, *median_point([points[i] for i in members]), len(members))
                for name, members in by_locality.items()
                if name
            ),
            key=lambda p: -p.dwellings,
        )
        municipalities = Counter(dwellings[i].municipality for i in group)
        out.append(
            Settlement(
                lon=lon,
                lat=lat,
                dwellings=len(group),
                municipality=municipalities.most_common(1)[0][0],
                localities=tuple(p.locality for p in parts) or ("",),
                parts=tuple(parts),
                urban_share=sum(1 for i in group if dwellings[i].urban) / len(group),
            )
        )
    return sorted(out, key=lambda s: -s.dwellings)


def name_score(name: str, settlement: Settlement) -> float:
    core = place_core(name)
    return max((similarity(core, place_core(locality)) for locality in settlement.localities), default=0.0)


def check_community(community: Community, settlements: list[Settlement], params: AuditParams) -> CommunityCheck:
    around = sorted(
        (metres(community.lon, community.lat, s.lon, s.lat), i, s)
        for i, s in enumerate(settlements)
        if abs(s.lat - community.lat) < params.search_m / 100_000 + 0.01
    )
    around = [(d, s) for d, _, s in around if d <= params.search_m]
    named = [(d, s, score) for d, s in around if (score := name_score(community.name, s)) >= params.name_match]
    settled = [(d, s) for d, s in around if s.dwellings >= params.min_dwellings]
    nearest = settled[0] if settled and settled[0][0] <= params.near_m else None
    if named:
        d, s, score = named[0]
        if d <= params.near_m:
            return CommunityCheck(community, "confirmed", s, round(d), round(score, 2))
        if nearest is None:
            return CommunityCheck(community, "misplaced", s, round(d), round(score, 2))
        return CommunityCheck(community, "ambiguous", s, round(d), round(score, 2))
    if nearest is not None:
        d, s = nearest
        return CommunityCheck(community, "other_name", s, round(d), round(name_score(community.name, s), 2))
    return CommunityCheck(community, "not_found")


def _duplicates(communities: list[Community], params: AuditParams) -> dict[str, tuple[str, ...]]:
    out: dict[str, list[str]] = {}
    for i, a in enumerate(communities):
        for b in communities[i + 1 :]:
            core_a, core_b = place_core(a.name), place_core(b.name)
            same_name = max(similarity(core_a, core_b), similarity(core_b, core_a)) >= params.name_match
            if same_name and metres(a.lon, a.lat, b.lon, b.lat) <= params.duplicate_m:
                out.setdefault(a.id, []).append(b.id)
                out.setdefault(b.id, []).append(a.id)
    return {k: tuple(v) for k, v in out.items()}


def audit(area: Area, communities: list[Community], addresses: list[Address], params: AuditParams) -> Audit:
    settlements = settlements_from(addresses, params)
    duplicates = _duplicates(communities, params)
    checks = []
    for community in communities:
        check = check_community(community, settlements, params)
        if community.id in duplicates:
            check = replace(check, duplicate_of=duplicates[community.id])
        checks.append(check)
    stood_for = {id(c.settlement) for c in checks if c.settlement is not None}
    unlisted = [
        s
        for s in settlements
        if s.dwellings >= params.min_unlisted
        and id(s) not in stood_for
        and in_circle(area.circle, s.lon, s.lat)
        and metres(area.hub_lon, area.hub_lat, s.lon, s.lat) > area.hub_radius_m
        and not any(metres(c.lon, c.lat, s.lon, s.lat) <= params.near_m for c in communities)
    ]
    return Audit(checks, unlisted, settlements)
