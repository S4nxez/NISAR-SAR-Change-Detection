"""Verdicts of people who looked at a disagreement (exam/reviews.json, exam/crosscheck_reviews.json).

Each review names a pass and a community ("pass", "community_id"), or a whole place of the report ("passes",
"community_ids": every pair of them), and says who was right. Exam verdicts:
  "nisar"        the method was right, the reference wrong (the case is not an error of the method)
  "reference"    the reference was right (a confirmed error of the method)
  "undecidable"  the images do not tell
A review may also correct the cause. The exam attaches every review to its case and counts confirmed and rejected
errors, so the record of what went wrong grows with every exam.

Community ids change when the community list is rebuilt. A review keeps the ids it was written with in "legacy_ids"
(the OpenStreetMap node ids of the first list, "osm<node>"), and a community of the current list matches it by its id
or by any id of its "osm_ids" property. So the verdicts recorded on one list keep counting on the next.
"""

import os

from river_benchmark.causes import FAMILY
from river_benchmark.sources.cache import load_json

VERDICTS = ("nisar", "reference", "undecidable")


def load(path: str, verdicts=VERDICTS) -> list[dict]:
    """The reviews of the file (missing file: none). Raises ValueError on a malformed review."""
    if not os.path.exists(path):
        return []
    reviews = load_json(path).get("reviews", [])
    for r in reviews:
        if not pairs(r):
            raise ValueError(f"review {r}: give pass and community_id, or passes and community_ids")
        if r.get("verdict") not in verdicts:
            raise ValueError(
                f"review of {r.get('passes') or r.get('pass')}: verdict must be one of {verdicts}, "
                f"not {r.get('verdict')!r}"
            )
    return reviews


def pairs(review: dict) -> list[tuple[str, str]]:
    """The (pass, community id) pairs a review covers, legacy ids included."""
    passes = review.get("passes") or ([review["pass"]] if review.get("pass") else [])
    ids = list(review.get("community_ids") or ([review["community_id"]] if review.get("community_id") else []))
    ids += review.get("legacy_ids") or []
    return [(p, c) for p in passes for c in ids]


def aliases(properties: dict[str, dict]) -> dict[str, set[str]]:
    """{community id: every id it is known by} from the community properties of the area."""
    return {cid: {cid, *(str(o) for o in (p.get("osm_ids") or []))} for cid, p in properties.items()}


def attach(pass_id: str, cases: list[dict], reviews: list[dict], known_as: dict[str, set[str]] | None = None):
    """Put the review of each case (same pass and community) on it, as `reviewed`; a review's cause wins. A later
    review of the same pair replaces an earlier one."""
    index = {pair: r for r in reviews for pair in pairs(r)}
    for c in cases:
        ids = (known_as or {}).get(c["community_id"], {c["community_id"]})
        r = next((index[(pass_id, i)] for i in sorted(ids) if (pass_id, i) in index), None)
        if r is None:
            continue
        c["reviewed"] = {k: r.get(k) for k in ("verdict", "cause", "reviewer", "date", "note")}
        if r.get("cause"):
            c["cause_found"], c["cause"] = c["cause"], r["cause"]
            c["family"] = FAMILY.get(r["cause"], c["family"])
        c["review"] = False
    return cases


def summary(cases: list[dict]) -> dict:
    """Counts per kind: cases, confirmed (reference right), rejected (NISAR right), undecidable, pending."""
    out: dict[str, dict] = {}
    for c in cases:
        k = out.setdefault(c["kind"], {"cases": 0, "confirmed": 0, "rejected": 0, "undecidable": 0, "pending": 0})
        k["cases"] += 1
        v = (c.get("reviewed") or {}).get("verdict")
        k[{"reference": "confirmed", "nisar": "rejected", "undecidable": "undecidable"}.get(v, "pending")] += 1
    return out
