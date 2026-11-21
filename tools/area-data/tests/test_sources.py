from area_data.model import Circle
from area_data.sources import (
    CNEFE_URL,
    cnefe_file_url,
    links,
    municipalities_in,
    open_buildings_tiles,
    parse_cnefe,
    parse_inep,
    parse_open_buildings,
)

CNEFE_HEADER = "COD_MUNICIPIO;DSC_LOCALIDADE;LATITUDE;LONGITUDE;NV_GEO_COORD;COD_ESPECIE;DSC_ESTABELECIMENTO"
INEP_HEADER = (
    "CO_MUNICIPIO;NO_ENTIDADE;CO_ENTIDADE;TP_DEPENDENCIA;TP_LOCALIZACAO;TP_LOCALIZACAO_DIFERENCIADA;DS_ENDERECO;"
    "DS_COMPLEMENTO;TP_SITUACAO_FUNCIONAMENTO;QT_MAT_INF;QT_MAT_FUND_AI;QT_MAT_FUND_AF;QT_MAT_MED;QT_TRANSP_PUBLICO"
)


def test_parse_cnefe_keeps_the_addresses_in_the_circle():
    lines = [
        CNEFE_HEADER,
        "1304203;BACURI;-0.001;0.001;1;1;",
        "1304203;LONGE;-1.0;1.0;1;1;",
        "1304203;SEM COORDENADA;;;6;1;",
        "1304203;BACURI;-0.001;0.002;3;4;ESCOLA MUN BOM JESUS",
    ]
    addresses = list(parse_cnefe(lines, Circle(0, 0, 5_000)))
    assert [(a.locality, a.kind, a.precision) for a in addresses] == [("BACURI", "1", 1), ("BACURI", "4", 3)]
    assert addresses[1].establishment == "ESCOLA MUN BOM JESUS"
    assert addresses[0].is_dwelling and not addresses[1].is_dwelling


def test_parse_inep_reads_stages_transport_and_kind_for_the_given_municipalities():
    lines = [
        INEP_HEADER,
        "1304203;ESCOLA MUN RURAL BOM JESUS-BACURI;13000001;3;2;0;AREA RURAL - COMUNIDADE BACURI;LAGO DE TEFE;"
        "1;47;64;60;0;199",
        "1304203;CENTRO DE EDUCACAO INDIGENA TEFE;13000002;2;2;2;COMUNIDADE NOVA ESPERANCA;;1;;;;119;8",
        "1304203;ESCOLA PARALISADA;13000003;3;2;;RIO TEFE;;2;;;;;",
        "9999999;OUTRO MUNICIPIO;13000004;3;1;0;RUA;;1;1;1;1;1;1",
    ]
    schools = list(parse_inep(lines, {"1304203"}))
    assert [s.code for s in schools] == ["13000001", "13000002", "13000003"]
    bacuri, indigenous, paused = schools
    assert bacuri.address == "AREA RURAL - COMUNIDADE BACURI - LAGO DE TEFE"
    assert (bacuri.infant, bacuri.primary, bacuri.lower_secondary, bacuri.upper_secondary) == (47, 64, 60, 0)
    assert bacuri.public_transport == 199 and bacuri.rural and bacuri.active and not bacuri.state_run
    assert indigenous.indigenous and indigenous.state_run and indigenous.upper_secondary == 119
    assert not paused.active and paused.primary == 0


def test_municipalities_in_keeps_those_touching_the_circle():
    def feature(code, lon0):
        ring = [[lon0, -0.1], [lon0 + 0.2, -0.1], [lon0 + 0.2, 0.1], [lon0, 0.1], [lon0, -0.1]]
        return {"properties": {"codarea": code}, "geometry": {"type": "Polygon", "coordinates": [ring]}}

    mesh = {"features": [feature("2", -0.1), feature("1", 0.05), feature("3", 5.0)]}
    assert municipalities_in(mesh, Circle(0, 0, 10_000)) == ["1", "2"]


def test_links_lists_the_entries_of_a_directory_page():
    html = '<a href="?C=N;O=D">Name</a><a href="/up/">Parent</a><a href="13_AM/">13_AM/</a><a href="12_AC/">x</a>'
    assert links(html) == ["13_AM/", "12_AC/"]


class FakeDownloads:
    def __init__(self, pages):
        self.pages = pages

    def text(self, url):
        return self.pages[url]


def test_cnefe_file_url_finds_the_state_folder_and_the_municipality_zip():
    downloads = FakeDownloads(
        {
            CNEFE_URL: '<a href="12_AC/">12_AC/</a><a href="13_AM/">13_AM/</a>',
            CNEFE_URL + "13_AM/": '<a href="1300029_ALVARAES.zip">a</a><a href="1304203_TEFE.zip">t</a>',
        }
    )
    assert cnefe_file_url(downloads, "1304203") == CNEFE_URL + "13_AM/1304203_TEFE.zip"


def test_parse_open_buildings_keeps_the_confident_buildings_in_the_circle():
    lines = [
        "latitude,longitude,area_in_meters,confidence,geometry,full_plus_code",
        '-0.001,0.001,40.5,0.81,"POLYGON(...)",X',
        '-0.001,0.002,12.0,0.66,"POLYGON(...)",X',
        '-1.0,1.0,40.0,0.9,"POLYGON(...)",X',
    ]
    buildings = list(parse_open_buildings(lines, Circle(0, 0, 5_000), min_confidence=0.7))
    assert [(b.area_m2, b.confidence) for b in buildings] == [(40.5, 0.81)]


def test_open_buildings_tiles_are_those_touching_the_circle():
    def tile(url, lon0):
        ring = [[lon0, -1], [lon0 + 2, -1], [lon0 + 2, 1], [lon0, 1], [lon0, -1]]
        return {"properties": {"tile_url": url}, "geometry": {"type": "Polygon", "coordinates": [ring]}}

    index = {"features": [tile("near", -1), tile("far", 10)]}
    assert open_buildings_tiles(index, Circle(0, 0, 10_000)) == ["near"]


def test_parse_cnefe_marks_addresses_on_town_blocks_as_urban():
    lines = [CNEFE_HEADER + ";NUM_QUADRA", "1;CENTRO;0;0;1;1;;12", "1;BACURI;0;0;1;1;;0"]
    assert [a.urban for a in parse_cnefe(lines, Circle(0, 0, 1_000))] == [True, False]
