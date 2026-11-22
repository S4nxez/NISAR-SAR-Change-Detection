"""Whole-record classes of the communities of an area, and the per-pass counts the page shows (classify_communities).

The rules, with their reasons, are in docs/community-classes.md. A community's class comes from every evaluated pass
it has data on and from what the maps say about its access (the area's communities file):
  - no_data:    no evaluated pass has data on it;
  - monitored:  some pass linked it to the hub through a channel at least as wide as the narrowest width level, so
                isolation means it lost a route it had;
  - unresolved: the radar cannot judge its water. Either it saw water nearby but never linked it that way
                (narrow_channel: one-pixel creeks come and go between passes), or it never saw water nearby but a
                waterway is mapped within the access radius (unseen_channel: a creek too narrow, or too covered by the
                forest, for the radar). Calling it isolated would be a false alarm, calling it inland a false comfort;
  - road:       the radar never saw water nearby and a mapped land path links it to the hub: supplied by road;
  - dependent:  the radar never saw water nearby, no waterway is mapped nearby, and a mapped land path links it to
                monitored communities (its anchors): it reaches the river through them;
  - inland:     the radar never saw water nearby, and the maps show no waterway nearby and no path to the hub or to a
                monitored community. Nothing says it depends on the river; nothing proves it does not either.

A dependent community's status on a pass is the best of its anchors' (connected, then at risk, then no data): it is
isolated only when every anchor is. Per-pass counts are over monitored and dependent communities, so "isolated"
always means a lost route. An isolation is unconfirmed when the community was not isolated on its previous pass with
data (or has none): it counts as at risk until a second pass confirms it.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from worker.domain.passes import EvaluatedPass, RouteResult, RouteStatus

# The target of a land link that reaches the hub town instead of another community
HUB = "hub"


@dataclass(frozen=True)
class LandLink:
    """A place a community reaches along mapped land paths: another community's id, or HUB."""

    to: str
    km: float


@dataclass(frozen=True)
class CommunityAccess:
    """What the maps say about a community's access, besides the radar (the area's communities file)."""

    community_id: str
    # Distance to the nearest mapped waterway; None when none is mapped nearby
    mapped_water_m: float | None = None
    # Places reachable along mapped land paths, nearest first
    land_links: tuple[LandLink, ...] = ()


@dataclass(frozen=True)
class ClassifyCommunitiesInputs:
    area_id: str
    access_radius_m: float
    community_ids: tuple[str, ...]
    # Every evaluated pass of the area, oldest first
    passes: tuple[EvaluatedPass, ...]
    # Communities without an entry have no mapped waterway nearby and no land link
    access: tuple[CommunityAccess, ...] = ()


class CommunityClass(StrEnum):
    MONITORED = "monitored"
    DEPENDENT = "dependent"
    UNRESOLVED = "unresolved"
    ROAD = "road"
    INLAND = "inland"
    NO_DATA = "no_data"


class UnresolvedReason(StrEnum):
    # Water seen nearby, but only through channels narrower than the narrowest width level
    NARROW_CHANNEL = "narrow_channel"
    # No water seen nearby, but a waterway mapped within the access radius
    UNSEEN_CHANNEL = "unseen_channel"


@dataclass(frozen=True)
class StatusCounts:
    connected: int = 0
    at_risk: int = 0
    isolated: int = 0
    no_data: int = 0


@dataclass(frozen=True)
class PassCounts:
    pass_id: str
    counts: StatusCounts
    # Isolated on this pass but not on the previous one with data
    unconfirmed: tuple[str, ...]
    # Each dependent community's status on this pass, from its anchors' (before the confirmation rule)
    dependents: dict[str, RouteStatus] = field(default_factory=dict)


@dataclass(frozen=True)
class Classification:
    area_id: str
    classes: dict[str, CommunityClass]
    passes: tuple[PassCounts, ...]
    # Why each unresolved community is
    reasons: dict[str, UnresolvedReason] = field(default_factory=dict)
    # The monitored communities each dependent one reaches by land, nearest first
    anchors: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def totals(self) -> dict[CommunityClass, int]:
        return {kind: sum(1 for c in self.classes.values() if c == kind) for kind in CommunityClass}


def classify(
    area_id: str,
    access_radius_m: float,
    community_ids: list[str],
    passes: list[EvaluatedPass],
    access: list[CommunityAccess] | tuple[CommunityAccess, ...] = (),
) -> Classification:
    ordered = sorted(passes, key=lambda p: (p.date, p.time_utc))
    history = {cid: [_route(p, cid) for p in ordered] for cid in community_ids}
    maps = {a.community_id: a for a in access}
    classes: dict[str, CommunityClass] = {}
    reasons: dict[str, UnresolvedReason] = {}
    for cid, routes in history.items():
        kind, reason = _class_of(routes, access_radius_m, maps.get(cid))
        classes[cid] = kind
        if reason is not None:
            reasons[cid] = reason

    # Dependents can only be told once the monitored communities are known
    anchors: dict[str, tuple[str, ...]] = {}
    for cid in community_ids:
        if classes[cid] != CommunityClass.INLAND or cid not in maps:
            continue
        reached = _anchors(maps[cid], classes)
        if reached:
            classes[cid] = CommunityClass.DEPENDENT
            anchors[cid] = reached
    for cid, reached in anchors.items():
        history[cid] = [_through([history[a][index] for a in reached]) for index in range(len(ordered))]

    counted = [cid for cid in community_ids if classes[cid] in (CommunityClass.MONITORED, CommunityClass.DEPENDENT)]
    tallied = []
    for index, evaluated in enumerate(ordered):
        tally = {status: 0 for status in RouteStatus}
        unconfirmed = []
        for cid in counted:
            status = history[cid][index].status
            if status == RouteStatus.ISOLATED and not _isolated_before(history[cid], index):
                unconfirmed.append(cid)
                status = RouteStatus.AT_RISK
            tally[status] += 1
        counts = StatusCounts(
            connected=tally[RouteStatus.CONNECTED],
            at_risk=tally[RouteStatus.AT_RISK],
            isolated=tally[RouteStatus.ISOLATED],
            no_data=tally[RouteStatus.NO_DATA],
        )
        dependents = {cid: history[cid][index].status for cid in anchors}
        tallied.append(PassCounts(evaluated.pass_id, counts, tuple(unconfirmed), dependents))
    return Classification(area_id, classes, tuple(tallied), reasons, anchors)


_NO_DATA = RouteResult(RouteStatus.NO_DATA, None, None)
_LINKED = (RouteStatus.CONNECTED, RouteStatus.AT_RISK)
# A dependent community takes the best status among its anchors'
_BEST_FIRST = (RouteStatus.CONNECTED, RouteStatus.AT_RISK, RouteStatus.NO_DATA, RouteStatus.ISOLATED)


def _route(evaluated: EvaluatedPass, community_id: str) -> RouteResult:
    return evaluated.status_of(community_id) or _NO_DATA


def _class_of(
    routes: list[RouteResult], access_radius_m: float, maps: CommunityAccess | None
) -> tuple[CommunityClass, UnresolvedReason | None]:
    """The class from the community's own passes and maps. A community that would be dependent is INLAND here."""
    seen = [route for route in routes if route.status != RouteStatus.NO_DATA]
    if not seen:
        return CommunityClass.NO_DATA, None
    if all(route.distance_to_water_m is not None and route.distance_to_water_m > access_radius_m for route in seen):
        if maps is not None and any(link.to == HUB for link in maps.land_links):
            return CommunityClass.ROAD, None
        if maps is not None and maps.mapped_water_m is not None and maps.mapped_water_m <= access_radius_m:
            return CommunityClass.UNRESOLVED, UnresolvedReason.UNSEEN_CHANNEL
        return CommunityClass.INLAND, None
    # A bottleneck of 0 is a link only through channels narrower than the narrowest width level
    if not any(route.status in _LINKED and route.bottleneck_m for route in seen):
        return CommunityClass.UNRESOLVED, UnresolvedReason.NARROW_CHANNEL
    return CommunityClass.MONITORED, None


def _anchors(maps: CommunityAccess, classes: dict[str, CommunityClass]) -> tuple[str, ...]:
    """The monitored communities a community reaches by land, nearest first (each once)."""
    reached: list[str] = []
    for link in maps.land_links:
        if classes.get(link.to) == CommunityClass.MONITORED and link.to not in reached:
            reached.append(link.to)
    return tuple(reached)


def _through(anchor_routes: list[RouteResult]) -> RouteResult:
    statuses = {route.status for route in anchor_routes}
    return RouteResult(next(s for s in _BEST_FIRST if s in statuses), None, None)


def _isolated_before(routes: list[RouteResult], index: int) -> bool:
    """Whether the community's last pass with data before `index` found it isolated too."""
    earlier = [route for route in routes[:index] if route.status != RouteStatus.NO_DATA]
    return bool(earlier) and earlier[-1].status == RouteStatus.ISOLATED
