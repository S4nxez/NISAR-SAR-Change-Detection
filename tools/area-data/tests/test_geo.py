import pytest

from area_data.geo import geohash, in_circle, median_point, metres, polygon_meets_circle, single_link_groups
from area_data.model import Circle


def test_metres_matches_a_degree_of_latitude_and_of_longitude_at_the_equator():
    assert metres(0, 0, 0, 1) == pytest.approx(110_574, rel=1e-3)
    assert metres(0, 0, 1, 0) == pytest.approx(111_320, rel=1e-3)


def test_in_circle_with_margin():
    circle = Circle(0, 0, 1_000)
    assert in_circle(circle, 0.005, 0)
    assert not in_circle(circle, 0.02, 0)
    assert in_circle(circle, 0.02, 0, margin_m=2_000)


def _square(lon0, lat0, side):
    return [[[lon0, lat0], [lon0 + side, lat0], [lon0 + side, lat0 + side], [lon0, lat0 + side], [lon0, lat0]]]


def test_polygon_meets_circle_when_it_holds_the_centre():
    assert polygon_meets_circle([_square(-1, -1, 2)], Circle(0, 0, 1_000))


def test_polygon_meets_circle_when_an_edge_crosses_it_without_a_vertex_inside():
    # A long thin strip passing 500 m north of the centre, its vertices far away
    strip = [[[-1, 0.0045], [1, 0.0045], [1, 0.006], [-1, 0.006], [-1, 0.0045]]]
    assert polygon_meets_circle([strip], Circle(0, 0, 1_000))


def test_polygon_far_away_does_not_meet_the_circle():
    assert not polygon_meets_circle([_square(1, 1, 0.5)], Circle(0, 0, 1_000))


def test_single_link_groups_chains_close_points_and_splits_distant_ones():
    # 0-1-2 chained at about 100 m steps (0 and 2 are 200 m apart), 3 is 2 km away
    points = [(0.0, 0.0), (0.0009, 0.0), (0.0018, 0.0), (0.02, 0.0)]
    assert single_link_groups(points, link_m=150) == [[0, 1, 2], [3]]


def test_median_point_is_not_pulled_by_an_outlier():
    assert median_point([(0, 0), (1, 1), (2, 2), (100, 100), (3, 3)]) == (2, 2)
    assert median_point([(0, 0), (2, 4)]) == (1, 2)


def test_geohash_matches_the_reference_encoding():
    # The classic example of the geohash reference: 42.6 N, 5.6 W is ezs42
    assert geohash(-5.6, 42.6, 5) == "ezs42"
    assert len(geohash(-64.71, -3.35)) == 8


def test_geohash_of_close_points_shares_a_prefix():
    assert geohash(-64.7100, -3.3500)[:6] == geohash(-64.7103, -3.3502)[:6]
