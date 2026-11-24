"""Comparing place names written by different people (OpenStreetMap mappers, census enumerators, school clerks)."""

import re
import unicodedata
from difflib import SequenceMatcher

# Words that say what kind of place it is, not which one
_PLACE_WORDS = {
    "AREA",
    "RURAL",
    "ZONA",
    "COMUNIDADE",
    "COMUNIDADES",
    "COMINIDADE",  # typos found in the school census
    "COMUNIADE",
    "COM",
    "COMUN",
    "RIBEIRINHA",
    "VILA",
    "BAIRRO",
    "AGROVILA",
    "ALDEIA",
    "INDIGENA",
    "SITIO",
    "LOCALIDADE",
}
_ARTICLES = {"DE", "DO", "DA", "DOS", "DAS", "E"}
# Words of school names that every school shares
_SCHOOL_WORDS = {
    "ESCOLA",
    "ESC",
    "MUNICIPAL",
    "MUN",
    "ESTADUAL",
    "EST",
    "RURAL",
    "INDIGENA",
    "CRECHE",
    "CENTRO",
    "EDUCACIONAL",
    "EDUCACAO",
    "ENSINO",
    "EMEF",
    "EMEI",
    "CMEI",
    "ANEXO",
}
# Features of the landscape that complete an address but are not the community (LAGO DE TEFE, RIO SOLIMOES). Not
# IGARAPE: many communities are named after their creek (Igarapé Açu)
_LANDSCAPE_WORDS = ("LAGO", "RIO", "PARANA", "COSTA", "ESTRADA", "RAMAL", "MARGEM", "S N", "SN")
# Town streets: an urban school's address names its street, not a community
_STREET_WORDS = ("RUA", "AVENIDA", "AV", "TRAVESSA", "TV", "BECO", "PRACA", "ALAMEDA")


def fold(text: str) -> str:
    """Upper case, no accents, letters, digits and single spaces only."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", ascii_text.upper()).split())


# Words too common to tell a place on their own: "Vila Nova" keeps its "VILA"
_GENERIC_WORDS = {"NOVA", "NOVO", "BOA", "BOM", "SAO", "SANTA", "SANTO", "VISTA", "ALEGRE", "GRANDE", "PORTO", "BOCA"}
# Saints and devotions: dozens of communities and schools share them, so a name made only of them ("SAO SEBASTIAO",
# "NOSSA SENHORA FATIMA") tells no place apart from its namesakes
_DEVOTION_WORDS = {
    "SAO", "SANTA", "SANTO", "SANTOS", "NOSSA", "SENHORA", "SRA", "N", "DIVINO", "ESPIRITO", "BOM", "JESUS", "CRISTO",
    "REI", "JOSE", "JOAO", "PEDRO", "PAULO", "FRANCISCO", "SEBASTIAO", "RAIMUNDO", "JORGE", "LUIZ", "LUIS", "MARIA",
    "LUZIA", "ROSA", "TEREZA", "TERESA", "ANA", "ANTONIO", "BENEDITO", "JOAQUIM", "MIGUEL", "LAZARO", "TOME", "TOMAS",
    "FATIMA", "APARECIDA", "NAZARE", "CONCEICAO", "GRACAS", "PERPETUO", "SOCORRO", "AUXILIADORA", "ROSARIO",
}  # fmt: skip


def distinctive(core: str) -> bool:
    """Whether a name core has a word that tells the place apart ("SAO FRANCISCO BAUANA" yes, "SAO SEBASTIAO" no)."""
    return any(len(w) > 3 and w not in _GENERIC_WORDS and w not in _DEVOTION_WORDS for w in core.split())


def place_core(name: str) -> str:
    """The distinctive part of a place name: "Comunidade São José do Lago" -> "SAO JOSE LAGO". A name left with only
    a common word keeps its place words ("Vila Nova" -> "VILA NOVA")."""
    folded = [w for w in fold(name).split() if w not in _ARTICLES]
    words = [w for w in folded if w not in _PLACE_WORDS]
    if len(words) == 1 and words[0] in _GENERIC_WORDS:
        return " ".join(folded)
    return " ".join(words)


def school_core(name: str) -> str:
    words = [w for w in fold(name).split() if w not in _SCHOOL_WORDS and w not in _ARTICLES]
    return " ".join(words)


def similarity(name: str, other: str) -> float:
    """How well `other` stands for the place called `name`, both name cores: 1.0 for the same name, and for `other`
    being `name` plus a qualifier ("ALENCAR" in "VILA ALENCAR"). Not the other way round: a more specific name is
    another place ("SAO JOSE CUIUCUIU" is not any "SAO JOSE"). Otherwise the share of letters in common, which
    absorbs spelling ("GENIPAUA", "SENIPAUA"). Empty names never match."""
    if not name or not other:
        return 0.0
    if name == other:
        return 1.0
    words, other_words = name.split(), other.split()
    if distinctive(name) and contains_run(other_words, words):
        return 1.0
    if contains_run(words, other_words):
        return 0.0  # `name` is `other` plus a qualifier: a more specific place
    return SequenceMatcher(None, name, other).ratio()


def spelling_similarity(a: str, b: str) -> float:
    """Share of letters two names have in common, either way round: for school names, where neither is the
    reference ("BOM JESUS BACURI" and "BOM JESUS" are close)."""
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def contains_run(words: list[str], run: list[str]) -> bool:
    """Whether `run` appears, word for word and in order, inside `words`."""
    return any(words[i : i + len(run)] == run for i in range(len(words) - len(run) + 1))


def address_places(*fields: str) -> list[str]:
    """Candidate community names, as cores, in the free-text address fields of a school ("AREA RURAL - COMUNIDADE
    IGARAPE - ACU" -> "IGARAPE ACU", "ACU"; "COMUNIDADE NOVA SIAO / MIRINI" -> "NOVA SIAO", "MIRINI"). Each whole
    field comes before its parts; landscape features ("LAGO DE TEFE", "RIO SOLIMOES") are left out."""
    places: list[str] = []
    for text in fields:
        cores = [place_core(p) for p in re.split(r"[-/,;()]", _fold_keeping_separators(text))]
        # A bare "IGARAPE" is no place, but it is part of the name it is written apart from ("IGARAPE - ACU")
        joinable = [c for c in cores if c and (c == "IGARAPE" or not is_landscape(c))]
        named = [c for c in joinable if not is_landscape(c)]
        whole = " ".join(joinable) if len(joinable) == 2 else ""
        for candidate in [whole, *named]:
            if candidate and candidate not in places:
                places.append(candidate)
    return places


def name_suffix_place(school_name: str) -> str:
    """The community a school name ends with after a dash ("ESCOLA MUN RURAL BOM JESUS-BACURI" -> "BACURI"), or ""."""
    parts = re.split(r"-", _fold_keeping_separators(school_name))
    if len(parts) < 2:
        return ""
    core = place_core(parts[-1])
    return "" if is_landscape(core) else core


def is_landscape(core: str) -> bool:
    """Whether a name core names a river, lake or road rather than a community ("RIO SOLIMOES", "LAGO TEFE")."""
    words = (*_LANDSCAPE_WORDS, *_STREET_WORDS)
    return core.startswith(tuple(w + " " for w in words)) or core in (*words, "IGARAPE")


def _fold_keeping_separators(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^A-Z0-9\-/,;()]+", " ", ascii_text.upper()).split())


# Leading words of census locality names that say what the place is, not what it is called
_CENSUS_PREFIXES = ("COMUNIDADE RIBEIRINHA ", "COMUNIDADE ", "COMUNIADE ", "COMINIDADE ", "LOCALIDADE ", "COM ")
_LOWER_WORDS = {"DE", "DO", "DA", "DOS", "DAS", "E"}
# The census writes names without accents; these are the accented words common in the area's place names
_ACCENTED = {
    "SAO": "São", "JOAO": "João", "JOSE": "José", "SEBASTIAO": "Sebastião", "CONCEICAO": "Conceição",
    "INDIGENA": "Indígena", "ESPERANCA": "Esperança", "JERUSALEM": "Jerusalém", "SIAO": "Sião", "UNIAO": "União",
    "MISSAO": "Missão", "MISSOES": "Missões", "PAVAO": "Pavão", "CAIAMBE": "Caiambé", "TEFE": "Tefé",
    "ALVARAES": "Alvarães", "MACEDONIA": "Macedônia", "CAUACU": "Cauaçu", "ACU": "Açu", "IGARAPE": "Igarapé",
    "PARANA": "Paraná", "GLORIA": "Glória", "ALIANCA": "Aliança", "PRAINHA": "Prainha", "TUIUCA": "Tuiuca",
    "MAMIRAUA": "Mamirauá", "FATIMA": "Fátima", "NAZARE": "Nazaré", "JESUS": "Jesus", "AGRICOLA": "Agrícola",
    "CATUA": "Catuá", "JUTICA": "Jutica", "ICE": "Içé", "GENIPAUA": "Genipaúa", "PE": "Pé", "PAI": "Pai",
}  # fmt: skip


def display_name(census_locality: str) -> str:
    """A census locality as a place name: "COMUNIDADE RIBEIRINHA SAO JOAO DO COPEA" -> "São João do Copea"."""

    name = fold(census_locality)
    for prefix in _CENSUS_PREFIXES:
        # "Comunidade Indígena" is the name's own first words
        if name.startswith(prefix) and len(name) > len(prefix) and not name.startswith(prefix + "INDIGENA"):
            name = name[len(prefix) :]
            break
    words = name.split()
    while len(words) > 1 and words[0] in _LOWER_WORDS:
        words = words[1:]  # "COMUNIDADE DO PIRANHAL" -> "Piranhal"
    return " ".join(
        w.lower() if i > 0 and w in _LOWER_WORDS else _ACCENTED.get(w, w.capitalize()) for i, w in enumerate(words)
    )


def is_proper_name(census_locality: str) -> bool:
    """Whether a census locality names a community, not a river, a street or a single farm ("RIO TEFE", "RUA IRMAO
    FALCO", "SITIO URUCUI"). Roads out of town (ramal, estrada) name the communities along them."""
    core = place_core(census_locality)
    words = core.split()
    if not words or fold(census_locality).startswith(("SITIO ", "FAZENDA ", "BAIRRO ")):
        return False
    road = words[0] in ("RAMAL", "ESTRADA") and len(words) > 1
    return road or not is_landscape(core)
