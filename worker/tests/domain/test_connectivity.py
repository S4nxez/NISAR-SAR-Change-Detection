from datetime import date

from fakes import route

from worker.domain.connectivity import (
    HUB,
    CommunityAccess,
    CommunityClass,
    LandLink,
    StatusCounts,
    UnresolvedReason,
    classify,
)
from worker.domain.passes import CommunityRoute, EvaluatedPass, RouteStatus

CONNECTED = route(RouteStatus.CONNECTED, 100)
AT_RISK = route(RouteStatus.AT_RISK, 40)
ISOLATED = route(RouteStatus.ISOLATED, None, 200)
FAR = route(RouteStatus.ISOLATED, None, 2000)
NO_DATA = route(RouteStatus.NO_DATA, None, None)
RADIUS = 500


def evaluated(pass_id: str, day: str, **routes) -> EvaluatedPass:
    return EvaluatedPass(
        pass_id, date.fromisoformat(day), "10:00", tuple(CommunityRoute(cid, r) for cid, r in routes.items())
    )


def classes_of(*passes: EvaluatedPass, ids=("a",), access=()) -> dict[str, CommunityClass]:
    return classify("tefe", RADIUS, list(ids), list(passes), access).classes


def links(*targets: str) -> tuple[LandLink, ...]:
    return tuple(LandLink(target, 5.0 + index) for index, target in enumerate(targets))


def test_a_community_found_a_route_on_any_pass_is_monitored():
    assert classes_of(evaluated("p1", "2026-01-01", a=ISOLATED), evaluated("p2", "2026-02-01", a=AT_RISK)) == {
        "a": CommunityClass.MONITORED
    }


def test_a_community_always_far_from_water_is_inland():
    assert classes_of(evaluated("p1", "2026-01-01", a=FAR), evaluated("p2", "2026-02-01", a=NO_DATA)) == {
        "a": CommunityClass.INLAND
    }


def test_a_community_near_water_that_never_had_a_route_is_unresolved_through_a_narrow_channel():
    result = classify(
        "tefe", RADIUS, ["a"], [evaluated("p1", "2026-01-01", a=FAR), evaluated("p2", "2026-02-01", a=ISOLATED)]
    )

    assert result.classes == {"a": CommunityClass.UNRESOLVED}
    assert result.reasons == {"a": UnresolvedReason.NARROW_CHANNEL}


def test_a_community_linked_only_through_channels_narrower_than_the_narrowest_width_is_unresolved():
    narrow_only = route(RouteStatus.AT_RISK, 0, 0)

    assert classes_of(evaluated("p1", "2026-01-01", a=narrow_only)) == {"a": CommunityClass.UNRESOLVED}


def test_a_community_never_near_water_is_inland_even_with_a_link_to_the_river_far_away():
    linked_far = route(RouteStatus.ISOLATED, 100, 2000)

    assert classes_of(evaluated("p1", "2026-01-01", a=linked_far)) == {"a": CommunityClass.INLAND}


def test_a_community_without_data_on_any_pass_is_no_data_even_when_missing_from_the_passes():
    assert classes_of(evaluated("p1", "2026-01-01", a=NO_DATA), ids=("a", "added_later")) == {
        "a": CommunityClass.NO_DATA,
        "added_later": CommunityClass.NO_DATA,
    }


def test_counts_cover_only_monitored_communities():
    result = classify(
        "tefe",
        RADIUS,
        ["a", "b", "inland"],
        [evaluated("p1", "2026-01-01", a=CONNECTED, b=AT_RISK, inland=FAR)],
    )

    assert result.passes[0].counts == StatusCounts(connected=1, at_risk=1)
    assert result.totals == {
        CommunityClass.MONITORED: 2,
        CommunityClass.DEPENDENT: 0,
        CommunityClass.UNRESOLVED: 0,
        CommunityClass.ROAD: 0,
        CommunityClass.INLAND: 1,
        CommunityClass.NO_DATA: 0,
    }


def test_a_first_isolation_is_unconfirmed_and_counts_as_at_risk_until_the_next_pass_with_data_confirms_it():
    result = classify(
        "tefe",
        RADIUS,
        ["a"],
        [
            evaluated("p1", "2026-01-01", a=CONNECTED),
            evaluated("p2", "2026-02-01", a=ISOLATED),
            evaluated("p3", "2026-03-01", a=NO_DATA),
            evaluated("p4", "2026-04-01", a=ISOLATED),
        ],
    )

    assert [(p.pass_id, p.counts, p.unconfirmed) for p in result.passes] == [
        ("p1", StatusCounts(connected=1), ()),
        ("p2", StatusCounts(at_risk=1), ("a",)),
        ("p3", StatusCounts(no_data=1), ()),
        ("p4", StatusCounts(isolated=1), ()),
    ]


def test_an_isolation_on_the_first_pass_with_data_is_unconfirmed():
    result = classify(
        "tefe", RADIUS, ["a"], [evaluated("p1", "2026-01-01", a=ISOLATED), evaluated("p2", "2026-02-01", a=AT_RISK)]
    )

    assert result.passes[0].unconfirmed == ("a",)


def test_passes_are_judged_oldest_first_whatever_order_they_come_in():
    result = classify(
        "tefe",
        RADIUS,
        ["a"],
        [evaluated("late", "2026-02-01", a=ISOLATED), evaluated("early", "2026-01-01", a=CONNECTED)],
    )

    assert [p.pass_id for p in result.passes] == ["early", "late"]
    assert result.passes[1].unconfirmed == ("a",)


# --- what the maps add to a community the radar never saw near water ---------------------------------------------


def test_a_community_far_from_seen_water_with_a_waterway_mapped_within_the_radius_is_unresolved_unseen_channel():
    result = classify(
        "tefe", RADIUS, ["a"], [evaluated("p1", "2026-01-01", a=FAR)], [CommunityAccess("a", mapped_water_m=RADIUS)]
    )

    assert result.classes == {"a": CommunityClass.UNRESOLVED}
    assert result.reasons == {"a": UnresolvedReason.UNSEEN_CHANNEL}


def test_a_waterway_mapped_beyond_the_radius_leaves_it_inland():
    access = [CommunityAccess("a", mapped_water_m=RADIUS + 1)]

    assert classes_of(evaluated("p1", "2026-01-01", a=FAR), access=access) == {"a": CommunityClass.INLAND}


def test_a_mapped_waterway_does_not_change_a_community_the_radar_saw_near_water():
    access = [CommunityAccess("a", mapped_water_m=10)]

    assert classes_of(evaluated("p1", "2026-01-01", a=CONNECTED), access=access) == {"a": CommunityClass.MONITORED}


def test_a_community_far_from_water_linked_by_land_to_the_hub_is_road_even_with_a_waterway_mapped_nearby():
    access = [CommunityAccess("a", mapped_water_m=10, land_links=links("b", HUB))]

    assert classes_of(evaluated("p1", "2026-01-01", a=FAR, b=CONNECTED), ids=("a", "b"), access=access) == {
        "a": CommunityClass.ROAD,
        "b": CommunityClass.MONITORED,
    }


def test_a_community_far_from_water_linked_by_land_to_monitored_ones_depends_on_them_nearest_first():
    access = [CommunityAccess("a", land_links=links("far", "c", "b", "c"))]

    result = classify(
        "tefe",
        RADIUS,
        ["a", "b", "c", "far"],
        [evaluated("p1", "2026-01-01", a=FAR, b=CONNECTED, c=AT_RISK, far=FAR)],
        access,
    )

    assert result.classes["a"] == CommunityClass.DEPENDENT
    assert result.anchors == {"a": ("c", "b")}


def test_a_waterway_mapped_nearby_comes_before_a_land_link_to_a_monitored_community():
    access = [CommunityAccess("a", mapped_water_m=RADIUS, land_links=links("b"))]

    result = classify("tefe", RADIUS, ["a", "b"], [evaluated("p1", "2026-01-01", a=FAR, b=CONNECTED)], access)

    assert result.classes["a"] == CommunityClass.UNRESOLVED
    assert result.anchors == {}


def test_a_land_link_only_to_communities_that_are_not_monitored_leaves_it_inland():
    access = [CommunityAccess("a", land_links=links("b", "c", "unknown"))]

    assert classes_of(evaluated("p1", "2026-01-01", a=FAR, b=FAR, c=NO_DATA), ids=("a", "b", "c"), access=access) == {
        "a": CommunityClass.INLAND,
        "b": CommunityClass.INLAND,
        "c": CommunityClass.NO_DATA,
    }


def test_land_links_do_not_change_a_community_without_data():
    access = [CommunityAccess("a", land_links=links(HUB))]

    assert classes_of(evaluated("p1", "2026-01-01", a=NO_DATA), access=access) == {"a": CommunityClass.NO_DATA}


def test_a_dependent_takes_the_best_status_of_its_anchors_and_is_isolated_only_when_all_of_them_are():
    access = [CommunityAccess("d", land_links=links("b", "c"))]

    result = classify(
        "tefe",
        RADIUS,
        ["b", "c", "d"],
        [
            evaluated("p1", "2026-01-01", b=CONNECTED, c=ISOLATED, d=FAR),
            evaluated("p2", "2026-02-01", b=ISOLATED, c=AT_RISK, d=FAR),
            evaluated("p3", "2026-03-01", b=ISOLATED, c=NO_DATA, d=FAR),
            evaluated("p4", "2026-04-01", b=ISOLATED, c=ISOLATED, d=FAR),
            evaluated("p5", "2026-05-01", b=ISOLATED, c=ISOLATED, d=NO_DATA),
        ],
        access,
    )

    assert [p.dependents for p in result.passes] == [
        {"d": RouteStatus.CONNECTED},
        {"d": RouteStatus.AT_RISK},
        {"d": RouteStatus.NO_DATA},
        {"d": RouteStatus.ISOLATED},
        {"d": RouteStatus.ISOLATED},
    ]


def test_dependents_count_with_the_monitored_and_their_first_isolation_awaits_confirmation():
    access = [CommunityAccess("d", land_links=links("b"))]

    result = classify(
        "tefe",
        RADIUS,
        ["b", "d"],
        [
            evaluated("p1", "2026-01-01", b=CONNECTED, d=FAR),
            evaluated("p2", "2026-02-01", b=ISOLATED, d=FAR),
            evaluated("p3", "2026-03-01", b=ISOLATED, d=FAR),
        ],
        access,
    )

    assert [(p.counts, p.unconfirmed) for p in result.passes] == [
        (StatusCounts(connected=2), ()),
        (StatusCounts(at_risk=2), ("b", "d")),
        (StatusCounts(isolated=2), ()),
    ]
