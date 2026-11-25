"""The official sources: where they are published and how their files are read.

- IBGE municipal mesh (API v3): which municipalities the area's circle touches.
- IBGE CNEFE 2022 (Cadastro Nacional de Endereços para Fins Estatísticos): every address the 2022 census visited, with
  the enumerator's GPS point, the locality name and the kind of address (dwelling, school, health...).
- INEP Censo Escolar microdata: every school, its enrolments by stage and how many pupils use public school transport.
  It has no coordinates: schools are placed with the CNEFE (schools.py).
- Google Open Buildings v3: building footprints detected in satellite imagery (CC BY 4.0 / ODbL), in S2 tiles listed
  by an index GeoJSON. Independent physical evidence of houses where the census has none, but it misses many small
  houses under the canopy.
"""

import csv
import gzip
import io
import json
import re
import urllib.request
import zipfile
from collections.abc import Iterable, Iterator
from pathlib import Path

from area_data.geo import in_circle, polygon_meets_circle
from area_data.model import Address, Building, Circle, School

IBGE_MESH_URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?intrarregiao=municipio&qualidade=minima&formato=application/vnd.geo+json"
)
CNEFE_URL = (
    "https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/"
    "Arquivos_CNEFE/CSV/Municipio/"
)
INEP_URL = "https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_{year}.zip"
OPEN_BUILDINGS_TILES_URL = "https://openbuildings-public-dot-gweb-research.uw.r.appspot.com/public/tiles.geojson"
USER_AGENT = "area-data/0.1 (study area checks)"


class Downloads:
    """Files fetched once and kept in a cache folder: the sources are large and do not change."""

    def __init__(self, cache_dir: Path, log=print):
        self.cache_dir = cache_dir
        self.log = log
        # Every file a run read, for its provenance
        self.used: list[Path] = []

    def fetch(self, url: str, name: str) -> Path:
        path = self.cache_dir / name
        if path not in self.used:
            self.used.append(path)
        if path.exists():
            return path
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.log(f"Downloading {url}")
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        partial = path.with_suffix(path.suffix + ".part")
        with urllib.request.urlopen(request, timeout=600) as response, open(partial, "wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
        partial.replace(path)
        return path

    def text(self, url: str) -> str:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read().decode("utf-8", errors="replace")


# --- IBGE municipal mesh ---


def municipalities_in(mesh: dict, circle: Circle) -> list[str]:
    """IBGE codes of the municipalities of a mesh GeoJSON that touch the circle."""
    codes = []
    for feature in mesh["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        if polygon_meets_circle(polygons, circle):
            codes.append(feature["properties"]["codarea"])
    return sorted(codes)


def area_municipalities(downloads: Downloads, circle: Circle) -> list[str]:
    path = downloads.fetch(IBGE_MESH_URL, "ibge_municipalities_br.geojson")
    return municipalities_in(json.loads(path.read_text(encoding="utf-8")), circle)


# --- CNEFE 2022 ---


def links(listing_html: str) -> list[str]:
    return re.findall(r'href="([^"?/][^"]*)"', listing_html)


def cnefe_file_url(downloads: Downloads, municipality: str) -> str:
    """The zip of a municipality, found in the published folders (named like 13_AM/1304203_TEFE.zip)."""
    state_dir = next(d for d in links(downloads.text(CNEFE_URL)) if d.startswith(municipality[:2] + "_"))
    state_url = CNEFE_URL + state_dir
    zip_name = next(f for f in links(downloads.text(state_url)) if f.startswith(municipality + "_"))
    return state_url + zip_name


def parse_cnefe(lines: Iterable[str], circle: Circle, margin_m: float = 0.0) -> Iterator[Address]:
    """The addresses of a CNEFE CSV (semicolon separated) that lie within the circle, plus the margin."""
    for row in csv.DictReader(lines, delimiter=";"):
        try:
            lon, lat = float(row["LONGITUDE"]), float(row["LATITUDE"])
        except (TypeError, ValueError):
            continue
        if not in_circle(circle, lon, lat, margin_m):
            continue
        yield Address(
            municipality=row["COD_MUNICIPIO"],
            locality=(row.get("DSC_LOCALIDADE") or "").strip(),
            kind=row["COD_ESPECIE"],
            lon=lon,
            lat=lat,
            establishment=(row.get("DSC_ESTABELECIMENTO") or "").strip(),
            precision=int(row.get("NV_GEO_COORD") or 1),
            urban=(row.get("NUM_QUADRA") or "0").strip() not in ("0", ""),
        )


def cnefe_addresses(downloads: Downloads, municipality: str, circle: Circle, margin_m: float) -> list[Address]:
    url = cnefe_file_url(downloads, municipality)
    path = downloads.fetch(url, "cnefe_" + url.rsplit("/", 1)[-1])
    with zipfile.ZipFile(path) as archive:
        member = next(n for n in archive.namelist() if n.lower().endswith(".csv"))
        with archive.open(member) as raw:
            return list(parse_cnefe(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"), circle, margin_m))


# --- INEP school census ---


def _count(row: dict, column: str) -> int:
    value = (row.get(column) or "").strip()
    return int(value) if value.isdigit() else 0


def parse_inep(lines: Iterable[str], municipalities: set[str]) -> Iterator[School]:
    """The schools of the given municipalities in an INEP microdata CSV (semicolon separated)."""
    for row in csv.DictReader(lines, delimiter=";"):
        if row["CO_MUNICIPIO"] not in municipalities:
            continue
        address = " - ".join(
            part.strip() for part in (row.get("DS_ENDERECO"), row.get("DS_COMPLEMENTO")) if part and part.strip()
        )
        yield School(
            code=row["CO_ENTIDADE"],
            name=row["NO_ENTIDADE"].strip(),
            municipality=row["CO_MUNICIPIO"],
            rural=row.get("TP_LOCALIZACAO") == "2",
            # TP_SITUACAO_FUNCIONAMENTO: 1 in activity, 2 paused, 3 closed
            active=row.get("TP_SITUACAO_FUNCIONAMENTO") == "1",
            address=address,
            infant=_count(row, "QT_MAT_INF"),
            primary=_count(row, "QT_MAT_FUND_AI"),
            lower_secondary=_count(row, "QT_MAT_FUND_AF"),
            upper_secondary=_count(row, "QT_MAT_MED"),
            public_transport=_count(row, "QT_TRANSP_PUBLICO"),
            indigenous=row.get("TP_LOCALIZACAO_DIFERENCIADA") == "2",
            # TP_DEPENDENCIA: 1 federal, 2 state, 3 municipal, 4 private
            state_run=row.get("TP_DEPENDENCIA") == "2",
        )


def inep_schools(downloads: Downloads, year: int, municipalities: set[str]) -> list[School]:
    path = downloads.fetch(INEP_URL.format(year=year), f"inep_censo_escolar_{year}.zip")
    with zipfile.ZipFile(path) as archive:
        member = next(n for n in archive.namelist() if re.search(r"microdados_ed_basica_\d{4}\.csv$", n))
        with archive.open(member) as raw:
            return list(parse_inep(io.TextIOWrapper(raw, encoding="latin-1"), municipalities))


# --- Google Open Buildings ---


def open_buildings_tiles(index: dict, circle: Circle) -> list[str]:
    """URLs of the tiles of the index GeoJSON that touch the circle."""
    urls = []
    for feature in index["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        if polygon_meets_circle(polygons, circle):
            urls.append(feature["properties"]["tile_url"])
    return urls


def parse_open_buildings(
    lines: Iterable[str], circle: Circle, margin_m: float = 0.0, min_confidence: float = 0.0
) -> Iterator[Building]:
    """The buildings of an Open Buildings CSV within the circle (plus the margin) and at least that confident."""
    for row in csv.DictReader(lines):
        lon, lat, confidence = float(row["longitude"]), float(row["latitude"]), float(row["confidence"])
        if confidence >= min_confidence and in_circle(circle, lon, lat, margin_m):
            yield Building(lon, lat, float(row["area_in_meters"]), confidence)


def open_buildings(downloads: Downloads, circle: Circle, margin_m: float, min_confidence: float) -> list[Building]:
    index = json.loads(downloads.fetch(OPEN_BUILDINGS_TILES_URL, "open_buildings_tiles.geojson").read_text("utf-8"))
    buildings: list[Building] = []
    for url in open_buildings_tiles(index, circle):
        path = downloads.fetch(url, "open_buildings_" + url.rsplit("/", 1)[-1])
        with gzip.open(path, "rt", encoding="utf-8") as lines:
            buildings += parse_open_buildings(lines, circle, margin_m, min_confidence)
    return buildings
