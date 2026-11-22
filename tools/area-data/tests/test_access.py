"""What the mapped paths and waterways say about each community's access (access.py)."""

from area_data.access import HUB, AccessParams, Hub, Line, annotate, land_links, lines_of, mapped_water
from area_data.geo import M_PER_DEG_LAT

# On the equator a degree of longitude is about 111.3 km and one of latitude 110.6 km: 0.001 degrees ~ 111 m
HUB_AT = Hub(0.0, 0.0, 500.0)
PARAMS = AccessParams(snap_m=300.0, max_path_km=30.0, water_search_m=2000.0)


def road(*points, tag="track") -> Line:
    return Line("path", tag, tuple(points))


def stream(*points, tag="stream") -> Line:
    return Line("waterway", tag, tuple(points))


def test_the_nearest_mapped_waterway_is_measured_to_the_line_not_its_points():
    # A stream running north-south 0.002 degrees (~223 m) east of the community, with its points far from it
    water = mapped_water({"a": (0.0, 0.0)}, [stream((0.002, -0.05), (0.002, 0.05))], PARAMS)

    assert 220 <= water["a"] <= 225


def test_waterways_beyond_the_search_distance_ditches_and_paths_say_nothing():
    lines = [
        stream((0.05, -0.05), (0.05, 0.05)),  # ~5.6 km away
        stream((0.001, -0.05), (0.001, 0.05), tag="ditch"),
        road((0.001, -0.05), (0.001, 0.05)),
    ]

    assert mapped_water({"a": (0.0, 0.0)}, lines, PARAMS) == {}


def test_communities_on_one_way_reach_each_other_and_the_hub_nearest_first():
    # A road east from the hub's town; b at ~11 km, c at ~22 km, each 100 m off the road
    lines = [road((0.0, 0.0), (0.1, 0.0), (0.2, 0.0))]
    points = {"b": (0.1, 0.0009), "c": (0.2, -0.0009)}

    links = land_links(points, HUB_AT, lines, PARAMS)

    assert [link["to"] for link in links["b"]] == ["hub", "c"]
    assert [link["to"] for link in links["c"]] == ["b", "hub"]
    # From b: 100 m to the road, then 11.1 km to the road's first point within the hub's radius
    assert 11.1 <= links["b"][0]["km"] <= 11.3


def test_ways_join_only_where_they_share_a_point():
    # Two roads that cross on the map without a shared node (a bridge over another road): no link
    lines = [road((0.0, -0.1), (0.0, 0.1)), road((-0.1, 0.05), (0.1, 0.05))]
    points = {"north": (0.0, 0.1), "west": (-0.1, 0.05)}

    assert "west" not in land_links(points, Hub(5.0, 5.0, 100.0), lines, PARAMS)
    joined = [road((0.0, -0.1), (0.0, 0.05), (0.0, 0.1)), road((-0.1, 0.05), (0.0, 0.05), (0.1, 0.05))]
    assert [link["to"] for link in land_links(points, Hub(5.0, 5.0, 100.0), joined, PARAMS)["west"]] == ["north"]


def test_a_community_farther_than_snap_m_from_every_path_is_not_on_them():
    lines = [road((0.0, 0.0), (0.1, 0.0))]
    points = {"near": (0.05, 250 / M_PER_DEG_LAT), "far": (0.05, 350 / M_PER_DEG_LAT)}

    links = land_links(points, HUB_AT, lines, PARAMS)

    assert "near" in links and "far" not in links


def test_links_longer_than_max_path_km_are_dropped():
    lines = [road((0.0, 0.0), (0.2, 0.0), (0.4, 0.0))]  # ~44.5 km
    points = {"mid": (0.15, 0.0), "end": (0.4, 0.0)}  # mid: 16.7 km from the hub, 27.8 km from end

    links = land_links(points, HUB_AT, lines, PARAMS)

    assert [link["to"] for link in links["end"]] == ["mid"]
    assert [link["to"] for link in links["mid"]] == ["hub", "end"]


def test_ways_that_are_not_in_use_do_not_link():
    lines = [road((0.0, 0.0), (0.1, 0.0), tag="proposed")]

    assert land_links({"b": (0.1, 0.0)}, HUB_AT, lines, PARAMS) == {}


def test_two_communities_never_link_through_the_hub_town_for_free():
    # Two roads leaving the hub's town in opposite directions, joined only inside its radius by no street
    lines = [road((0.004, 0.0), (0.1, 0.0)), road((-0.004, 0.0), (-0.1, 0.0))]
    points = {"east": (0.1, 0.0), "west": (-0.1, 0.0)}

    links = land_links(points, HUB_AT, lines, PARAMS)

    assert [link["to"] for link in links["east"]] == [HUB]
    assert [link["to"] for link in links["west"]] == [HUB]


def test_annotate_sets_only_what_the_maps_say_and_replaces_a_previous_run():
    features = [
        {
            "properties": {"id": "b", "name": "B", "land_links": [{"to": "old", "km": 1}]},
            "geometry": {"coordinates": [0.1, 0.0]},
        },
        {"properties": {"id": "lonely", "name": "L", "mapped_water_m": 5}, "geometry": {"coordinates": [3.0, 3.0]}},
    ]
    lines = [road((0.0, 0.0), (0.1, 0.0)), stream((0.1, 0.001), (0.2, 0.001))]

    annotate(features, HUB_AT, lines, PARAMS)

    # Measured to the first mapped point within the hub's radius: the start of the road
    assert features[0]["properties"]["land_links"] == [{"to": "hub", "km": 11.1}]
    assert 100 <= features[0]["properties"]["mapped_water_m"] <= 115
    assert features[1]["properties"] == {"id": "lonely", "name": "L"}


def test_lines_of_reads_a_snapshot():
    collection = {
        "features": [
            {
                "properties": {"id": "osm-way-1", "kind": "path", "tag": "track"},
                "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
            }
        ]
    }

    assert lines_of(collection) == [Line("path", "track", ((0.0, 0.0), (1.0, 1.0)))]
