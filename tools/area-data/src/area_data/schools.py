"""Where the area's schools are and which communities have to travel to reach one, stage by stage.

INEP's school census has no coordinates. A school is placed, in this order, at:
  1. the CNEFE school point (a census enumerator's GPS point) in the community its INEP address names;
  2. the CNEFE school point with the same school name in the municipality, unless the name is only a saint's and the
     address names a community;
  3. the settlement (audit.py) of the community its address names;
  4. the community of the area file its address names (or, with no place in the address, the community the school
     is named after), when only one of the same municipality has that name.
Otherwise it stays unlocated: mostly schools outside the area, whose CNEFE points are not read. The state's upper
secondary with "mediação tecnológica" (classes taught by satellite in the communities' own buildings) and its
indigenous education centres are one INEP school per municipality whose address is only the head office: they cannot
be placed, so the upper secondary results only say where an in-person school is.

Distances are straight lines. Most trips are by boat along winding channels, so the real trip is longer: the
distance is a lower bound to rank communities, not a travel time.
"""

from dataclasses import dataclass

from area_data.audit import CommunityCheck
from area_data.geo import metres
from area_data.model import SCHOOL, Address, LocatedSchool, School, Settlement
from area_data.text import (
    address_places,
    contains_run,
    distinctive,
    is_landscape,
    name_suffix_place,
    place_core,
    school_core,
    similarity,
    spelling_similarity,
)

STAGES = ("infant", "primary", "lower_secondary", "upper_secondary")
NAME_MATCH = 0.85
SCHOOL_NAME_MATCH = 0.9


@dataclass(frozen=True)
class StageAccess:
    stage: str
    school: LocatedSchool | None
    distance_m: float | None
    # A school with the stage within the local radius of the community
    local: bool


@dataclass(frozen=True)
class CommunitySchooling:
    check: CommunityCheck
    stages: tuple[StageAccess, ...]

    def stage(self, name: str) -> StageAccess:
        return next(s for s in self.stages if s.stage == name)


# Names of the state's municipality-wide records: one INEP school per municipality whose classes run in many
# communities (by satellite, or in the villages for indigenous education); their address is only the head office
_AGGREGATE_NAMES = ("MEDIACAO TECNOLOGICA", "CENTRO DE EDUCACAO INDIGENA")


def is_mediated_aggregate(school: School) -> bool:
    return school.state_run and any(name in school.name.upper() for name in _AGGREGATE_NAMES)


def school_points(addresses: list[Address]) -> list[Address]:
    """CNEFE teaching establishments, without the teachers' houses the census also files as such."""
    return [
        a
        for a in addresses
        if a.kind == SCHOOL and not ("PROFESSOR" in a.establishment.upper() and "ESCOLA" not in a.establishment.upper())
    ]


def _places_of(school: School) -> list[str]:
    suffix = name_suffix_place(school.name)
    places = address_places(school.address)
    return ([suffix] if suffix else []) + [p for p in places if p != suffix]


def locate(
    school: School, points: list[Address], settlements: list[Settlement], checks: list[CommunityCheck]
) -> LocatedSchool:
    if is_mediated_aggregate(school):
        return LocatedSchool(school, None, None, "unlocated", "state municipality-wide school: taught in many places")
    places = _places_of(school)
    in_municipality = [p for p in points if p.municipality == school.municipality]
    core = school_core(school.name)
    school_words = frozenset(core.split())
    for place in places:
        matches = [p for p in in_municipality if _same_place(place, p.locality, school_words)]
        if matches:
            best = max(matches, key=lambda p: spelling_similarity(core, school_core(p.establishment)))
            return LocatedSchool(school, best.lon, best.lat, "cnefe_school", f"locality {best.locality}")
    # By school name: a saint's name ("ESCOLA MUNICIPAL SAO SEBASTIAO") is shared by many schools, so it is only
    # trusted when the address names no community to contradict it
    if len(core) >= 6 and (distinctive(core) or not places):
        named = [
            p for p in in_municipality if spelling_similarity(core, school_core(p.establishment)) >= SCHOOL_NAME_MATCH
        ]
        if len(named) == 1 or (named and _together(named)):
            return LocatedSchool(school, named[0].lon, named[0].lat, "cnefe_school", f"name {named[0].establishment}")
    for place in places:
        matches = [
            s
            for s in settlements
            if s.municipality == school.municipality and any(_same_place(place, loc) for loc in s.localities[:3])
        ]
        if matches:
            best = max(matches, key=lambda s: s.dwellings)
            return LocatedSchool(school, best.lon, best.lat, "settlement", f"settlement {best.name}")
    # Communities have no municipality: the one of their settlement, when they have one, keeps a school of another
    # municipality from landing on a namesake
    same_municipality = [
        c for c in checks if c.dwellings is not None and c.settlement.municipality == school.municipality
    ]
    for place in places:
        matches = [c for c in same_municipality if similarity(place, place_core(c.community.name)) >= NAME_MATCH]
        if len(matches) == 1:
            lon, lat = matches[0].location
            return LocatedSchool(school, lon, lat, "community", f"community {matches[0].community.name}")
    # Last, when the address names no place, the school's own name if it is exactly a community's: rural schools are
    # often named after their community ("ESCOLA MUN RURAL FLORA AGRICOLA" at "AREA RURAL"), but also after people
    # and saints, so an address naming another community wins
    if core and not places:
        matches = [c for c in same_municipality if place_core(c.community.name) == core]
        if len(matches) == 1:
            lon, lat = matches[0].location
            return LocatedSchool(school, lon, lat, "community", f"community {matches[0].community.name}")
    return LocatedSchool(school, None, None, "unlocated", "address names no known place")


def _same_place(place: str, locality: str, school_words: frozenset[str] = frozenset()) -> bool:
    """Whether an address place is a census locality. Localities that only name a river ("RIO SOLIMOES", given to
    scattered riverside houses) say nothing about which community it is. A devotion ("SOCORRO") stands for a longer
    locality ("NOSSA SENHORA DO PERPETUO SOCORRO") only when the school's own name carries it too."""
    core = place_core(locality)
    if is_landscape(core):
        return False
    if similarity(place, core) >= NAME_MATCH:
        return True
    words = place.split()
    return set(words) <= school_words and contains_run(core.split(), words)


def _together(points: list[Address], within_m: float = 300.0) -> bool:
    """Several CNEFE points of one school (annexes, buildings) count as one place when they are close together."""
    first = points[0]
    return all(metres(first.lon, first.lat, p.lon, p.lat) <= within_m for p in points)


def offers(school: School, stage: str) -> bool:
    return school.active and getattr(school, stage) > 0


def schooling(checks: list[CommunityCheck], schools: list[LocatedSchool], local_m: float) -> list[CommunitySchooling]:
    located = [s for s in schools if s.located]
    out = []
    for check in checks:
        lon, lat = check.location
        stages = []
        for stage in STAGES:
            candidates = [(metres(lon, lat, s.lon, s.lat), s) for s in located if offers(s.school, stage)]
            if not candidates:
                stages.append(StageAccess(stage, None, None, False))
                continue
            distance, nearest = min(candidates, key=lambda t: t[0])
            stages.append(StageAccess(stage, nearest, round(distance), distance <= local_m))
        out.append(CommunitySchooling(check, tuple(stages)))
    return out
