import datetime as dt
import json
import os

import numpy as np
from factories import assessment, channel, channel_area
from worker.domain.passes import RouteStatus

from river_benchmark import exam
from river_benchmark.inputs import NoGranule

EXAM = {
    "version": 99,
    "area": "box",
    "passes": ["2026-10-11_t161A"],
    "optical": {"max_days": 2, "min_clear": 0.3},
    "references": {},
    "causes": {
        "cloud_near_m": 100,
        "level_change_cm": 20,
        "seasonal_occurrence": [5, 90],
        "permanent_occurrence": 90,
        "swath_edge_m": 40,
        "mixed_px": 1,
        "threshold_margin_db": 1.0,
        "max_bridge_px": 250,
    },
    "synthetic": {"looks": 9, "seeds": [1]},
}
PASS = {"id": "2026-10-11_t161A", "date": "2026-10-11"}


def s2_cutting_the_channel(area_id, grid, date, in_area, cache_dir, max_days, min_clear):
    water = channel()
    water[:, 60:62] = False
    return {"date": "2026-10-12", "days_apart": 1, "clear_share": 1.0, "threshold": 0.1, "water": water,
            "valid": np.ones_like(water), "cloudy": np.zeros_like(water)}  # fmt: skip


def test_the_route_rule_of_the_worker_on_any_water():
    area = channel_area()
    geo = exam.Geometry(area)
    status = geo.status(channel(), np.ones((60, 100), bool))
    assert status["east"][0] == "connected"
    assert status["dry"][0] == "isolated"


def test_a_pass_is_scored_against_the_consensus_with_its_cases_and_reviews():
    area = channel_area()
    review = {"passes": [PASS["id"]], "community_ids": [], "legacy_ids": ["osm1"], "verdict": "reference"}
    ctx = exam.Context(area, EXAM, "unused", review_list=[review], s2_reference=s2_cutting_the_channel)
    section = exam.ReferenceSection(ctx)
    a = assessment(area, channel(), {"east": RouteStatus.CONNECTED, "dry": RouteStatus.ISOLATED})
    section.add(PASS, a)
    result = section.result()
    sm = result["summary"]
    assert sm["passes"] == 1 and sm["false_route"] == 1 and sm["status_pairs"] == 2
    assert 0 < sm["iou"] < 1
    (case,) = result["cases"]
    assert case["community_id"] == "east" and case["reviewed"]["verdict"] == "reference"
    assert sm["reviews"]["false_route"]["confirmed"] == 1
    assert result["sites"][0]["passes"] == [PASS["id"]]
    assert result["crosscheck"]["summary"]["passes"] == 0


def test_a_pass_without_a_clear_reference_or_not_evaluated_is_not_scored():
    area = channel_area()
    ctx = exam.Context(area, EXAM, "unused", s2_reference=lambda *a: None)
    section = exam.ReferenceSection(ctx)
    section.add(PASS, assessment(area, channel(), {}))
    assert section.result()["summary"]["passes"] == 0


def test_gauge_section_correlates_the_record_with_the_river():
    series = {"source": "ANA", "series": [["2026-10-0" + str(d), 1000.0 - 10 * d] for d in range(1, 6)]}
    passes = [
        {"id": f"p{d}", "date": f"2026-10-0{d}", "evaluated": True, "water_km2": 100.0 - d,
         "status": {"a": ["isolated", None, 0] if d > 2 else ["connected", 100, 0]}}
        for d in range(1, 6)
    ]  # fmt: skip
    g = exam.gauge_section(passes, series, 1000)
    assert g["water_vs_level"]["rho"] == 1.0
    assert g["lost_route_vs_level"]["rho"] < 0
    assert exam.gauge_section(passes, None, 1000) == {"available": False}


def test_field_checks_find_communities_by_any_id_or_by_name():
    area = channel_area()
    passes = [{"id": "p", "date": "2026-10-11", "evaluated": True, "status": {"east": ["at_risk", 40, 0]}}]
    truth = {
        "checks": [
            {"community": "x", "community_id": "osm1", "expected": "linked", "kind": "field", "source": "s",
             "from": "2026-10-01", "to": "2026-10-31"},
            {"community": "DRY", "expected": "isolated", "kind": "sanity", "source": "s", "from": "2026-10-01",
             "to": "2026-10-31"},
            {"community": "Nowhere", "expected": "linked", "kind": "report", "source": "s", "from": "2026-10-01",
             "to": "2026-10-31"},
        ]
    }  # fmt: skip
    field = exam.field_section(passes, area.spec.communities, truth, {"east": {"east", "osm1"}, "dry": {"dry"}})
    assert [r["found"] for r in field["checks"]] == [True, True, False]
    assert field["checks"][0]["passes"][0]["correct"] is True
    assert field["checks"][1]["passes"] == []  # no status for it on the pass
    assert field["correct_share"] == 1.0


def test_run_records_the_synthetic_exam_in_the_history(tmp_path):
    exam_dir = tmp_path / "exam"
    exam_dir.mkdir()
    (exam_dir / "exam.json").write_text(json.dumps({**EXAM, "area": "tefe"}), encoding="utf-8")
    history = tmp_path / "history"
    now = dt.datetime(2026, 11, 22, 12, 0, tzinfo=dt.UTC)
    result, json_path, md_path = exam.run("unit", "", str(exam_dir / "exam.json"), str(history), skip_real=True,
                                          now=now, token=lambda: None)  # fmt: skip
    assert os.path.basename(json_path) == "20261122T120000Z_unit.json"
    assert result["exam_version"] == 99 and result["scorecard"]["optical_iou"] is None
    assert "# Benchmark: unit" in open(md_path, encoding="utf-8").read()
    assert "[unit](20261122T120000Z_unit.md)" in (history / "README.md").read_text(encoding="utf-8")


def test_a_pass_the_backend_could_not_stage_is_skipped_and_the_exam_goes_on():
    class NoHH:
        def assess_pass(self, area, p, gauge_series):
            raise NoGranule(f"{p['id']}: no HH granule reaches the area")

    def no_statics(*a):
        raise OSError("offline")

    passes = [{**PASS, "granules": []}, {**PASS, "id": "2026-10-12_t169D", "date": "2026-10-12", "granules": []}]
    real = exam.run_real(channel_area(), EXAM, "unused", "unit", {"checks": []}, [], [], None, analyzer=None,
                         inputs=NoHH(), statics_loader=no_statics, passes=passes, gauge_series=None)  # fmt: skip
    assert real["passes"] == []
    assert [s["pass"] for s in real["skipped_passes"]] == [PASS["id"], "2026-10-12_t169D"]


def test_git_state_outside_git():
    def run(*args, **kwargs):
        raise OSError("no git")

    assert exam.git_state(run=run) == (None, None)
