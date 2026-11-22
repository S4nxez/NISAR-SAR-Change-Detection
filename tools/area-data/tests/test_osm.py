"""The OpenStreetMap generator, with the cases of its original tests (processing/tests/sources/test_places.py)."""

import pytest

from area_data.model import Circle
from area_data.osm import (
    access_collection,
    assign_access,
    circle_box,
    fetch,
    fetch_access,
    landing_from_element,
    line_from_element,
    overpass,
    place_from_element,
    places_collection,
)

SNAP = {"town": 3000, "hamlet": 500, "default": 300}


def test_a_town_takes_its_port_and_the_port_is_not_a_community():
    places = [
        {"name": "Alvarães", "place": "town", "lon": -64.8148, "lat": -3.2156},
        {"name": "Porto de Alvaraes", "place": "locality", "lon": -64.8044, "lat": -3.2110},
    ]
    kept = assign_access(places, [], SNAP)
    assert [p["name"] for p in kept] == ["Alvarães"]
    assert kept[0]["access"] == [-64.8044, -3.2110]
    assert kept[0]["access_source"] == "port: Porto de Alvaraes"


def test_the_nearest_landing_within_the_limit_of_the_place_kind():
    landing = [{"lon": -64.810, "lat": -3.211, "kind": "ferry terminal"}]  # about 600 m away
    (town,) = assign_access([{"name": "A", "place": "town", "lon": -64.8148, "lat": -3.2140}], landing, SNAP)
    (hamlet,) = assign_access([{"name": "B", "place": "hamlet", "lon": -64.8148, "lat": -3.2140}], landing, SNAP)
    assert town["access_source"] == "ferry terminal"
    assert "access" not in hamlet


def test_an_unknown_place_kind_uses_the_default_limit():
    landing = [{"lon": -64.8148, "lat": -3.2120, "kind": "pier"}]  # about 220 m away
    (p,) = assign_access([{"name": "C", "place": "locality", "lon": -64.8148, "lat": -3.2140}], landing, SNAP)
    assert p["access_source"] == "pier"


def test_a_place_on_its_landing_keeps_its_position():
    landing = [{"lon": -64.8148, "lat": -3.2140, "kind": "pier"}]
    (p,) = assign_access([{"name": "D", "place": "hamlet", "lon": -64.8148, "lat": -3.2140}], landing, SNAP)
    assert "access" not in p


def test_a_far_port_with_the_same_name_is_another_place():
    places = [
        {"name": "Nazaré", "place": "hamlet", "lon": -64.53, "lat": -3.17},
        {"name": "Porto Nazaré", "place": "hamlet", "lon": -64.90, "lat": -3.60},  # about 60 km away
    ]
    kept = assign_access(places, [], SNAP)
    assert len(kept) == 2 and "access" not in kept[0]


def test_a_port_named_after_no_place_is_a_community():
    assert len(assign_access([{"name": "Porto Velho", "place": "hamlet", "lon": -64.5, "lat": -3.1}], [], SNAP)) == 1


def test_place_from_element():
    element = {"id": 7, "lon": -64.1234567, "lat": -3.7654321, "tags": {"name": "Caiambé", "place": "village"}}
    with_population = {**element, "tags": {**element["tags"], "population": "1200"}}
    assert place_from_element(with_population) == {
        "id": "osm7",
        "name": "Caiambé",
        "place": "village",
        "lon": -64.123457,
        "lat": -3.765432,
        "population": 1200,
    }
    assert "population" not in place_from_element({**element, "tags": {"name": "X", "population": "about 50"}})
    assert place_from_element({**element, "tags": {"place": "hamlet"}}) is None


def test_landing_kinds_and_way_centres():
    assert landing_from_element({"lon": 1, "lat": 2, "tags": {"amenity": "ferry_terminal"}})["kind"] == "ferry terminal"
    assert landing_from_element({"center": {"lon": 1, "lat": 2}, "tags": {"man_made": "pier"}}) == {
        "lon": 1,
        "lat": 2,
        "kind": "pier",
    }
    assert landing_from_element({"lon": 1, "lat": 2, "tags": {"landuse": "port"}})["kind"] == "harbour"


def test_fetch_queries_the_box_of_the_circle_and_reads_the_date_of_the_data():
    queries = []

    def query(q):
        queries.append(q)
        if "place" in q:
            return {
                "osm3s": {"timestamp_osm_base": "2026-11-21T22:32:06Z"},
                "elements": [{"id": 1, "lon": 0.001, "lat": 0.0, "tags": {"name": "A", "place": "hamlet"}}],
            }
        return {"elements": [{"lon": 0.002, "lat": 0.0, "tags": {"man_made": "pier"}}]}

    places, landings, osm_base = fetch(Circle(0.0, 0.0, 11_057.4), query)

    assert [p["name"] for p in places] == ["A"]
    assert landings[0]["kind"] == "pier"
    assert osm_base == "2026-11-21T22:32:06Z"
    assert all("(-0.1000,-0.0993,0.1000,0.0993)" in q for q in queries)
    assert circle_box(Circle(0.0, 0.0, 11_057.4)) == "(-0.1000,-0.0993,0.1000,0.0993)"


def test_overpass_falls_back_to_the_next_mirror():
    calls = []

    def post(url, body):
        calls.append(url)
        if len(calls) == 1:
            raise OSError("down")
        return {"elements": [{"id": 1}]}

    assert overpass("q", post=post) == {"elements": [{"id": 1}]}
    assert len(calls) == 2


def test_overpass_stops_when_every_mirror_fails():
    def post(url, body):
        raise OSError("504")

    with pytest.raises(SystemExit, match="Overpass"):
        overpass("q", post=post)


def test_the_collection_drops_the_hub_and_places_outside_and_sorts_by_name_then_id():
    hub = {"id": "osm1", "name": "Hub", "place": "town", "lon": 0.0, "lat": 0.0}
    places = [
        {**hub, "access": [0.001, 0.0], "access_source": "pier"},
        {"id": "osm3", "name": "Bravo", "place": "hamlet", "lon": 0.01, "lat": 0.0},
        {"id": "osm2", "name": "Bravo", "place": "hamlet", "lon": 0.02, "lat": 0.0},
        {"id": "osm4", "name": "Alpha", "place": "hamlet", "lon": 0.0, "lat": 0.01},
        {"id": "osm5", "name": "Far", "place": "hamlet", "lon": 1.0, "lat": 1.0},
    ]

    collection = places_collection(Circle(0.0, 0.0, 5_000), "Hub", places, "2026-11-21T22:32:06Z")

    assert [f["properties"]["id"] for f in collection["features"]] == ["osm4", "osm2", "osm3"]
    assert collection["features"][0]["geometry"]["coordinates"] == [0.0, 0.01]
    assert "lon" not in collection["features"][0]["properties"]
    assert collection["hub_access"] == {"lon": 0.001, "lat": 0.0, "source": "pier"}
    assert collection["osm_base"] == "2026-11-21T22:32:06Z"
    assert "OpenStreetMap" in collection["attribution"]


def test_line_from_element_keeps_paths_and_waterways_with_their_tag():
    way = {
        "id": 7,
        "tags": {"highway": "track", "name": "Ramal"},
        "geometry": [{"lon": 1.0, "lat": 2.0}, {"lon": 1.1, "lat": 2.1}],
    }
    water = {"id": 8, "tags": {"waterway": "stream"}, "geometry": [{"lon": 1.0, "lat": 2.0}, {"lon": 1.1, "lat": 2.1}]}

    assert line_from_element(way) == {
        "type": "Feature",
        "properties": {"id": "osm-way-7", "kind": "path", "tag": "track", "name": "Ramal"},
        "geometry": {"type": "LineString", "coordinates": [[1.0, 2.0], [1.1, 2.1]]},
    }
    assert line_from_element(water)["properties"] == {"id": "osm-way-8", "kind": "waterway", "tag": "stream"}
    assert line_from_element({"id": 9, "tags": {"building": "yes"}, "geometry": way["geometry"]}) is None
    assert line_from_element({"id": 10, "tags": {"highway": "path"}, "geometry": way["geometry"][:1]}) is None


def test_fetch_access_and_its_collection_keep_the_ways_that_touch_the_circle_sorted_by_id():
    queries = []

    def query(q):
        queries.append(q)
        return {
            "osm3s": {"timestamp_osm_base": "2026-11-22T00:00:00Z"},
            "elements": [
                {
                    "id": 2,
                    "tags": {"highway": "track"},
                    "geometry": [{"lon": 0.0, "lat": 0.0}, {"lon": 0.5, "lat": 0.0}],
                },
                {
                    "id": 1,
                    "tags": {"waterway": "river"},
                    "geometry": [{"lon": 0.05, "lat": 0.0}, {"lon": 0.06, "lat": 0.0}],
                },
                {
                    "id": 3,
                    "tags": {"highway": "path"},
                    "geometry": [{"lon": 0.5, "lat": 0.5}, {"lon": 0.6, "lat": 0.6}],
                },
            ],
        }

    circle = Circle(0.0, 0.0, 11_057.4)
    lines, osm_base = fetch_access(circle, query)
    collection = access_collection(circle, lines, osm_base)

    assert 'way["highway"]' in queries[0] and 'way["waterway"]' in queries[0]
    assert collection["osm_base"] == "2026-11-22T00:00:00Z"
    assert [f["properties"]["id"] for f in collection["features"]] == ["osm-way-1", "osm-way-2"]
