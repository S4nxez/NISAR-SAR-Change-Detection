import json

from river_benchmark import crosscheck


def test_followed():
    assert crosscheck.followed("isolated", "isolated", "isolated") == "both"
    assert crosscheck.followed("isolated", "connected", "isolated") == "sentinel1"
    assert crosscheck.followed("connected", "connected", "isolated") == "nisar"
    assert crosscheck.followed("at_risk", "connected", "isolated") == "neither"


def test_summary_pools_agreement_and_tallies_verdicts():
    rows = [
        {"judged_km2": 10.0, "agreement": 0.9, "nisar_only_km2": 1, "sentinel1_only_km2": 2, "mud_km2": 0.5},
        {"judged_km2": 30.0, "agreement": 0.5, "nisar_only_km2": 1, "sentinel1_only_km2": 0, "mud_km2": 0},
    ]
    cases = [
        {"cause": "narrow_channel", "followed": "nisar", "reviewed": {"verdict": "nisar"}},
        {"cause": "narrow_channel", "followed": "sentinel1"},
    ]
    sm = crosscheck.summary(rows, cases, [{}])
    assert sm["agreement"] == 0.6
    assert sm["by_zone"]["narrow_channel"] == {"cases": 2, "nisar": 1, "sentinel1": 0, "undecidable": 0, "pending": 1}
    assert sm["followed"] == {"nisar": 1, "sentinel1": 1}
    assert crosscheck.summary([], [], [])["agreement"] is None


def test_review_template_lists_the_verdicts():
    t = json.loads(crosscheck.review_template({"passes": ["p"], "community_ids": ["c"], "cause": "wind_roughness"}))
    assert t["verdict"] == "nisar | sentinel1 | undecidable"
