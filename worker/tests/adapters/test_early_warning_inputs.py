import json
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from worker.adapters.files.early_warning_inputs import (
    grid_of,
    read_area,
    read_gauge,
    read_occurrence,
    read_passes,
    read_telemetry,
)
from worker.entrypoints import cli

AREAS = Path(__file__).parents[3] / "server" / "src" / "main" / "resources" / "areas"


def test_the_grid_of_tefe_is_the_one_the_backend_hands_the_worker():
    # the water rasters the worker returns for Tefe are 5499 x 5527 (production)
    grid = grid_of(json.loads((AREAS / "tefe.json").read_text(encoding="utf-8")))

    assert (grid.width, grid.height) == (5499, 5527)
    assert grid.bbox == (-65.24494, -3.89742, -64.25506, -2.90258)
    assert grid.origin.x == pytest.approx(-65.24494 + 0.00009)
    assert grid.circle.radius_km == 55


def test_reads_the_area_its_communities_and_occurrence():
    area = read_area(AREAS / "tefe.json")

    assert area.id == "tefe" and len(area.communities) > 100
    assert area.method.safe_width_m == 60 and area.method.widths_m[0] == 40
    occurrence = read_occurrence(AREAS / "tefe_occurrence.png", area.grid)
    assert occurrence.shape == (area.grid.height, area.grid.width) and occurrence.dtype == np.uint8


def test_an_occurrence_off_the_grid_is_refused(tmp_path):
    area = read_area(AREAS / "tefe.json")
    Image.fromarray(np.zeros((3, 3), np.uint8)).save(tmp_path / "occ.png")

    with pytest.raises(ValueError):
        read_occurrence(tmp_path / "occ.png", area.grid)


def test_reads_the_gauge_history(tmp_path):
    (tmp_path / "g.json").write_text(json.dumps({"station_code": "1", "days": [["2026-01-01", 812.5]]}))

    levels, meta = read_gauge(tmp_path / "g.json")

    assert levels == {date(2026, 1, 1): 812.5} and meta["station_code"] == "1"


def test_reads_the_passes_and_their_water_masks(tmp_path):
    area = read_area(AREAS / "tefe.json")
    codes = np.zeros((area.grid.height, area.grid.width), np.uint8)
    codes[0, :3] = [1, 2, 255]
    np.savez_compressed(tmp_path / "w.npz", codes=codes)
    document = {
        "classes": {"a": "monitored"},
        "passes": [
            {"pass_id": "p", "date": "2026-09-10", "statuses": {"a": "isolated"}, "water": "w.npz"},
            {"pass_id": "q", "date": "2026-09-22", "statuses": {"a": "connected"}, "water": None},
            {"pass_id": "s1", "date": "2023-10-12", "sensor": "sentinel1", "statuses": {"a": "isolated"}},
        ],
    }
    (tmp_path / "passes.json").write_text(json.dumps(document))

    classes, passes = read_passes(tmp_path / "passes.json", area.grid)

    assert classes == {"a": "monitored"}
    assert passes[0].water[0, :4].tolist() == [True, True, False, False]
    assert passes[0].valid[0, :4].tolist() == [True, True, False, True]
    assert passes[1].water is None and passes[1].day == date(2026, 9, 22)
    assert [p.sensor for p in passes] == ["nisar", "nisar", "sentinel1"]
    assert read_passes(None, area.grid) == ({}, [])


def test_the_cli_runs_the_early_warning_instead_of_the_worker(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "early_warning", lambda argv: calls.append(argv) or Path("out.json"))
    monkeypatch.setattr(cli, "build_worker", lambda settings: pytest.fail("the worker must not start"))
    monkeypatch.setattr(cli.sys, "argv", ["worker", "early-warning", "--out", "x"])

    cli.main()

    assert calls == [["--out", "x"]]


def test_an_observation_of_an_unknown_sensor_is_refused(tmp_path):
    area = read_area(AREAS / "tefe.json")
    document = {"passes": [{"pass_id": "x", "date": "2026-09-10", "sensor": "landsat", "statuses": {}}]}
    (tmp_path / "passes.json").write_text(json.dumps(document))

    with pytest.raises(ValueError, match="landsat"):
        read_passes(tmp_path / "passes.json", area.grid)


def test_the_cli_writes_the_observations_the_backend_holds(tmp_path):
    class Backend:
        def observations(self, area_id):
            return {"area_id": area_id, "classes": {}, "passes": []}

    out = cli.observations(["--area", "tefe", "--out", str(tmp_path / "obs" / "tefe.json")], backend=Backend())

    assert json.loads(out.read_text(encoding="utf-8")) == {"area_id": "tefe", "classes": {}, "passes": []}


def test_the_cli_runs_the_observations_export_instead_of_the_worker(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "observations", lambda argv: calls.append(argv) or Path("out.json"))
    monkeypatch.setattr(cli, "build_worker", lambda settings: pytest.fail("the worker must not start"))
    monkeypatch.setattr(cli.sys, "argv", ["worker", "observations", "--area", "tefe", "--out", "x"])

    cli.main()

    assert calls == [["--area", "tefe", "--out", "x"]]


def test_the_cli_runs_the_level_hindcast_instead_of_the_worker(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "level_hindcast", lambda argv: calls.append(argv) or Path("out.json"))
    monkeypatch.setattr(cli, "build_worker", lambda settings: pytest.fail("the worker must not start"))
    monkeypatch.setattr(cli.sys, "argv", ["worker", "level-hindcast", "--out", "x"])

    cli.main()

    assert calls == [["--out", "x"]]


def test_the_hindcast_window_runs_to_a_month_before_the_last_gauge_day():
    levels = {date(2026, 11, 14): 822.5, date(1990, 1, 1): 1000.0}

    assert cli._window("1990-01-01,", levels) == (date(1990, 1, 1), date(2026, 10, 15))
    assert cli._window("2000-01-01,2020-12-31", levels) == (date(2000, 1, 1), date(2020, 12, 31))
    assert cli._window("none", levels) is None


def test_upstream_gauges_are_read_by_station_code(tmp_path):
    (tmp_path / "up.json").write_text(json.dumps({"station_code": "12351000", "days": [["2026-01-01", 1500.0]]}))

    upstream = cli._upstream(f"{tmp_path / 'up.json'}, ")

    assert upstream == {"12351000": {date(2026, 1, 1): 1500.0}}


def test_the_cli_writes_the_gauges_the_backend_holds(tmp_path):
    class Backend:
        def gauges(self, area_id):
            return {"area_id": area_id, "gauge": None, "upstream": []}

    out = cli.gauges(["--area", "tefe", "--out", str(tmp_path / "telemetry.json")], backend=Backend())

    assert json.loads(out.read_text(encoding="utf-8")) == {"area_id": "tefe", "gauge": None, "upstream": []}


def test_the_cli_runs_the_gauges_export_instead_of_the_worker(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "gauges", lambda argv: calls.append(argv) or Path("out.json"))
    monkeypatch.setattr(cli, "build_worker", lambda settings: pytest.fail("the worker must not start"))
    monkeypatch.setattr(cli.sys, "argv", ["worker", "gauges", "--area", "tefe", "--out", "x"])

    cli.main()

    assert calls == [["--area", "tefe", "--out", "x"]]


def telemetry_file(tmp_path) -> Path:
    document = {
        "area_id": "tefe",
        "gauge": {"station_code": "12900001", "name": "Tefé", "days": [["2026-11-20", 850.0], ["2026-11-21", 845.0]]},
        "upstream": [
            {"station_code": "12351000", "name": "Fonte Boa", "days": [["2026-07-01", 1200.0]]},
            {"station_code": "99999999", "name": "Elsewhere", "days": [["2026-07-01", 1.0]]},
        ],
    }
    (tmp_path / "telemetry.json").write_text(json.dumps(document), encoding="utf-8")
    return tmp_path / "telemetry.json"


def test_the_telemetry_file_is_read_by_station_code(tmp_path):
    telemetry = read_telemetry(telemetry_file(tmp_path))

    assert set(telemetry) == {"12900001", "12351000", "99999999"}
    assert telemetry["12900001"][date(2026, 11, 21)] == 845.0


def test_the_telemetry_carries_each_history_on_to_its_last_reading(tmp_path):
    levels = {date(2026, 11, 20): 850.0}
    upstream = {"12351000": {date(2026, 6, 30): 1210.0}, "10100000": {date(2026, 5, 31): 300.0}}

    levels, upstream = cli._with_telemetry(telemetry_file(tmp_path), "12900001", levels, upstream)

    assert max(levels) == date(2026, 11, 21) and levels[date(2026, 11, 21)] == 845.0
    assert upstream["12351000"][date(2026, 7, 1)] == 1200.0  # too few shared days: taken as it is
    assert max(upstream["10100000"]) == date(2026, 5, 31)  # no telemetry: the history alone
    assert "99999999" not in upstream  # telemetry without a history is left out


def test_without_a_telemetry_file_the_histories_are_left_alone():
    levels, upstream = {date(2026, 1, 1): 1.0}, {"x": {date(2026, 1, 1): 2.0}}

    assert cli._with_telemetry(None, "12900001", levels, upstream) == (levels, upstream)
