from factories import AREA, community, dwellings, school, school_point

from area_data.audit import AuditParams, audit
from area_data.model import Address
from area_data.schools import is_mediated_aggregate, locate, school_points, schooling


def located(the_school, points=(), houses=(), communities=()):
    result = audit(AREA, list(communities), list(houses), AuditParams())
    return locate(the_school, list(points), result.settlements, result.checks)


def test_placed_at_the_census_school_point_of_the_community_its_address_names():
    points = [
        school_point(0.05, 0.05, "COMUNIDADE BACURI", "ESCOLA MUNICIPAL BOM JESUS"),
        school_point(0.07, 0.07, "COMUNIDADE BACURI", "OUTRA ESCOLA"),
        school_point(0.09, 0.09, "JUTICA", "ESCOLA MUNICIPAL BOM JESUS"),
    ]
    result = located(school("ESCOLA MUN RURAL BOM JESUS-BACURI", "AREA RURAL - COMUNIDADE BACURI"), points)
    assert (result.lon, result.lat, result.method) == (0.05, 0.05, "cnefe_school")


def test_a_census_point_of_another_municipality_is_not_used():
    points = [school_point(0.05, 0.05, "BACURI", "ESCOLA BACURI", municipality="2")]
    assert not located(school("ESCOLA X", "COMUNIDADE BACURI"), points).located


def test_a_locality_that_only_names_a_river_is_not_a_community():
    points = [school_point(0.05, 0.05, "RIO SOLIMOES", "ESCOLA MUNICIPAL MAGUARI")]
    assert located(school("ESC MUN X", "COMUNIDADE MAGUARI - RIO SOLIMOES"), points).method == "unlocated"


def test_a_devotion_stands_for_a_longer_locality_when_the_school_name_carries_it():
    points = [school_point(0.05, 0.05, "NOSSA SENHORA DO PERPETUO SOCORRO", "ESCOLA")]
    socorro = school("ESCOLA MUN RURAL NOSSA SRA DO PERPETUO SOCORRO - COSTA DE TEFE", "COMUNIDADE SOCORRO")
    assert located(socorro, points).located
    assert not located(school("ESCOLA MUN RURAL SAMUEL FRITZ", "COMUNIDADE SOCORRO"), points).located


def test_placed_by_its_name_when_the_address_is_a_street():
    points = [school_point(0.01, 0.01, "CENTRO", "ESCOLA EST AMELIA LIMA")]
    result = located(school("ESCOLA ESTADUAL AMELIA LIMA", "RUA JOAO DOS SANTOS", rural=False), points)
    assert result.method == "cnefe_school"


def test_a_saint_name_does_not_override_the_community_of_the_address():
    points = [school_point(0.01, 0.01, "OUTRA", "ESCOLA MUNICIPAL SAO SEBASTIAO")]
    assert not located(school("ESC MUN SAO SEBASTIAO", "COMUNIDADE REPARTIMENTO - RIO CORACY"), points).located


def test_placed_at_the_settlement_when_the_census_has_no_school_point_there():
    houses = dwellings(0.06, 0.06, "COMUNIDADE TUCUMA", 8)
    result = located(school("ESCOLA MUN RURAL BOM JESUS - TUCUMA", "AREA RURAL"), houses=houses)
    assert result.method == "settlement"
    assert abs(result.lon - 0.06) < 0.001


def test_placed_at_the_only_community_named_like_the_school_when_the_address_names_none():
    houses = dwellings(0.06, 0.06, "RUA IRMAO FALCO", 8)
    communities = [community("Agrovila Flora Agrícola", 0.0601, 0.06)]
    result = located(school("ESCOLA MUN RURAL FLORA AGRICOLA", "AREA RURAL"), houses=houses, communities=communities)
    assert result.method == "community"


def test_the_states_municipality_wide_schools_are_not_placed():
    aggregate = school("CENTRO RURAL DE ENSINO COM MEDIACAO TECNOLOGICA DE TEFE", "COMUNIDADE SANTO ISIDORO")
    aggregate = aggregate.__class__(**{**aggregate.__dict__, "state_run": True})
    assert is_mediated_aggregate(aggregate)
    points = [school_point(0.05, 0.05, "SANTO ISIDORO", "ESCOLA")]
    assert located(aggregate, points).method == "unlocated"


def test_school_points_leave_out_the_teachers_houses():
    points = [
        school_point(0, 0, "X", "CASA DOS PROFESSORES"),
        school_point(0, 0, "X", "ESCOLA PROFESSOR JOAO"),
        Address("1", "X", "1", 0, 0),
    ]
    assert [p.establishment for p in school_points(points)] == ["ESCOLA PROFESSOR JOAO"]


def test_schooling_tells_which_stages_each_community_has_nearby():
    houses = dwellings(0.05, 0.05, "BACURI", 10) + dwellings(0.08, 0.05, "JUTICA", 10)
    communities = [community("Bacuri", 0.05, 0.05), community("Jutica", 0.08, 0.05)]
    result = audit(AREA, communities, houses, AuditParams())
    primary = school("ESCOLA BACURI", "COMUNIDADE BACURI", primary=30, lower_secondary=0)
    closed = school("ESCOLA JUTICA", "COMUNIDADE JUTICA", primary=30, active=False)
    points = [school_point(0.0505, 0.05, "BACURI", "ESCOLA BACURI"), school_point(0.08, 0.05, "JUTICA", "ESCOLA")]
    schools = [locate(s, points, result.settlements, result.checks) for s in (primary, closed)]

    bacuri, jutica = schooling(result.checks, schools, local_m=1_000)

    assert bacuri.stage("primary").local
    assert not jutica.stage("primary").local
    assert jutica.stage("primary").school.school.name == "ESCOLA BACURI"
    assert 3_000 < jutica.stage("primary").distance_m < 3_500
    assert bacuri.stage("lower_secondary").school is None
