import pytest

from area_data.text import (
    address_places,
    display_name,
    distinctive,
    fold,
    is_landscape,
    is_proper_name,
    name_suffix_place,
    place_core,
    school_core,
    similarity,
)


def test_fold_removes_accents_case_and_punctuation():
    assert fold("  São José do Içá-Mirim ") == "SAO JOSE DO ICA MIRIM"


@pytest.mark.parametrize(
    ("name", "core"),
    [
        ("Comunidade São José do Lago", "SAO JOSE LAGO"),
        ("Agrovila Flora Agrícola", "FLORA AGRICOLA"),
        ("ALDEIA INDIGENA NOVA MACEDONIA", "NOVA MACEDONIA"),
        # Left with only a common word, the place word stays
        ("Vila Nova", "VILA NOVA"),
    ],
)
def test_place_core_keeps_the_distinctive_words(name, core):
    assert place_core(name) == core


def test_school_core_drops_the_words_every_school_has():
    assert school_core("ESCOLA MUN RURAL INDIGENA MONTE SIAO") == "MONTE SIAO"


def test_similarity_accepts_the_name_plus_a_qualifier():
    assert similarity("ALENCAR", "VILA ALENCAR") == 1.0
    assert similarity("BOARA", "BOARA CIMA") == 1.0


def test_similarity_rejects_a_more_specific_name():
    assert similarity("SAO JOSE CUIUCUIU", "SAO JOSE") == 0.0
    assert similarity("SAO SEBASTIAO BAU", "SAO SEBASTIAO") == 0.0


def test_similarity_does_not_widen_a_devotion_to_any_longer_name():
    assert similarity("SAO SEBASTIAO", "SAO SEBASTIAO TURE") < 0.85


def test_similarity_absorbs_spelling():
    assert similarity("GENIPAUA", "SENIPAUA") >= 0.85
    assert similarity("SAO JORGE", "SAO JOSE") < 0.85


def test_similarity_of_empty_names_is_zero():
    assert similarity("", "TEFE") == 0.0


def test_distinctive_needs_a_word_other_than_saints_and_common_words():
    assert distinctive("SAO FRANCISCO BAUANA")
    assert not distinctive("SAO SEBASTIAO")
    assert not distinctive("NOSSA SENHORA FATIMA")


@pytest.mark.parametrize(
    ("fields", "places"),
    [
        (("AREA RURAL - COMUNIDADE IGARAPE - ACU",), ["IGARAPE ACU", "ACU"]),
        (("COMUNIDADE NOVA SIAO / MIRINI",), ["NOVA SIAO MIRINI", "NOVA SIAO", "MIRINI"]),
        (("COMUNIDADE MAGUARI - RIO SOLIMOES",), ["MAGUARI"]),
        (("COMINIDADE MONTE HOREBE - RIO BAUANA",), ["MONTE HOREBE"]),
        (("RUA JOAO DOS SANTOS",), []),
        (("AREA RURAL",), []),
    ],
)
def test_address_places_finds_the_community_and_leaves_out_rivers_and_streets(fields, places):
    assert address_places(*fields) == places


def test_name_suffix_place_is_the_community_after_the_dash():
    assert name_suffix_place("ESCOLA MUN RURAL BOM JESUS-BACURI") == "BACURI"
    assert name_suffix_place("ESCOLA MUN RURAL X - COSTA DE TEFE") == ""
    assert name_suffix_place("ESCOLA MUNICIPAL SAO TOME") == ""


def test_is_landscape():
    assert is_landscape("RIO SOLIMOES")
    assert is_landscape("IGARAPE")
    assert not is_landscape("IGARAPE ACU")


@pytest.mark.parametrize(
    ("locality", "name"),
    [
        ("COMUNIDADE RIBEIRINHA SAO JOAO DO COPEA", "São João do Copea"),
        ("COMUNIDADE DO PIRANHAL", "Piranhal"),
        ("COMUNIDADE INDIGENA SAO JOAO DO COPEA", "Comunidade Indígena São João do Copea"),
        ("ALDEIA INDIGENA NOVA MACEDONIA", "Aldeia Indígena Nova Macedônia"),
        ("VILA DE NOGUEIRA", "Vila de Nogueira"),
    ],
)
def test_display_name_turns_a_census_locality_into_a_place_name(locality, name):
    assert display_name(locality) == name


@pytest.mark.parametrize(
    ("locality", "proper"),
    [
        ("JUTICA", True),
        ("RAMAL DO PAVAO", True),
        ("RIO TEFE", False),
        ("RUA IRMAO FALCO", False),
        ("SITIO URUCUI", False),
        ("BAIRRO SANTA LUZIA", False),
        ("", False),
    ],
)
def test_is_proper_name(locality, proper):
    assert is_proper_name(locality) is proper
