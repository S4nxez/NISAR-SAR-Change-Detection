import json

import pytest
from factories import AREA, community, dwellings, school, school_point

from area_data import cli
from area_data.access import AccessParams
from area_data.audit import AuditParams, audit
from area_data.cli import Built, build, build_command, id_map_text, read_area
from area_data.config import load
from area_data.model import Building
from area_data.rebuild import Rebuild, RebuildParams, rebuild
from area_data.report import AccessSummary, communities_collection, rebuild_report, write_all
from area_data.schools import locate, schooling
from area_data.sources import Downloads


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


def area_with(tmp_path, snapshot_id):
    """An area file, its OSM snapshot and its config in tmp_path; the snapshot's one place has the given id."""
    feature = {
        "properties": {"id": snapshot_id, "name": "Bacuri", "place": "hamlet"},
        "geometry": {"type": "Point", "coordinates": [-64.79, -3.38]},
    }
    for name in ("x_communities.geojson", "x_osm_places.geojson"):
        (tmp_path / name).write_text(json.dumps({"features": [feature]}), encoding="utf-8")
    spec = {
        "id": "x",
        "circle": {"lon": -64.75, "lat": -3.4, "radius_km": 55},
        "hub": {"name": "Tefé", "lon": -64.71, "lat": -3.35, "radius_m": 2000},
        "communities": "x_communities.geojson",
    }
    (tmp_path / "x.json").write_text(json.dumps(spec), encoding="utf-8")
    config = {
        "area_file": "x.json",
        "osm_snapshot": "x_osm_places.geojson",
        "report": "x-rebuild.md",
        "id_map": "x-id-map.csv",
    }
    (tmp_path / "x_config.json").write_text(json.dumps(config), encoding="utf-8")
    return load(tmp_path / "x_config.json")


def test_build_refuses_a_built_list_as_its_osm_snapshot(tmp_path):
    cfg = area_with(tmp_path, "geo-6x3utxgb")
    with pytest.raises(SystemExit, match="is a built list"):
        build(cfg, Downloads(tmp_path / "cache"))


def test_build_check_passes_when_the_committed_files_are_what_the_build_gives(tmp_path, monkeypatch, capsys):
    cfg = area_with(tmp_path, "osm1")
    files = {
        tmp_path / "x_communities.geojson": json.dumps({"features": []}, indent=1) + "\n",
        tmp_path / "x-rebuild.md": "# Report\n",
    }
    monkeypatch.setattr(cli, "build", lambda cfg, downloads: Built(files, None, 0))
    (tmp_path / "x_communities.geojson").write_text('{"features": []}', encoding="utf-8")  # same JSON, other layout
    (tmp_path / "x-rebuild.md").write_bytes(b"# Report\r\n")  # same text, Windows line ends

    build_command(cfg, Downloads(tmp_path / "cache"), check_only=True)
    assert capsys.readouterr().out.count("ok") == 2

    (tmp_path / "x-rebuild.md").write_text("# Edited by hand\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="not what its config and sources give"):
        build_command(cfg, Downloads(tmp_path / "cache"), check_only=True)


def test_build_writes_every_file_with_lf(tmp_path, monkeypatch):
    cfg = area_with(tmp_path, "osm1")
    files = {tmp_path / "docs" / "x-rebuild.md": "# Report\nline\n"}
    monkeypatch.setattr(cli, "build", lambda cfg, downloads: Built(files, Rebuild([], [], []), 1))

    build_command(cfg, Downloads(tmp_path / "cache"), check_only=False)

    assert (tmp_path / "docs" / "x-rebuild.md").read_bytes() == b"# Report\nline\n"


def test_id_map_text():
    assert id_map_text(Rebuild([], [], [])) == "old_id,new_id,change\n"


def test_osm_only_access_refreshes_the_paths_and_waterways_and_leaves_the_places(tmp_path):
    cfg = area_with(tmp_path, "osm1")
    places_before = (tmp_path / "x_osm_places.geojson").read_text(encoding="utf-8")
    raw = json.loads((tmp_path / "x_config.json").read_text(encoding="utf-8"))
    raw["access_snapshot"] = "x_osm_access.geojson"
    (tmp_path / "x_config.json").write_text(json.dumps(raw), encoding="utf-8")
    cfg = load(tmp_path / "x_config.json")
    track = {
        "id": 5,
        "tags": {"highway": "track"},
        "geometry": [{"lon": -64.79, "lat": -3.38}, {"lon": -64.71, "lat": -3.35}],
    }

    cli.refresh_osm(
        cfg, "access", lambda q: {"osm3s": {"timestamp_osm_base": "2026-11-22T00:00:00Z"}, "elements": [track]}
    )

    written = json.loads((tmp_path / "x_osm_access.geojson").read_text(encoding="utf-8"))
    assert [f["properties"]["id"] for f in written["features"]] == ["osm-way-5"]
    assert (tmp_path / "x_osm_places.geojson").read_text(encoding="utf-8") == places_before


def test_osm_only_access_needs_an_access_snapshot(tmp_path):
    cfg = area_with(tmp_path, "osm1")
    with pytest.raises(SystemExit, match="names no access_snapshot"):
        cli.refresh_osm(cfg, "access", lambda q: {})


def test_annotate_access_sets_the_maps_on_the_list_and_summarises_them(tmp_path):
    cfg = area_with(tmp_path, "osm1")
    raw = json.loads((tmp_path / "x_config.json").read_text(encoding="utf-8"))
    raw["access_snapshot"] = "x_osm_access.geojson"
    (tmp_path / "x_config.json").write_text(json.dumps(raw), encoding="utf-8")
    spec = json.loads((tmp_path / "x.json").read_text(encoding="utf-8"))
    spec["access_radius_m"] = 1000
    (tmp_path / "x.json").write_text(json.dumps(spec), encoding="utf-8")
    track = {
        "properties": {"id": "osm-way-5", "kind": "path", "tag": "track"},
        "geometry": {"type": "LineString", "coordinates": [[-64.79, -3.38], [-64.71, -3.35]]},
    }
    creek = {
        "properties": {"id": "osm-way-6", "kind": "waterway", "tag": "stream"},
        "geometry": {"type": "LineString", "coordinates": [[-64.80, -3.381], [-64.78, -3.381]]},
    }
    (tmp_path / "x_osm_access.geojson").write_text(json.dumps({"features": [track, creek]}), encoding="utf-8")
    cfg = load(tmp_path / "x_config.json")
    features = [{"properties": {"id": "geo-a", "name": "Bacuri"}, "geometry": {"coordinates": [-64.79, -3.38]}}]

    summary = cli.annotate_access(cfg, read_area(cfg.area_file), features)

    assert features[0]["properties"]["land_links"][0]["to"] == "hub"
    assert features[0]["properties"]["mapped_water_m"] == 111
    assert [name for name, _, _ in summary.to_hub] == ["Bacuri"]
    assert [name for name, _, _ in summary.near_water] == ["Bacuri"]
    report = "\n".join(summary.lines())
    assert "| A path to the hub | 1 |" in report
    assert "| Bacuri | geo-a |" in report


def test_annotate_access_does_nothing_without_an_access_snapshot(tmp_path):
    cfg = area_with(tmp_path, "osm1")
    features = [{"properties": {"id": "geo-a", "name": "Bacuri"}, "geometry": {"coordinates": [-64.79, -3.38]}}]

    assert cli.annotate_access(cfg, read_area(cfg.area_file), features) is None
    assert features[0]["properties"] == {"id": "geo-a", "name": "Bacuri"}


def test_the_access_summary_lists_communities_linked_only_to_others_nearest_first():
    features = [
        {"properties": {"id": "a", "name": "A", "land_links": [{"to": "c", "km": 2.0}, {"to": "b", "km": 3.0}]}},
        {"properties": {"id": "b", "name": "B", "land_links": [{"to": "hub", "km": 9.0}, {"to": "a", "km": 3.0}]}},
        {"properties": {"id": "c", "name": "C", "mapped_water_m": 1500}},
    ]

    summary = AccessSummary.of(features, 1000.0, AccessParams())

    assert summary.to_communities == [("A", "a", ["C", "B"])]
    assert summary.to_hub == [("B", "b", 9.0)]
    assert summary.near_water == []
