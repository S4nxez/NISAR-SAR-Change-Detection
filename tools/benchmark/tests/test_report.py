from river_benchmark import report


def site(**extra):
    s = {
        "near": "East",
        "distance_km": 0.4,
        "lon": -64.79,
        "lat": -3.41,
        "side": "dangerous",
        "kinds": ["false_route"],
        "cause": "cloud_edge",
        "family": "reference",
        "communities": ["East"],
        "community_ids": ["east"],
        "passes": ["p1"],
        "links": {"p1": {"sentinel2": "https://s2", "openstreetmap": "https://osm"}},
        "cases": 1,
        "review": True,
        "verdicts": [],
    }
    s.update(extra)
    return s


def test_a_place_to_review_ends_with_a_verdict_to_paste():
    text = "\n".join(report.site_block(1, site()))
    assert "### 1. Near East: route the reference does not have" in text
    assert "[Sentinel-2](https://s2) · [map](https://osm)" in text
    assert '"verdict": "nisar | reference | undecidable"' in text
    assert "tools/benchmark/exam/reviews.json" in text


def test_the_crosscheck_lists_the_places_to_check():
    xc = {
        "summary": {"passes": 1, "judged_km2": 10, "agreement": 0.9, "nisar_only_km2": 1, "sentinel1_only_km2": 1,
                    "mud_km2": 0, "status_cases": 1, "sites": 1, "followed": {"nisar": 1},
                    "by_zone": {"narrow_channel": {"cases": 1, "nisar": 0, "sentinel1": 0, "undecidable": 0,
                                                   "pending": 1}}},
        "passes": [{"pass": "p1", "dates": ["2026-10-10"], "agreement": 0.9, "status_cases": 1}],
        "sites": [site(cause="narrow_channel"), site(review=False, verdicts=["nisar"])],
    }  # fmt: skip
    text = "\n".join(report.crosscheck_markdown(xc))
    assert "### Places to check (1)" in text and "NISAR links it, Sentinel-1 does not" in text
    assert "Places already checked" in text
    no_scenes = {"summary": {**xc["summary"], "passes": 0}}
    assert "No pass had a Sentinel-1 scene." in report.crosscheck_markdown(no_scenes)


def test_the_report_lists_the_passes_not_judged():
    result = {
        "label": "unit", "exam_version": 4, "area": "box", "created_utc": "2026-11-22T12:00:00Z", "commit": "abc",
        "scorecard": {}, "synthetic": {"seeds": [1], "looks": 9, "lanes": {}, "surfaces": {}, "surfaces_db": {}},
        "skipped_passes": [{"pass": "2026-06-25_t169D", "reason": "no HH granule reaches the area"}],
    }  # fmt: skip
    text = report.markdown(result)
    assert "## Passes not judged" in text and "| 2026-06-25_t169D | no HH granule reaches the area |" in text


def test_table_formats_missing_values_and_floats():
    assert report.table(["a", "b"], [(None, 0.12345)]) == "| a | b |\n|---|---|\n| – | 0.123 |"
