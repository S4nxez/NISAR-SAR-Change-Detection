"""Markdown of an exam result and the history index (tools/benchmark/history/README.md)."""

import glob
import json
import os

from river_benchmark import crosscheck
from river_benchmark.causes import FAMILIES, FAMILY, MEANING

INDEX_COLUMNS = [
    ("synthetic_correct_share", "Synthetic correct", "share of lane results that are right (higher is better)"),
    ("synthetic_dangerous", "Synthetic dangerous", "lane results showing a route that does not exist or is too narrow"),
    ("optical_iou", "Water IoU vs reference", "agreement of the water mask with the reference consensus"),
    ("optical_recall_narrow", "Narrow recall", "share of reference channels under 60 m mapped as water"),
    ("optical_false_water_shore", "False water at shore", "share of shoreline land mapped as water (lower is better)"),
    ("status_agreement", "Status agreement", "community status equal to the one from the reference water"),
    ("false_route", "False routes",
     "community shown with a route the reference water does not have (lower is better; not yet checked by a person)"),
    ("false_isolated", "False isolated", "community shown isolated while the reference water links it"),
    ("gauge_rho_lost_route", "Gauge rho",
     "rank correlation of lost routes with the river level (more negative is better)"),
    ("field_correct_share", "Field checks", "share of field and report checks the record gets right"),
    ("status_undecided", "Undecided", "community-pass pairs the references cannot decide, left unscored"),
    ("review_needed", "To review", "disagreements a person has to check (see Manual review in the report)"),
    ("false_route_confirmed", "Confirmed false routes",
     "false routes a person confirmed in tools/benchmark/exam/reviews.json"),
    ("sentinel1_agreement", "NISAR-S1 agreement",
     "share of the pixels both radars judged on which NISAR and Sentinel-1 agree (not scored)"),
    ("crosscheck_sites", "NISAR-S1 places",
     "places where the two radars give a community different statuses, to check by hand"),
]  # fmt: skip

KIND_TEXT = {
    "false_route": "route the reference does not have",
    "overconfident": "route wider than the reference's",
    "false_isolated": "isolated while the reference links it",
    "underconfident": "route narrower than the reference's",
}
CROSSCHECK_KIND_TEXT = {
    "false_route": "NISAR links it, Sentinel-1 does not",
    "false_isolated": "Sentinel-1 links it, NISAR does not",
    "overconfident": "NISAR's route is wider",
    "underconfident": "Sentinel-1's route is wider",
}
REVIEWS_FILE = "tools/benchmark/exam/reviews.json"
CROSSCHECK_FILE = "tools/benchmark/exam/crosscheck_reviews.json"


def km2(px: int, px_m: float = 20.0) -> float:
    return round(px * (px_m / 1000) ** 2, 2)


def fmt(v) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def table(head: list[str], rows) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(fmt(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def link_list(links: dict) -> str:
    names = {"sentinel2": "Sentinel-2", "sentinel1": "Sentinel-1", "openstreetmap": "map"}
    return " · ".join(f"[{names.get(k, k)}]({v})" for k, v in links.items())


def where(s: dict) -> str:
    return f"{s['distance_km']} km from {s['near']}" if s["distance_km"] else f"at {s['near']}"


def site_block(i: int, s: dict) -> list[str]:
    """One place of the manual review: where, what, which communities and passes, links and a verdict to paste."""
    kinds = "; ".join(KIND_TEXT.get(k, k) for k in s["kinds"])
    lines = [
        f"### {i}. Near {s['near']}: {kinds}",
        "",
        f"- Where: {where(s)} ({s['lon']}, {s['lat']}); the links open the map on that point.",
        f"- Probable cause: `{s['cause']}` ({FAMILY.get(s['cause'], s['family'])}): {MEANING.get(s['cause'], '')}",
        f"- Communities: {', '.join(s['communities'])}",
        f"- Passes ({s['cases']} cases): {', '.join(s['passes'])}",
    ]
    lines += [f"  - {p}: {link_list(links)}" for p, links in s["links"].items()]
    if s.get("verdicts"):
        lines.append(f"- Reviewed: {', '.join(s['verdicts'])}")
    review = {
        "passes": s["passes"],
        "community_ids": s["community_ids"],
        "verdict": "nisar | reference | undecidable",
        "cause": s["cause"],
        "reviewer": "",
        "date": "",
        "note": "",
    }
    lines += [
        f"- Verdict to add to `{REVIEWS_FILE}`:",
        "",
        "```json",
        json.dumps(review, ensure_ascii=False),
        "```",
        "",
    ]
    return lines


def crosscheck_markdown(xc: dict) -> list[str]:
    """The NISAR / Sentinel-1 section: agreement per pass, verdicts per zone type and the places where the two radars
    give a community different statuses."""
    sm = xc["summary"]
    if not sm["passes"]:
        return ["## NISAR and Sentinel-1", "", "No pass had a Sentinel-1 scene.", ""]
    lines = [
        "## NISAR and Sentinel-1 (not scored)",
        "",
        "Sentinel-1 is part of the method (ADR-007), so it is not a reference of the exam. Here the two radars check "
        "each other: where both see water or both see land the result is confirmed by two satellites; the places "
        "where they give a community different statuses are listed for a person to check. The verdicts "
        f"(`{CROSSCHECK_FILE}`) count per zone type and tell which radar to trust where.",
        "",
        table(
            ["Passes", "Judged km²", "Agreement", "NISAR-only water km²", "Sentinel-1-only water km²",
             "Mud left out of routes km²", "Status cases", "Places"],
            [(sm["passes"], sm["judged_km2"], sm["agreement"], sm["nisar_only_km2"], sm["sentinel1_only_km2"],
              sm["mud_km2"], sm["status_cases"], sm["sites"])],
        ),
        "",
        table(
            ["Pass", "Sentinel-1 dates", "Agreement", "Both water km²", "NISAR only km²", "Sentinel-1 only km²",
             "Mud km²", "Status cases"],
            [(r["pass"], ", ".join(r.get("dates") or []), r.get("agreement"), r.get("both_water_km2"),
              r.get("nisar_only_km2"), r.get("sentinel1_only_km2"), r.get("mud_km2"), r["status_cases"])
             for r in xc["passes"]],
        ),
        "",
    ]  # fmt: skip
    if sm["by_zone"]:
        lines += [
            "Verdicts per zone type (the probable cause of each case):",
            "",
            table(
                ["Zone", "Cases", "NISAR right", "Sentinel-1 right", "Undecidable", "Pending"],
                [(k, v["cases"], v["nisar"], v["sentinel1"], v["undecidable"], v["pending"])
                 for k, v in sorted(sm["by_zone"].items(), key=lambda kv: -kv[1]["cases"])],
            ),
            "",
            "Which radar the published status follows in those cases: "
            + ", ".join(f"{k} {v}" for k, v in sorted(sm["followed"].items()))
            + ".",
            "",
        ]  # fmt: skip
    todo = [s for s in xc["sites"] if s["review"]]
    lines += [
        f"### Places to check ({len(todo)})",
        "",
        "Open both links of a pass: the Sentinel-1 image (10 m, VV/VH) and the Sentinel-2 image of the nearest clear "
        "day. A verdict covers every community and pass of the place.",
        "",
    ]
    for i, s in enumerate(todo, 1):
        kinds = "; ".join(CROSSCHECK_KIND_TEXT.get(k, k) for k in s["kinds"])
        lines += [
            f"#### {i}. Near {s['near']}: {kinds}",
            "",
            f"- Where: {where(s)} ({s['lon']}, {s['lat']})",
            f"- Zone: `{s['cause']}`: {MEANING.get(s['cause'], '')}",
            f"- Communities: {', '.join(s['communities'])}",
            f"- Passes ({s['cases']} cases): {', '.join(s['passes'])}",
        ]
        lines += [f"  - {p}: {link_list(links)}" for p, links in s["links"].items()]
        lines += [f"- Verdict to add to `{CROSSCHECK_FILE}`:", "", "```json", crosscheck.review_template(s), "```", ""]
    done = [s for s in xc["sites"] if not s["review"]]
    if done:
        lines += [
            "Places already checked:",
            "",
            table(
                ["Near", "Kinds", "Zone", "Verdicts", "Passes"],
                [(s["near"], ", ".join(s["kinds"]), s["cause"], ", ".join(s["verdicts"]), ", ".join(s["passes"]))
                 for s in done],
            ),
            "",
        ]  # fmt: skip
    return lines


def reference_markdown(ref: dict) -> list[str]:
    """The consensus scores, the disagreements with their causes and the manual review."""
    sm = ref["summary"]
    rules = ref["rules"]
    px_m = sm.get("px_m", 20.0)
    refs = ", ".join(f"{k} (within {v['max_days']} days)" for k, v in rules["references"].items()) or "none"
    lines = [
        "## Real passes against the reference consensus",
        "",
        f"Anchor: the clearest Sentinel-2 L2A date within {rules['optical']['max_days']} days of the pass, at least "
        f"{rules['optical']['min_clear']:.0%} of the area clear ({sm['passes']} passes). Other references: {refs}. A "
        "pixel is reference water or land when the sources that can see it agree, and disputed (not scored) when they "
        'do not; optical "not water" under wetlands and mangroves is not trusted.',
        "",
        table(
            ["IoU", "F1", "Precision", "Recall", "Recall < 60 m", "Recall 60-200 m", "Recall >= 200 m",
             "False water shore", "False water far", "IoU vs Sentinel-2 only"],
            [(sm["iou"], sm["f1"], sm["precision"], sm["recall"], sm["recall_by_width"].get("narrow_lt60m"),
              sm["recall_by_width"].get("medium_60_200m"), sm["recall_by_width"].get("wide_ge200m"),
              sm["false_water"].get("shore"), sm["false_water"].get("far"), sm["s2_only"]["iou"])],
        ),
        "",
        "Community status against the status the worker's own route rule gives on the consensus water "
        f"({sm['status_pairs']} decided community-pass pairs; inland places left out). Undecided: the status changes "
        "depending on whether the disputed pixels are water or land.",
        "",
        table(
            ["Agreement", "Mean kappa", "False routes", "Overconfident", "False isolated", "Undecided"],
            [(sm["status_agreement"], sm["status_kappa_mean"], sm["false_route"], sm["overconfident"],
              sm["false_isolated"], sm["undecided"])],
        ),
        "",
        "How often each source agrees with the consensus where it votes (a source that often disagrees is less "
        "trustworthy over this area):",
        "",
        table(
            ["Source", "Family", "Passes", "Votes (km²)", "Agrees"],
            [
                (k, v["family"], v["passes"], km2(v["voted_px"], px_m), v["agrees_share"])
                for k, v in sm["sources"].items()
            ],
        ),
        "",
        table(
            ["Pass", "Sentinel-2", "DSWx-HLS", "Disputed km²", "Both families", "Level change cm", "IoU", "Agreement",
             "False routes", "Undecided", "Cases"],
            [(r["pass"], r["s2_date"], (r["sources"].get("dswx_hls") or {}).get("date"),
              r["consensus"]["disputed_km2"], r["consensus"]["two_families_share"], r["level_change_cm"],
              r["water"]["iou"], r["status"]["agreement"], r["status"]["false_route"], len(r["undecided"]), r["cases"])
             for r in ref["passes"]],
        ),
        "",
    ]  # fmt: skip
    pc = sm["pixel_causes"]
    names = sorted(
        set(pc["commission"]) | set(pc["omission"]),
        key=lambda n: -(pc["commission"].get(n, 0) + pc["omission"].get(n, 0)),
    )
    lines += [
        "## Disagreements and probable causes",
        "",
        "Every pixel where the water mask and the consensus disagree gets the first cause whose rule it meets "
        "(commission: NISAR water on reference land; omission: reference water NISAR misses). The rules are evidence, "
        "not proof.",
        "",
        table(
            ["Cause", "Family", "Commission km²", "Omission km²", "Meaning"],
            [(n, FAMILY[n], km2(pc["commission"].get(n, 0), px_m), km2(pc["omission"].get(n, 0), px_m), MEANING[n])
             for n in names],
        ),
        "",
        table(
            ["Family", "Commission km²", "Omission km²", "Meaning"],
            [(f, km2(sm["pixel_families"]["commission"].get(f, 0), px_m),
              km2(sm["pixel_families"]["omission"].get(f, 0), px_m), m) for f, m in FAMILIES.items()],
        ),
        "",
    ]  # fmt: skip
    cases = ref["cases"]
    if cases:
        lines += [
            "Cases: communities whose status differs from the decided reference. The culprit pixels are the fewest "
            "disputed pixels a route crosses between the hub and the community.",
            "",
            table(
                ["Pass", "Community", "Kind", "NISAR", "Reference", "Cause", "Family", "Culprit px", "Lon, lat",
                 "Review", "Verdict"],
                [(c["pass"], c["community"], c["kind"], c["status"], c["reference_status"], c["cause"], c["family"],
                  c["culprit_px"], f"{c['lon']}, {c['lat']}", "yes" if c["review"] else "no",
                  (c.get("reviewed") or {}).get("verdict")) for c in cases],
            ),
            "",
            table(
                ["Kind", "Cases", "Confirmed", "Rejected", "Undecidable", "Pending"],
                [(k, v["cases"], v["confirmed"], v["rejected"], v["undecidable"], v["pending"])
                 for k, v in sm["reviews"].items()],
            ),
            "",
        ]  # fmt: skip
    todo = [s for s in ref.get("sites", []) if s["review"]]
    n_cases = sum(1 for c in cases if c["review"])
    lines += [
        "## Manual review",
        "",
        f"{n_cases} cases need a person (every false route, the dangerous error, and every case whose cause says the "
        f"reference may be wrong, points at our processing or is unexplained). They come from {len(todo)} places, each "
        'named after the nearest community. How to check a place: docs/river-monitor-benchmark.md, "Manual review"; '
        "one verdict covers every community and pass of the place.",
        "",
    ]
    for i, s in enumerate(todo, 1):
        lines += site_block(i, s)
    rest = [s for s in ref.get("sites", []) if not s["review"]]
    if rest:
        lines += [
            "Other places with disagreements (cause known or already reviewed):",
            "",
            table(
                ["Near", "Kinds", "Cause", "Verdicts", "Communities", "Passes"],
                [(s["near"], ", ".join(s["kinds"]), s["cause"], ", ".join(s["verdicts"]), ", ".join(s["communities"]),
                  ", ".join(s["passes"])) for s in rest],
            ),
            "",
        ]  # fmt: skip
    return lines


def markdown(result: dict) -> str:
    """Human-readable report of one result."""
    s = result["scorecard"]
    lines = [
        f"# Benchmark: {result['label']}",
        "",
        f"Exam version {result['exam_version']} · area `{result.get('area')}` · {result['created_utc']} · commit "
        f"`{result['commit']}`" + (" (uncommitted changes to the method)" if result.get("dirty") else ""),
        "",
        "## Scorecard",
        "",
        table(["Metric", "Value", "Meaning"], [(name, s.get(key), meaning) for key, name, meaning in INDEX_COLUMNS]),
        "",
    ]
    syn = result["synthetic"]
    lines += [
        "## Synthetic scenes",
        "",
        f"{len(syn['seeds'])} speckle draws with {syn['looks']} looks. Expected status per lane and how often each "
        "grade came out.",
        "",
        table(
            ["Lane", "Expected", "Correct", "Conservative", "Dangerous", "No data"],
            [(name, lane["expected"], *(lane["grades"].get(g, 0) for g in ("correct", "conservative", "dangerous",
                                                                          "no_data")))
             for name, lane in syn["lanes"].items()],
        ),
        "",
        table(
            ["Surface", "HH / HV (dB)", "Mapped as water", "Mapped as vegetated water"],
            [(name, "{:g} / {:g}".format(*syn["surfaces_db"][name]), v.get("as_water"), v.get("as_vegetated_water"))
             for name, v in syn["surfaces"].items()],
        ),
        "",
    ]  # fmt: skip
    if result.get("skipped_passes"):
        lines += [
            "## Passes not judged",
            "",
            table(["Pass", "Reason"], [(p["pass"], p["reason"]) for p in result["skipped_passes"]]),
            "",
        ]
    if result.get("reference"):
        lines += reference_markdown(result["reference"])
        if result["reference"].get("crosscheck"):
            lines += crosscheck_markdown(result["reference"]["crosscheck"])
    gauge = result.get("gauge")
    if gauge and gauge.get("available"):
        lines += [
            "## River gauge",
            "",
            f"{gauge['source']}.",
            "",
            table(
                ["Correlation", "Spearman rho", "Passes", "Expected sign"],
                [("water area vs level", gauge["water_vs_level"]["rho"], gauge["water_vs_level"]["n"], "+"),
                 ("lost routes vs level", gauge["lost_route_vs_level"]["rho"], gauge["lost_route_vs_level"]["n"], "-")],
            ),
            "",
        ]  # fmt: skip
    field = result.get("field")
    if field:
        lines += [
            "## Field and report checks",
            "",
            table(
                ["Community", "Expected", "Kind", "Found", "Passes judged", "Correct", "Source"],
                [(r["community"], r["expected"], r["kind"], r["found"], len(r["passes"]),
                  sum(x["correct"] for x in r["passes"]), r["source"]) for r in field["checks"]],
            ),
            "",
        ]  # fmt: skip
    return "\n".join(lines)


def update_index(history_dir: str) -> None:
    """Rewrite history_dir/README.md: one row per result, oldest first."""
    rows = []
    for path in sorted(glob.glob(os.path.join(history_dir, "*.json"))):
        with open(path, encoding="utf-8") as f:
            r = json.load(f)
        stem = os.path.splitext(os.path.basename(path))[0]
        rows.append(
            (f"[{r['label']}]({stem}.md)", r["created_utc"][:10], r["exam_version"],
             f"`{r['commit']}`" + ("*" if r.get("dirty") else ""),
             *(r["scorecard"].get(key) for key, _, _ in INDEX_COLUMNS))
        )  # fmt: skip
    head = ["Result", "Date", "Exam", "Commit"] + [name for _, name, _ in INDEX_COLUMNS]
    text = [
        "# Benchmark history",
        "",
        "One row per run of `river-benchmark run` (see docs/river-monitor-benchmark.md). Compare rows of the same exam "
        "version only. `*` after a commit: the run had uncommitted changes to the method.",
        "",
        table(head, rows),
        "",
        "Columns:",
        "",
    ]
    text += [f"- **{name}**: {meaning}." for _, name, meaning in INDEX_COLUMNS]
    os.makedirs(history_dir, exist_ok=True)
    with open(os.path.join(history_dir, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(text) + "\n")
