from factories import AREA, community, dwellings

from area_data.audit import AuditParams, audit
from area_data.model import Building, Community
from area_data.rebuild import ID_PREFIX, RebuildParams, assign_ids, rebuild

PARAMS = RebuildParams()


def buildings(lon: float, lat: float, count: int) -> list[Building]:
    return [Building(lon + i * 0.0002, lat, 40.0, 0.8) for i in range(count)]


def run(communities, houses, satellite=(), osm=None, current=None):
    result = audit(AREA, communities, houses, AuditParams())
    return rebuild(AREA, result.checks, result.settlements, list(satellite), PARAMS, osm, current)


def by_name(result, name):
    return next(c for c in result.communities if c.name == name)


def test_a_community_the_census_confirms_moves_to_its_dwellings_with_high_confidence():
    result = run([community("Bacuri", 0.05, 0.05)], dwellings(0.052, 0.05, "COMUNIDADE BACURI", 12))
    bacuri = by_name(result, "Bacuri")
    assert bacuri.confidence == "high"
    assert bacuri.location_source == "census"
    assert bacuri.dwellings == 12
    assert abs(bacuri.lon - 0.053) < 0.0005
    assert bacuri.osm_ids == ["osm-Bacuri"]


def test_each_locality_of_a_riverbank_string_is_its_own_community():
    # One settlement of contiguous houses, two communities along it
    houses = dwellings(0.05, 0.05, "BOARA DE CIMA", 15) + dwellings(0.0527, 0.05, "BOARAZINHO", 15)
    result = run([community("Boara de Cima", 0.051, 0.05), community("Boarazinho", 0.054, 0.05)], houses)
    assert by_name(result, "Boara de Cima").lon < by_name(result, "Boarazinho").lon
    assert result.dropped == []


def test_a_community_on_houses_of_another_census_name_takes_that_name():
    result = run([community("Mirini", 0.05, 0.05)], dwellings(0.0505, 0.05, "NOVA SIAO", 20))
    renamed = result.communities[0]
    assert renamed.name == "Nova Sião"
    assert renamed.other_names == ["Mirini"]
    assert renamed.confidence == "medium"


def test_a_few_houses_of_another_name_do_not_rename_it():
    result = run([community("Julia", 0.05, 0.05)], dwellings(0.0503, 0.05, "COMUNIDADE NOVO ISRAEL", 4))
    assert result.communities[0].name == "Julia"
    assert result.communities[0].other_names == ["Novo Israel"]


def test_a_river_or_street_is_never_a_name():
    result = run([community("Ipapucu", 0.05, 0.05)], dwellings(0.0503, 0.05, "RIO TEFE", 20))
    assert result.communities[0].name == "Ipapucu"
    assert result.communities[0].other_names == []


def test_two_points_on_the_same_census_locality_are_merged():
    houses = dwellings(0.05, 0.05, "COMUNIDADE FONTE DE LUZ", 17)
    # Both names match the census one: the point closer to its houses stays
    result = run([community("Fonte da Luz", 0.0500, 0.05), community("Fonte de Luz", 0.0514, 0.05)], houses)
    assert len(result.communities) == 1
    kept = result.communities[0]
    assert kept.name == "Fonte de Luz"
    assert kept.osm_ids == ["osm-Fonte de Luz", "osm-Fonte da Luz"]
    assert [(d.community.name, d.reason) for d in result.dropped] == [("Fonte da Luz", "merged")]


def test_a_lone_namesake_house_far_away_does_not_move_a_community_standing_on_houses():
    houses = dwellings(0.05, 0.05, "NOVA ESPERANCA", 30) + dwellings(0.0558, 0.05, "ALDEIA KOKAMA", 1)
    result = run([community("Kokama", 0.0505, 0.05)], houses)
    kokama = by_name(result, "Kokama")
    assert (kokama.lon, kokama.lat) == (0.0505, 0.05)
    assert kokama.location_source == "osm"
    # Its houses are another community's, added from the census
    assert by_name(result, "Nova Esperança").dwellings == 30


def test_a_point_the_census_does_not_show_stays_where_the_satellite_sees_houses():
    result = run([community("Promessa", 0.05, 0.05)], [], satellite=buildings(0.0502, 0.05, 6))
    promessa = by_name(result, "Promessa")
    assert promessa.confidence == "low"
    assert promessa.location_source == "satellite"
    assert promessa.satellite_buildings == 6


def test_a_point_with_no_house_anywhere_is_dropped_as_suspicious():
    result = run([community("Picanço", 0.05, 0.05)], [], satellite=buildings(0.0502, 0.05, 2))
    assert result.communities == []
    (dropped,) = result.dropped
    assert (dropped.reason, dropped.buildings_near) == ("no_evidence", 2)
    assert result.id_map() == [("osm-Picanço", "", "no_evidence")]


def test_census_localities_no_community_stands_for_are_added_unless_named_after_a_river():
    houses = (
        dwellings(0.08, 0.08, "COMUNIDADE JURUPARI", 22)
        + dwellings(0.12, 0.12, "RIO TEFE", 40)
        + dwellings(0.15, 0.15, "TUIUCA", 5)  # too small
        + dwellings(0.001, 0.0, "CENTRO", 50)  # the hub
    )
    result = run([], houses)
    assert [(c.name, c.place, c.confidence) for c in result.communities] == [("Jurupari", "hamlet", "medium")]
    assert [p.locality for p in result.unnamed] == ["RIO TEFE"]


def test_urban_settlements_are_not_added():
    houses = [h.__class__(**{**h.__dict__, "urban": True}) for h in dwellings(0.08, 0.08, "BAIRRO NOVO", 30)]
    assert run([], houses).communities == []


def test_ids_are_geohashes_of_the_first_position():
    result = run([community("Bacuri", 0.05, 0.05)], dwellings(0.052, 0.05, "BACURI", 12))
    assert result.communities[0].id.startswith(ID_PREFIX)
    assert len(result.communities[0].id) == len(ID_PREFIX) + 8


def test_a_rebuild_keeps_the_ids_of_the_current_file_even_when_a_community_moves():
    current = [
        {"id": "geo-aaaaaaaa", "name": "Bacuri", "lon": 0.04, "lat": 0.05, "osm_ids": ["osm-Bacuri"]},
        {"id": "geo-bbbbbbbb", "name": "Jurupari", "lon": 0.0805, "lat": 0.08, "osm_ids": []},
    ]
    houses = dwellings(0.052, 0.05, "BACURI", 12) + dwellings(0.08, 0.08, "JURUPARI", 22)
    result = run([community("Bacuri", 0.05, 0.05)], houses, current=current)
    assert by_name(result, "Bacuri").id == "geo-aaaaaaaa"
    assert by_name(result, "Jurupari").id == "geo-bbbbbbbb"


def test_two_communities_in_the_same_geohash_cell_get_distinct_ids():
    houses = dwellings(0.08, 0.08, "JURUPARI", 22) + dwellings(0.12, 0.12, "SAPIA", 22)
    result = run([], houses)
    first, second = result.communities
    first.id = second.id = ""
    second.lon, second.lat = first.lon, first.lat

    assign_ids(result.communities, [], PARAMS)

    assert second.id == first.id + "-2"


def test_piers_and_population_of_the_osm_places_are_kept():
    osm = [
        {
            "id": "osm-Bacuri",
            "name": "Bacuri",
            "lon": 0.05,
            "lat": 0.05,
            "access": [0.049, 0.05],
            "access_source": "pier",
            "population": 300,
        }
    ]
    result = run(
        [Community("osm-Bacuri", "Bacuri", "hamlet", 0.05, 0.05, has_access=True)],
        dwellings(0.052, 0.05, "BACURI", 12),
        osm=osm,
    )
    bacuri = result.communities[0]
    assert (bacuri.access, bacuri.access_source, bacuri.population) == ([0.049, 0.05], "pier", 300)
