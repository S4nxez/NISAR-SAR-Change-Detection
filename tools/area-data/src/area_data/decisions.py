"""Decisions people take on the community list, written in the area's config (areas/<id>.json) with their reason, and
applied on every build after the rules of rebuild.py. They are how a person overrides the sources: a reviewer who
knows a dropped point is a real community restores it; one who knows two communities are one drops the other.

  keep    {"osm_id", "why", ["lon", "lat"]}   restore an OSM place the rules dropped, at its OSM point or the given one
  add     {"id": "manual-<slug>", "name", "lon", "lat", "why", ["place"]}   a community no source has
  drop    {"id" or "osm_id", "why"}           leave a community out
  rename  {"id", "name", "why"}               the old name stays in other_names and renamed_from
  move    {"id", "lon", "lat", "why"}         the id stays; moved_from keeps where the build had put it
  place   {"id", "place", "why"}              its kind: hamlet, village, town...

Every decision needs a "why". A decision that no longer matches anything stops the build: the list never silently
ignores a decision someone took.
"""

from dataclasses import dataclass

from area_data.model import Community
from area_data.rebuild import Dropped, Rebuild, RebuildParams, RebuiltCommunity, assign_ids

_FIELDS = {
    "keep": ({"osm_id", "why"}, {"lon", "lat"}),
    "add": ({"id", "name", "lon", "lat", "why"}, {"place"}),
    "drop": ({"why"}, {"id", "osm_id"}),
    "rename": ({"id", "name", "why"}, set()),
    "move": ({"id", "lon", "lat", "why"}, set()),
    "place": ({"id", "place", "why"}, set()),
}
MANUAL_PREFIX = "manual-"


@dataclass(frozen=True)
class Decision:
    action: str
    why: str
    id: str = ""
    osm_id: str = ""
    name: str = ""
    place: str = ""
    lon: float | None = None
    lat: float | None = None

    def describe(self) -> str:
        target = self.id or self.osm_id
        change = {
            "rename": f" to {self.name}",
            "move": f" to {self.lon}, {self.lat}",
            "place": f" as {self.place}",
            "add": f" {self.name}",
        }.get(self.action, "")
        return f"{self.action} {target}{change}"


def parse(items: list[dict]) -> list[Decision]:
    decisions, errors = [], []
    for n, item in enumerate(items, start=1):
        action = item.get("action")
        if action not in _FIELDS:
            errors.append(f"decision {n}: unknown action {action!r}")
            continue
        required, optional = _FIELDS[action]
        given = set(item) - {"action"}
        missing, unknown = required - given, given - required - optional
        if missing or unknown:
            errors.append(f"decision {n} ({action}): missing {sorted(missing)}, unknown {sorted(unknown)}")
            continue
        if action == "drop" and not ({"id", "osm_id"} & given):
            errors.append(f"decision {n} (drop): needs an id or an osm_id")
            continue
        if action == "add" and not item["id"].startswith(MANUAL_PREFIX):
            errors.append(f"decision {n} (add): the id of a community added by hand starts with {MANUAL_PREFIX}")
            continue
        if not str(item["why"]).strip():
            errors.append(f"decision {n} ({action}): the why is empty")
            continue
        decisions.append(Decision(**{"action": action, **{k: v for k, v in item.items() if k != "action"}}))
    if errors:
        raise SystemExit("Invalid decisions:\n  " + "\n  ".join(errors))
    return decisions


def apply(
    result: Rebuild, decisions: list[Decision], osm: list[dict], current: list[dict], params: RebuildParams
) -> list[str]:
    """Applies the decisions to the rebuilt list in place; returns what each did. Restored and added communities get
    their ids here, so later decisions can name them."""
    osm_by_id = {f["id"]: f for f in osm}
    errors: list[str] = []
    applied: list[str] = []

    def done(decision: Decision, community: RebuiltCommunity | None = None) -> None:
        applied.append(f"{decision.describe()}: {decision.why}")
        if community is not None:
            community.decisions.append(decision.why)

    for d in (d for d in decisions if d.action == "keep"):
        dropped = next((x for x in result.dropped if x.community.id == d.osm_id and x.reason != "merged"), None)
        feature = osm_by_id.get(d.osm_id)
        if dropped is None or feature is None:
            errors.append(f"keep {d.osm_id}: not an OSM place the rules dropped")
            continue
        result.dropped.remove(dropped)
        at = (d.lon, d.lat) if d.lon is not None else (feature["lon"], feature["lat"])
        community = RebuiltCommunity(
            name=feature["name"],
            place=feature.get("place") or "hamlet",
            lon=at[0],
            lat=at[1],
            confidence="manual",
            evidence=["osm", "decision"],
            location_source="decision" if d.lon is not None else "osm",
            osm_ids=[d.osm_id],
            osm_point=(feature["lon"], feature["lat"]),
            osm_name=feature["name"],
            access=feature.get("access"),
            access_source=feature.get("access_source"),
            population=feature.get("population"),
        )
        result.communities.append(community)
        done(d, community)
    ids = {c.id for c in result.communities}
    for d in (d for d in decisions if d.action == "add"):
        if d.id in ids:
            errors.append(f"add {d.id}: the id is taken")
            continue
        community = RebuiltCommunity(
            name=d.name,
            place=d.place or "hamlet",
            lon=d.lon,
            lat=d.lat,
            confidence="manual",
            evidence=["decision"],
            location_source="decision",
            id=d.id,
        )
        result.communities.append(community)
        ids.add(d.id)
        done(d, community)
    assign_ids(result.communities, current, params)

    by_id = {c.id: c for c in result.communities}
    for d in (d for d in decisions if d.action in ("drop", "rename", "move", "place")):
        community = by_id.get(d.id) if d.id else next((c for c in result.communities if d.osm_id in c.osm_ids), None)
        if community is None:
            errors.append(f"{d.describe()}: no community has that id")
            continue
        if d.action == "drop":
            result.communities.remove(community)
            del by_id[community.id]
            gone = Community(community.id, community.name, community.place, community.lon, community.lat)
            result.dropped.append(Dropped(gone, "decision", d.why, osm_ids=tuple(community.osm_ids)))
        elif d.action == "rename":
            community.renamed_from = community.renamed_from or community.name
            if community.name not in community.other_names:
                community.other_names.append(community.name)
            community.name = d.name
        elif d.action == "move":
            community.moved_from = community.moved_from or [round(community.lon, 6), round(community.lat, 6)]
            community.lon, community.lat = d.lon, d.lat
            community.location_source = "decision"
        else:
            community.place = d.place
        done(d, community)
    if errors:
        listed = "\n  ".join(errors)
        raise SystemExit(f"Decisions that match nothing (fix or remove them in the area's config):\n  {listed}")
    result.communities.sort(key=lambda c: (c.name, c.id))
    return applied
