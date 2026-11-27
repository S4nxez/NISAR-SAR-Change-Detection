import pytest
from factories import AREA, community, dwellings

from area_data.audit import AuditParams, audit
from area_data.decisions import apply, parse
from area_data.rebuild import RebuildParams, rebuild

PARAMS = RebuildParams()
OSM = [
    {"id": "osm-Bacuri", "name": "Bacuri", "place": "hamlet", "lon": 0.05, "lat": 0.05},
    {"id": "osm-Maranhao", "name": "Maranhao", "place": "hamlet", "lon": 0.09, "lat": 0.09, "access": [0.0901, 0.09],
     "access_source": "pier"},
]  # fmt: skip


def built(decisions, current=None):
    places = [community(f["name"], f["lon"], f["lat"], f["id"]) for f in OSM]
    checked = audit(AREA, places, dwellings(0.052, 0.05, "BACURI", 12), AuditParams())
    result = rebuild(AREA, checked.checks, checked.settlements, [], PARAMS, OSM, current or [])
    applied = apply(result, parse(decisions), OSM, current or [], PARAMS)
    return result, applied


def by_name(result, name):
    return next(c for c in result.communities if c.name == name)


def bacuri_id():
    result, _ = built([])
    return by_name(result, "Bacuri").id


def test_without_decisions_the_rules_alone_decide():
    result, applied = built([])
    assert [c.name for c in result.communities] == ["Bacuri"]
    assert [d.community.id for d in result.dropped] == ["osm-Maranhao"]
    assert applied == []


def test_keep_restores_a_dropped_osm_place_with_its_pier():
    result, applied = built([{"action": "keep", "osm_id": "osm-Maranhao", "why": "Pier in use"}])
    maranhao = by_name(result, "Maranhao")
    assert (maranhao.confidence, maranhao.location_source, maranhao.decisions) == ("manual", "osm", ["Pier in use"])
    assert maranhao.access == [0.0901, 0.09] and maranhao.id.startswith("geo-")
    assert result.dropped == []
    assert applied == ["keep osm-Maranhao: Pier in use"]


def test_keep_at_a_given_point():
    result, _ = built([{"action": "keep", "osm_id": "osm-Maranhao", "lon": 0.091, "lat": 0.09, "why": "Houses"}])
    maranhao = by_name(result, "Maranhao")
    assert (maranhao.lon, maranhao.location_source) == (0.091, "decision")


def test_add_drop_rename_move_and_place():
    the_id = bacuri_id()
    result, applied = built(
        [
            {"action": "add", "id": "manual-sitio-novo", "name": "Sítio Novo", "lon": 0.07, "lat": 0.07, "why": "A"},
            {"action": "rename", "id": the_id, "name": "Bom Jesus do Bacuri", "why": "B"},
            {"action": "move", "id": the_id, "lon": 0.0525, "lat": 0.0501, "why": "C"},
            {"action": "place", "id": the_id, "place": "village", "why": "D"},
        ]
    )
    bacuri = by_name(result, "Bom Jesus do Bacuri")
    assert bacuri.id == the_id
    assert bacuri.renamed_from == "Bacuri" and "Bacuri" in bacuri.other_names
    assert bacuri.moved_from is not None and (bacuri.lon, bacuri.lat) == (0.0525, 0.0501)
    assert bacuri.place == "village" and bacuri.decisions == ["B", "C", "D"]
    added = by_name(result, "Sítio Novo")
    assert (added.id, added.confidence, added.evidence) == ("manual-sitio-novo", "manual", ["decision"])
    assert len(applied) == 4

    dropped, _ = built([{"action": "drop", "osm_id": "osm-Bacuri", "why": "Abandoned in 2025"}])
    assert dropped.communities == []
    assert ("osm-Bacuri", "", "decision") in dropped.id_map()


def test_a_renamed_and_moved_community_keeps_its_id_on_the_next_build():
    the_id = bacuri_id()
    first, _ = built(
        [
            {"action": "rename", "id": the_id, "name": "Bom Jesus do Bacuri", "why": "B"},
            {"action": "move", "id": the_id, "lon": 0.06, "lat": 0.06, "why": "C"},
        ]
    )
    b = by_name(first, "Bom Jesus do Bacuri")
    # The next build reads the file the first one wrote; this one has lost its OSM link to show the other keys work
    feature = {"id": b.id, "name": b.name, "lon": b.lon, "lat": b.lat, "osm_ids": []}
    feature.update(census_locality=b.census_locality, moved_from=b.moved_from, renamed_from=b.renamed_from)
    current = [feature]
    second, _ = built([], current=current)
    assert by_name(second, "Bacuri").id == the_id


def test_a_decision_that_matches_nothing_stops_the_build():
    with pytest.raises(SystemExit, match="match nothing"):
        built([{"action": "rename", "id": "geo-00000000", "name": "X", "why": "stale"}])
    with pytest.raises(SystemExit, match="match nothing"):
        built([{"action": "keep", "osm_id": "osm-Bacuri", "why": "it was never dropped"}])


@pytest.mark.parametrize(
    ("decision", "message"),
    [
        ({"action": "merge", "why": "x"}, "unknown action"),
        ({"action": "drop", "id": "geo-1"}, "missing \\['why'\\]"),
        ({"action": "drop", "why": "x"}, "needs an id or an osm_id"),
        ({"action": "add", "id": "geo-1", "name": "X", "lon": 0, "lat": 0, "why": "x"}, "starts with manual-"),
        ({"action": "rename", "id": "geo-1", "name": "X", "why": " "}, "the why is empty"),
        ({"action": "move", "id": "geo-1", "lon": 0, "lat": 0, "why": "x", "colour": "red"}, "unknown \\['colour'\\]"),
    ],
)
def test_invalid_decisions_are_refused(decision, message):
    with pytest.raises(SystemExit, match=message):
        parse([decision])
