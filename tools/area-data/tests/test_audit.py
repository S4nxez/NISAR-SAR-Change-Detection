from factories import AREA, community, dwellings

from area_data.audit import AuditParams, audit, check_community, settlements_from
from area_data.model import Address

PARAMS = AuditParams()


def test_settlements_group_close_houses_and_name_them_by_their_most_common_locality():
    houses = dwellings(0.05, 0.05, "BACURI", 5) + dwellings(0.0509, 0.05, "SAO BENEDITO", 2)
    coarse = Address("1", "BACURI", "1", 0.2, 0.2, precision=6)
    settlements = settlements_from(houses + [coarse], PARAMS)
    assert len(settlements) == 1
    assert settlements[0].dwellings == 7
    assert settlements[0].localities == ("BACURI", "SAO BENEDITO")


def verdict(name, lon, lat, houses):
    return check_community(community(name, lon, lat), settlements_from(houses, PARAMS), PARAMS)


def test_confirmed_when_its_name_is_on_houses_nearby():
    check = verdict("Bacuri", 0.05, 0.05, dwellings(0.051, 0.05, "COMUNIDADE BACURI", 10))
    assert check.verdict == "confirmed"
    assert check.dwellings == 10
    assert 100 < check.offset_m < 300


def test_confirmed_by_a_couple_of_isolated_houses_with_its_name():
    check = verdict("Mutum", 0.05, 0.05, dwellings(0.0504, 0.05, "MUTUM", 2))
    assert check.verdict == "confirmed"


def test_misplaced_when_its_name_is_only_further_away():
    check = verdict("Boara", 0.05, 0.05, dwellings(0.06, 0.05, "BOARA", 20))
    assert check.verdict == "misplaced"
    assert check.location == (check.settlement.lon, check.settlement.lat)


def test_ambiguous_when_another_settlement_is_where_the_point_is():
    houses = dwellings(0.06, 0.05, "BOARA", 20) + dwellings(0.0502, 0.05, "JUTICA", 10)
    check = verdict("Boara", 0.05, 0.05, houses)
    assert check.verdict == "ambiguous"
    assert check.location == (0.05, 0.05)
    assert check.dwellings is None


def test_other_name_when_houses_nearby_carry_another_name():
    check = verdict("Canaman", 0.05, 0.05, dwellings(0.0502, 0.05, "NOVA JERUSALEM", 10))
    assert check.verdict == "other_name"


def test_isolated_houses_of_another_name_do_not_stand_for_the_community():
    check = verdict("Canaman", 0.05, 0.05, dwellings(0.0502, 0.05, "SITIO X", 2))
    assert check.verdict == "not_found"


def test_not_found_with_no_houses_around():
    check = verdict("Promessa", 0.05, 0.05, dwellings(0.09, 0.05, "OUTRA", 10))
    assert check.verdict == "not_found"
    assert check.location == (0.05, 0.05)


def test_audit_reports_duplicates_and_settlements_missing_from_the_file():
    communities = [
        community("Fonte da Luz", 0.05, 0.05, "a"),
        community("Fonte de Luz", 0.0505, 0.05, "b"),
    ]
    houses = (
        dwellings(0.0502, 0.05, "FONTE DE LUZ", 12)
        + dwellings(0.08, 0.08, "JURUPARI", 22)  # missing from the file
        + dwellings(0.10, 0.10, "TUIUCA", 5)  # missing but small
        + dwellings(0.001, 0.0, "CENTRO", 50)  # the hub town
        + dwellings(0.5, 0.5, "FORA", 30)  # outside the area
    )
    result = audit(AREA, communities, houses, PARAMS)
    assert [c.duplicate_of for c in result.checks] == [("b",), ("a",)]
    assert [s.name for s in result.unlisted] == ["JURUPARI"]
    assert result.counts()["confirmed"] == 2
