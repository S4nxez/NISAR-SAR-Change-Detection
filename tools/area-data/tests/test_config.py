import json

import pytest

from area_data.config import TOOL_DIR, canonical_sha256, load, resolve


def write_config(tmp_path, **extra):
    config = {
        "area_file": "area/x.json",
        "osm_snapshot": "sources/x_osm_places.geojson",
        "report": "docs/x-rebuild.md",
        "id_map": "docs/x-id-map.csv",
        "audit": {"near_m": 400},
        "rebuild": {"min_new": 12},
        "decisions": [{"action": "drop", "id": "geo-6x3utxgb", "why": "Abandoned"}],
        **extra,
    }
    path = tmp_path / "x.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def test_load_reads_paths_relative_to_the_config_and_the_settings(tmp_path):
    cfg = load(write_config(tmp_path))
    assert cfg.area_file == (tmp_path / "area" / "x.json").resolve()
    assert cfg.osm_snapshot == (tmp_path / "sources" / "x_osm_places.geojson").resolve()
    assert cfg.audit.near_m == 400 and cfg.audit.link_m == 300  # unset settings keep their defaults
    assert cfg.rebuild.min_new == 12
    assert cfg.decisions[0].why == "Abandoned"


def test_unknown_keys_and_settings_are_refused(tmp_path):
    with pytest.raises(SystemExit, match="Unknown keys"):
        load(write_config(tmp_path, colour="red"))
    with pytest.raises(SystemExit, match="Unknown rebuild settings"):
        load(write_config(tmp_path, rebuild={"min_neww": 3}))


def test_the_config_hash_ignores_formatting_and_key_order(tmp_path):
    a = {"b": 1, "a": [1, 2], "c": "ã"}
    b = json.loads(json.dumps(a, indent=4)[::1])
    assert canonical_sha256(a) == canonical_sha256(dict(reversed(list(b.items()))))
    assert canonical_sha256(a) != canonical_sha256({**a, "b": 2})


def test_resolve_finds_an_area_config_by_its_id(tmp_path):
    assert resolve("tefe") == TOOL_DIR / "areas" / "tefe.json"
    path = write_config(tmp_path)
    assert resolve(str(path)) == path


def test_the_tefe_config_loads():
    cfg = load(resolve("tefe"))
    assert cfg.area_file.name == "tefe.json" and cfg.osm_snapshot.exists()


def test_the_access_snapshot_and_its_rules_are_optional(tmp_path):
    without = load(write_config(tmp_path))
    assert without.access_snapshot is None
    assert without.access.snap_m == 300

    cfg = load(write_config(tmp_path, access_snapshot="sources/x_osm_access.geojson", access={"max_path_km": 20}))
    assert cfg.access_snapshot == (tmp_path / "sources" / "x_osm_access.geojson").resolve()
    assert cfg.access.max_path_km == 20 and cfg.access.water_search_m == 2000

    with pytest.raises(SystemExit, match="Unknown access settings"):
        load(write_config(tmp_path, access={"walk_km": 5}))
