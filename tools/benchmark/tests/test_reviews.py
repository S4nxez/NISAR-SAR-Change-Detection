import json

import pytest

from river_benchmark import crosscheck, reviews


def write(tmp_path, items):
    path = tmp_path / "reviews.json"
    path.write_text(json.dumps({"reviews": items}), encoding="utf-8")
    return str(path)


def test_load_validates_the_verdicts(tmp_path):
    assert reviews.load(str(tmp_path / "missing.json")) == []
    ok = {"pass": "p", "community_id": "c", "verdict": "nisar"}
    assert reviews.load(write(tmp_path, [ok])) == [ok]
    with pytest.raises(ValueError):
        reviews.load(write(tmp_path, [{**ok, "verdict": "sentinel1"}]))
    with pytest.raises(ValueError):
        reviews.load(write(tmp_path, [{"verdict": "nisar"}]))
    assert crosscheck.load_reviews(write(tmp_path, [{**ok, "verdict": "sentinel1"}]))


def test_pairs_cover_every_pass_and_id_legacy_ids_included():
    r = {"passes": ["p1", "p2"], "community_ids": ["geo-a"], "legacy_ids": ["osm1"]}
    assert sorted(reviews.pairs(r)) == [("p1", "geo-a"), ("p1", "osm1"), ("p2", "geo-a"), ("p2", "osm1")]


def test_a_review_written_with_a_legacy_id_reaches_the_rebuilt_community():
    known_as = reviews.aliases({"geo-a": {"osm_ids": ["osm1", "osm2"]}, "geo-b": {}})
    review = {
        "passes": ["p1"],
        "community_ids": [],
        "legacy_ids": ["osm2"],
        "verdict": "reference",
        "cause": "wind_roughness",
    }
    cases = [
        {
            "community_id": "geo-a",
            "cause": "unexplained",
            "family": "unexplained",
            "review": True,
            "kind": "false_route",
        },
        {
            "community_id": "geo-b",
            "cause": "unexplained",
            "family": "unexplained",
            "review": True,
            "kind": "false_route",
        },
    ]
    reviews.attach("p1", cases, [review], known_as)
    assert cases[0]["reviewed"]["verdict"] == "reference"
    assert cases[0]["cause"] == "wind_roughness" and cases[0]["cause_found"] == "unexplained"
    assert cases[0]["family"] == "radar_physics" and cases[0]["review"] is False
    assert "reviewed" not in cases[1]


def test_a_review_with_the_current_id_matches_directly():
    cases = [{"community_id": "osm1", "cause": "x", "family": "y", "review": True, "kind": "false_isolated"}]
    reviews.attach("p1", cases, [{"pass": "p1", "community_id": "osm1", "verdict": "undecidable"}])
    assert cases[0]["reviewed"]["verdict"] == "undecidable"


def test_summary_counts_verdicts_by_kind():
    cases = [
        {"kind": "false_route", "reviewed": {"verdict": "reference"}},
        {"kind": "false_route", "reviewed": {"verdict": "nisar"}},
        {"kind": "false_route"},
    ]
    assert reviews.summary(cases)["false_route"] == {
        "cases": 3,
        "confirmed": 1,
        "rejected": 1,
        "undecidable": 0,
        "pending": 1,
    }


# Verdicts written before the rebuilt community list, which must keep their OpenStreetMap ids
LEGACY_REVIEWS = {"reviews.json": 8, "crosscheck_reviews.json": 6}


def test_the_exam_files_are_valid_and_keep_their_legacy_ids():
    from river_benchmark.exam import EXAM_DIR

    for name, load in (("reviews.json", reviews.load), ("crosscheck_reviews.json", crosscheck.load_reviews)):
        items = load(f"{EXAM_DIR}/{name}")
        assert items and all("legacy_ids" in r and (r["legacy_ids"] or r["community_ids"]) for r in items)
        # the verdicts written on the OpenStreetMap list keep counting on it
        assert sum(1 for r in items if r["legacy_ids"]) >= LEGACY_REVIEWS[name]
