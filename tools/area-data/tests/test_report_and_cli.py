import json

from factories import AREA, community, dwellings, school, school_point

from area_data.audit import AuditParams, audit
from area_data.cli import read_area
from area_data.report import write_all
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

    area, communities = read_area(tmp_path / "x.json")

    assert area.circle.radius_m == 55_000
    assert area.hub_name == "Tefé"
    assert communities[0].name == "Bacuri" and communities[0].lon == -64.7
