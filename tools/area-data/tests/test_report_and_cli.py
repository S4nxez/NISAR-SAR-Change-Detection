import json

import pytest
from factories import AREA, community, dwellings, school, school_point

from area_data.audit import AuditParams, audit
from area_data.cli import main, read_area
from area_data.model import Building
from area_data.rebuild import RebuildParams, rebuild
from area_data.report import communities_collection, rebuild_report, write_all
from area_data.schools import locate, schooling


def test_write_all_writes_the_tables_maps_and_summary(tmp_path):
    houses = dwellings(0.05, 0.05, "BACURI", 10) + dwellings(0.08, 0.08, "JURUPARI", 15)
    result = audit(AREA, [community("Bacuri", 0.05, 0.05)], houses, AuditParams())
    points = [school_point(0.0505, 0.05, "BACURI", "ESCOLA BACURI")]
    schools = [
        locate(school("ESCOLA BACURI", "COMUNIDADE BACURI"), points, result.settlements, result.checks),
        locate(school("ESCOLA LONGE", "COMUNIDADE NENHUMA"), points, result.settlements, result.checks),
    ]
    access = schooling(result.checks, schools, 1_000)

    paths = write_all(tmp_path, AREA, result, schools, access)

    assert all(p.exists() for p in paths)
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "| confirmed | 1 |" in summary
    assert "| JURUPARI | 15 |" in summary
    located_schools = json.loads((tmp_path / "schools.geojson").read_text(encoding="utf-8"))
    assert [f["properties"]["name"] for f in located_schools["features"]] == ["ESCOLA BACURI"]
    assert "primary_local" in (tmp_path / "school_access.csv").read_text(encoding="utf-8").splitlines()[0]


def test_read_area_reads_the_circle_hub_and_communities(tmp_path):
    (tmp_path / "x_communities.geojson").write_text(
        json.dumps(
            {
                "features": [
                    {
                        "properties": {"id": "osm1", "name": "Bacuri", "place": "hamlet"},
                        "geometry": {"type": "Point", "coordinates": [-64.7, -3.4]},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    spec = {
        "id": "x",
        "circle": {"lon": -64.75, "lat": -3.4, "radius_km": 55},
        "hub": {"name": "Tefé", "lon": -64.71, "lat": -3.35, "radius_m": 2000},
        "communities": "x_communities.geojson",
    }
    (tmp_path / "x.json").write_text(json.dumps(spec), encoding="utf-8")

    area_file = read_area(tmp_path / "x.json")

    assert area_file.area.circle.radius_m == 55_000
    assert area_file.area.hub_name == "Tefé"
    assert area_file.communities[0].name == "Bacuri" and area_file.communities[0].lon == -64.7
    assert area_file.features[0] == {"id": "osm1", "name": "Bacuri", "place": "hamlet", "lon": -64.7, "lat": -3.4}
    assert area_file.communities_path == tmp_path / "x_communities.geojson"


def test_the_rebuilt_list_and_its_report():
    houses = dwellings(0.05, 0.05, "BACURI", 12) + dwellings(0.08, 0.08, "JURUPARI", 22)
    communities = [community("Bacuri", 0.0505, 0.05), community("Picanço", 0.1, 0.1)]
    checked = audit(AREA, communities, houses, AuditParams())
    satellite = [Building(0.05, 0.05, 40, 0.9)]
    result = rebuild(AREA, checked.checks, checked.settlements, satellite, RebuildParams())

    collection = communities_collection(result, {"lon": 0, "lat": 0, "source": "pier"})
    report = rebuild_report(AREA, result, before=len(communities))

    names = [f["properties"]["name"] for f in collection["features"]]
    assert names == ["Bacuri", "Jurupari"]
    bacuri = collection["features"][0]["properties"]
    assert bacuri["id"].startswith("geo-") and bacuri["evidence"] == ["census", "osm", "satellite"]
    assert collection["hub_access"]["source"] == "pier"
    assert "Before: 2 communities (OpenStreetMap). After: 2 communities" in report
    assert "| Picanço | osm-Picanço |" in report
    assert "| Jurupari |" in report


def test_rebuild_refuses_a_rebuilt_list_as_its_osm_source(tmp_path):
    feature = {
        "properties": {"id": "geo-6x3utxgb", "name": "Bacuri", "place": "hamlet"},
        "geometry": {"type": "Point", "coordinates": [-64.79, -3.38]},
    }
    (tmp_path / "x_communities.geojson").write_text(json.dumps({"features": [feature]}), encoding="utf-8")
    spec = {
        "id": "x",
        "circle": {"lon": -64.75, "lat": -3.4, "radius_km": 55},
        "hub": {"name": "Tefé", "lon": -64.71, "lat": -3.35, "radius_m": 2000},
        "communities": "x_communities.geojson",
    }
    (tmp_path / "x.json").write_text(json.dumps(spec), encoding="utf-8")
    args = ["rebuild", str(tmp_path / "x.json"), "--osm", str(tmp_path / "x_communities.geojson")]

    with pytest.raises(SystemExit, match="is a rebuilt list"):
        main(args + ["--out", str(tmp_path / "out"), "--cache", str(tmp_path / "cache")])
