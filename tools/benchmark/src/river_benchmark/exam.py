"""The exam run: synthetic scenes, the real NISAR record against the reference consensus, NISAR against Sentinel-1, the
river gauge and the field checks, all on the worker of the current checkout. Writes one result (JSON + Markdown) to
the history folder.

The exam definition (exam/exam.json) fixes the passes, the reference rules and the synthetic settings, so two results
of the same exam version are comparable: only the method changed between them. The method is the worker's
RadarPassAnalyzer, run as a black box on the assess_pass job the backend would stage for each pass (river_benchmark
.inputs) with the area files of this checkout.
"""

import dataclasses
import datetime as dt
import os
import subprocess
import unicodedata

import numpy as np
from PIL import Image
from worker.adapters.imaging import sentinel1 as worker_s1
from worker.adapters.imaging.pass_analyzer import RadarPassAnalyzer
from worker.adapters.imaging.water import Hub, connectivity, low_water_route
from worker.domain.passes import PassAssessment
from worker.domain.rasters import WaterClass

from river_benchmark import area as areas
from river_benchmark import causes, consensus, crosscheck, report, reviews, synthetic
from river_benchmark.inputs import Inputs, NoGranule
from river_benchmark.rasters import full_resolution, water_layers
from river_benchmark.references import opera, optical, static_layers
from river_benchmark.scoring import (
    ISOLATED,
    JUDGED,
    LINKED,
    NO_DATA,
    add_counts,
    rates,
    ratio,
    spearman,
    status_of,
    status_scores,
    water_scores,
)
from river_benchmark.sources import gauge as gauges
from river_benchmark.sources import nisar
from river_benchmark.sources.cache import earthdata_token, load_json, log, save_json

TOOL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXAM_DIR = os.path.join(TOOL_DIR, "exam")
HISTORY_DIR = os.path.join(TOOL_DIR, "history")
# What the exam examines: a change here is a change of the method
METHOD_PATHS = ("worker/src", "server/src/main/resources/areas", "tools/benchmark/src")


def git_state(cwd: str = areas.REPO_DIR, run=subprocess.run) -> tuple[str | None, bool | None]:
    """(commit, dirty) of the checkout, dirty meaning uncommitted changes to the method; (None, None) outside git."""
    try:
        commit = run(["git", "rev-parse", "--short", "HEAD"], cwd=cwd, capture_output=True, text=True, check=True)
        status = run(
            ["git", "status", "--porcelain", "--", *METHOD_PATHS], cwd=cwd, capture_output=True, text=True, check=True
        )
        return commit.stdout.strip(), bool(status.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return None, None


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)).strip()


class Geometry:
    """Hub and community targets of an area on its grid, and the worker's route rule on any water mask."""

    def __init__(self, area: areas.Area) -> None:
        self.area = area
        self.in_area = area.in_area()
        hub = area.spec.hub
        row, col = area.pixel(*areas.water_access(hub))
        self.hub = (row, col, hub.radius_m)
        self.targets = [area.pixel(*areas.water_access(c)) for c in area.spec.communities]

    def status(self, water: np.ndarray, valid: np.ndarray) -> dict[str, list]:
        """Community status with the worker's route rule on a water mask (no low-water rule)."""
        m, px = self.area.spec.method, self.area.grid.pixel_m
        routes = connectivity(
            water, valid, px, Hub(*self.hub), self.targets, m.widths_m, m.access_radius_m, m.safe_width_m, self.in_area
        )
        return {c.id: status_of(r) for c, r in zip(self.area.spec.communities, routes, strict=True)}


def pass_record(p: dict, a: PassAssessment) -> dict:
    """What the exam keeps of a pass's assessment (everything but the rasters)."""
    return {
        "id": p["id"],
        "date": p["date"],
        "evaluated": a.evaluated,
        "coverage": a.coverage,
        "water_km2": a.water_km2,
        "narrow_km2": a.narrow_km2,
        "vegetated_km2": a.vegetated_km2,
        "threshold": dataclasses.asdict(a.threshold),
        "river_level_cm": a.river_level_cm,
        "low_water": a.low_water,
        "unverified_route": list(a.unverified_route),
        "hub_link": None if a.hub_link is None else status_of(a.hub_link),
        "status": {c.community_id: status_of(c.route) for c in a.communities},
        "seconds": a.seconds,
    }


def save_images(a: PassAssessment, folder: str) -> None:
    """The pass's water classes and filtered HH as PNG, for the manual review."""
    from worker.adapters.imaging.arrays import to_array

    os.makedirs(folder, exist_ok=True)
    codes = to_array(a.rasters["water"])
    palette = {WaterClass.DRY: (40, 60, 30, 255), WaterClass.WIDE: (30, 90, 220, 255),
               WaterClass.NARROW: (120, 200, 255, 255), WaterClass.VEGETATED: (60, 200, 60, 255),
               WaterClass.SENTINEL1: (196, 120, 255, 255),
               WaterClass.SENTINEL1_IN_GAP: (196, 120, 255, 255)}  # fmt: skip
    rgba = np.zeros((*codes.shape, 4), np.uint8)
    for code, colour in palette.items():
        rgba[codes == code] = colour
    Image.fromarray(rgba).save(os.path.join(folder, "water.png"), optimize=True)
    if "radar" in a.rasters:
        db = to_array(a.rasters["radar"]).astype(np.float32)
        grey = np.nan_to_num((np.clip(db, -25.0, 0.0) + 25.0) / 25.0 * 255.0, nan=0.0).astype(np.uint8)
        Image.fromarray(grey).save(os.path.join(folder, "radar.png"), optimize=True)


def source_votes(s2: dict, refs: dict, statics: dict | None) -> list[dict]:
    """Votes of every reference of a pass, each with its blind spots removed."""
    blind = None if statics is None else static_layers.optical_blind(statics["worldcover"])
    out = [consensus.votes("sentinel2", "optical", s2["water"], s2["valid"] & ~s2["water"], blind)]
    for product, ref in refs.items():
        if ref is not None:
            family = opera.PRODUCTS[product]["family"]
            out.append(
                consensus.votes(product, family, ref["water"], ref["land"], blind if family == "optical" else None)
            )
    return out


def level_change_cm(series: dict | None, date_a: str, date_b: str) -> float | None:
    """River level on date_a minus on date_b (cm), None when either is unknown."""
    a = gauges.level_on(series, dt.date.fromisoformat(date_a))
    b = gauges.level_on(series, dt.date.fromisoformat(date_b))
    return None if a is None or b is None else round(a - b, 1)


def _count(items: list[dict], key: str) -> dict:
    out: dict[str, int] = {}
    for it in items:
        out[it[key]] = out.get(it[key], 0) + 1
    return out


def _pool(dst: dict, counts: dict) -> dict:
    for k, v in counts.items():
        dst[k] = dst.get(k, 0) + v
    return dst


class Context:
    """Everything the reference scoring of a pass needs besides the pass itself."""

    def __init__(self, area, exam, cache_dir, gauge_series=None, statics=None, review_list=(), crosscheck_list=(),
                 token=None, s2_reference=None, opera_reference=None):  # fmt: skip
        self.area, self.exam, self.cache_dir = area, exam, cache_dir
        self.geometry = Geometry(area)
        self.occurrence = area.occurrence()
        self.gauge_series, self.statics = gauge_series, statics
        self.review_list, self.crosscheck_list = list(review_list), list(crosscheck_list)
        self.known_as = reviews.aliases(area.properties)
        self.token = token
        self.s2_reference = s2_reference or optical.reference_for_pass
        self.opera_reference = opera_reference or opera.reference_for_pass


class ReferenceSection:
    """Every evaluated pass against the consensus of the references of exam["references"], with the causes of every
    disagreement and the places to review, and NISAR against Sentinel-1 where the pass had scenes (not scored)."""

    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self.rows, self.cases, self.status_pooled, self.undecided = [], [], [], 0
        self.x_rows, self.x_cases = [], []
        self.pooled = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        self.pooled_s2 = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        self.width_pooled, self.false_pooled, self.source_pooled = {}, {}, {}
        self.cause_pooled = {"commission": {}, "omission": {}}

    def _opera(self, date: str) -> dict:
        ctx, a = self.ctx, self.ctx.area
        out = {}
        for product, cfg in ctx.exam.get("references", {}).items():
            if product not in opera.PRODUCTS:
                continue
            try:
                out[product] = ctx.opera_reference(product, a.id, a.grid, date, ctx.geometry.in_area, ctx.cache_dir,
                                                   cfg["max_days"], ctx.token)  # fmt: skip
            except Exception as e:  # network, token, rasterio: the pass is scored without this product
                log.warning("%s skipped for %s: %s", product, date, e)
                out[product] = None
        return out

    def add(self, p: dict, a: PassAssessment) -> None:
        if not a.evaluated:
            return
        ctx, area, geo = self.ctx, self.ctx.area, self.ctx.geometry
        rules, crules = ctx.exam["optical"], ctx.exam["causes"]
        px, km2 = area.grid.pixel_m, area.grid.pixel_km2
        in_area = geo.in_area
        s2 = ctx.s2_reference(area.id, area.grid, p["date"], in_area, ctx.cache_dir, rules["max_days"],
                              rules["min_clear"])  # fmt: skip
        if s2 is None:
            log.info("%s: no clear Sentinel-2 date, not scored", p["id"])
            return
        refs = self._opera(p["date"])
        votes = source_votes(s2, refs, ctx.statics)
        cons = consensus.combine(votes, in_area)
        layers = water_layers(a.rasters["water"])
        nisar, nvalid = layers["water"], layers["valid"]
        vegetated = layers["vegetated"] if layers["vegetated"].any() else None
        hh = full_resolution(a.rasters.get("radar"), area.grid)
        view = None
        if "sentinel1" in a.rasters and a.sentinel1 is not None:
            view = worker_s1.decode(a.rasters["sentinel1"], a.sentinel1.dates, area.grid)
        # the water the routes used: NISAR water less what Sentinel-1 showed to be mud (low-water rule)
        route, _, _ = low_water_route(nisar, ctx.occurrence, a.river_level_cm, area.spec.method.low_water, px, view)
        common = nvalid & (cons["water"] | cons["land"]) & in_area
        w = water_scores(nisar, cons["water"], common, px)
        w_s2 = water_scores(nisar, s2["water"], nvalid & s2["valid"] & in_area, px)

        decided, _, _ = consensus.status_bounds(geo.status, cons)
        ref_st = {cid: r for cid, r in decided.items() if r is not None}
        pred = {c.community_id: status_of(c.route) for c in a.communities}
        undecided = [cid for cid, r in decided.items() if r is None and pred.get(cid) and pred[cid][0] != NO_DATA]
        st = status_scores(pred, ref_st, [c.id for c in area.spec.communities], area.spec.method.access_radius_m)
        s1_ref = refs.get("dswx_s1")
        level_cm = level_change_cm(ctx.gauge_series, p["date"], s2["date"])
        cond = causes.conditions(
            {
                "ref_water": cons["water"],
                "ref_known": cons["known"],
                "nisar_valid": nvalid,
                "in_area": in_area,
                "hh": hh,
                "strong_db": a.threshold.strong_db,
                "weak_db": a.threshold.weak_db,
                "cloudy": s2.get("cloudy"),
                "occurrence": None if ctx.statics is None else ctx.statics["occurrence"],
                "worldcover": None if ctx.statics is None else ctx.statics["worldcover"],
                "vegetated": vegetated,
                "s1_vegetated": None if s1_ref is None else s1_ref["vegetated"],
                "level_change_cm": level_cm,
                "sentinel1_mud": nisar & ~route,
            },
            crules,
            px,
        )
        pix = {
            kind: causes.cause_counts(causes.pixel_causes(kind, mask, cond))
            for kind, mask in (
                ("commission", nisar & cons["land"] & common),
                ("omission", cons["water"] & ~nisar & common),
            )
        }
        s1_date = s1_ref["date"] if s1_ref is not None else (view.dates[0].isoformat() if view is not None else None)
        found = causes.cases(area, pred, ref_st, route, cons["water"], cond, geo.targets, geo.hub, s2["date"], s1_date,
                             crules["max_bridge_px"])  # fmt: skip
        reviews.attach(p["id"], found, ctx.review_list, ctx.known_as)
        for c in found:
            c["pass"] = p["id"]
        self.cases += found
        self.undecided += len(undecided)
        if view is not None:
            self._crosscheck(p, a, view, pred, nisar, nvalid, hh, vegetated, s2["date"])
        agree = consensus.agreement_by_source(votes, cons)
        for name, ag in agree.items():
            sp = self.source_pooled.setdefault(
                name, {"family": ag["family"], "passes": 0, "voted_px": 0, "agree_px": 0}
            )
            sp["passes"] += 1
            sp["voted_px"] += ag["voted_px"]
            sp["agree_px"] += round((ag["agrees_share"] or 0) * ag["voted_px"])
        self.pooled = add_counts(self.pooled, w["counts"])
        self.pooled_s2 = add_counts(self.pooled_s2, w_s2["counts"])
        self.status_pooled.append(st)
        for k, v in w["recall_by_width"].items():
            hit = 0 if v["recall"] is None else round(v["recall"] * v["pixels"])
            self.width_pooled[k] = add_counts(self.width_pooled.get(k, {}), {"hit": hit, "n": v["pixels"]})
        for k, v in w["false_water"].items():
            bad = 0 if v["rate"] is None else round(v["rate"] * v["pixels"])
            self.false_pooled[k] = add_counts(self.false_pooled.get(k, {}), {"bad": bad, "n": v["pixels"]})
        for kind, counts in pix.items():
            _pool(self.cause_pooled[kind], counts)
        self.rows.append(
            {
                "pass": p["id"],
                "s2_date": s2["date"],
                "days_apart": s2["days_apart"],
                "clear_share": s2["clear_share"],
                "sources": {
                    name: None
                    if r is None
                    else {"date": r["date"], "days_apart": r["days_apart"], "coverage": r["coverage"]}
                    for name, r in refs.items()
                },
                "source_agreement": agree,
                "consensus": {
                    "known_km2": round(float(cons["known"].sum()) * km2, 1),
                    "disputed_km2": round(float(cons["disputed"].sum()) * km2, 3),
                    "two_families_share": ratio(
                        int((cons["families"] >= 2).sum()), int((cons["water"] | cons["land"]).sum())
                    ),
                },
                "level_change_cm": level_cm,
                "backscatter": hh is not None,
                "water": w,
                "water_s2_only": {k: w_s2[k] for k in ("iou", "precision", "recall")},
                "status": st,
                "undecided": undecided,
                "pixel_causes": pix,
                "cases": len(found),
            }
        )
        log.info(
            "%s vs consensus (S2 %s, %s): IoU %s, status agreement %s, %d cases, %d undecided",
            p["id"], s2["date"], ", ".join(k for k, r in refs.items() if r) or "no OPERA", w["iou"], st["agreement"],
            len(found), len(undecided),
        )  # fmt: skip

    def _crosscheck(self, p, a, view, pred, nisar, nvalid, hh, vegetated, s2_date) -> None:
        ctx, area, geo = self.ctx, self.ctx.area, self.ctx.geometry
        crules = ctx.exam["causes"]
        # the cause rules with Sentinel-1 in the role of the reference, without the ones about the optical scene
        xcond = causes.conditions(
            {
                "ref_water": view.water,
                "ref_known": view.seen,
                "nisar_valid": nvalid,
                "in_area": geo.in_area,
                "hh": hh,
                "strong_db": a.threshold.strong_db,
                "weak_db": a.threshold.weak_db,
                "occurrence": None if ctx.statics is None else ctx.statics["occurrence"],
                "worldcover": None if ctx.statics is None else ctx.statics["worldcover"],
                "vegetated": vegetated,
            },
            crules,
            area.grid.pixel_m,
        )
        found = crosscheck.pass_cases(area, pred, geo.status(nisar, nvalid), geo.status(view.water, view.seen), nisar,
                                      view.water, xcond, geo.targets, geo.hub, s2_date, view.dates[0].isoformat(),
                                      crules["max_bridge_px"])  # fmt: skip
        reviews.attach(p["id"], found, ctx.crosscheck_list, ctx.known_as)
        for c in found:
            c["pass"] = p["id"]
        self.x_cases += found
        agreement = dataclasses.asdict(a.sentinel1)
        agreement["dates"] = [d.isoformat() for d in a.sentinel1.dates]
        self.x_rows.append({"pass": p["id"], **agreement, "status_cases": len(found)})

    def result(self) -> dict:
        ctx = self.ctx
        n = sum(s["n"] for s in self.status_pooled)
        kappas = [s["kappa"] for s in self.status_pooled if s["kappa"] is not None]
        summary = {
            "passes": len(self.rows),
            "px_m": ctx.area.grid.pixel_m,
            **rates(self.pooled),
            "s2_only": rates(self.pooled_s2),
            "recall_by_width": {k: ratio(v["hit"], v["n"]) for k, v in self.width_pooled.items()},
            "false_water": {k: ratio(v["bad"], v["n"]) for k, v in self.false_pooled.items()},
            "status_pairs": n,
            "status_agreement": ratio(sum(round((s["agreement"] or 0) * s["n"]) for s in self.status_pooled), n),
            "status_kappa_mean": round(float(np.mean(kappas)), 4) if kappas else None,
            "false_route": sum(s["false_route"] for s in self.status_pooled),
            "overconfident": sum(s["overconfident"] for s in self.status_pooled),
            "false_isolated": sum(s["false_isolated"] for s in self.status_pooled),
            "undecided": self.undecided,
            "sources": {
                k: {**v, "agrees_share": ratio(v["agree_px"], v["voted_px"])} for k, v in self.source_pooled.items()
            },
            "pixel_causes": self.cause_pooled,
            "pixel_families": {k: causes.by_family(v) for k, v in self.cause_pooled.items()},
            "case_causes": _count(self.cases, "cause"),
            "case_families": _count(self.cases, "family"),
            "reviews": reviews.summary(self.cases),
            "review_needed": sum(1 for c in self.cases if c["review"]),
        }
        communities = ctx.area.spec.communities
        found_sites = causes.sites(self.cases, communities)
        summary["sites"] = len(found_sites)
        summary["sites_to_review"] = sum(1 for s in found_sites if s["review"])
        x_sites = causes.sites(self.x_cases, communities)
        return {
            "rules": {
                "optical": ctx.exam["optical"],
                "references": ctx.exam.get("references", {}),
                "causes": ctx.exam["causes"],
            },
            "summary": summary,
            "passes": self.rows,
            "cases": self.cases,
            "sites": found_sites,
            "crosscheck": {
                "summary": crosscheck.summary(self.x_rows, self.x_cases, x_sites),
                "passes": self.x_rows,
                "cases": self.x_cases,
                "sites": x_sites,
            },
        }


def gauge_section(passes: list[dict], series: dict | None, access_m: float) -> dict:
    """Rank correlation of the record with the river level: detected water should rise with it (rho > 0) and the
    communities that lost their route should fall with it (rho < 0)."""
    if not series:
        return {"available": False}
    rows = []
    for p in passes:
        if not p["evaluated"]:
            continue
        lost = sum(1 for r in p["status"].values() if r[0] == ISOLATED and r[2] is not None and r[2] <= access_m)
        level = gauges.level_on(series, dt.date.fromisoformat(p["date"]))
        rows.append({"pass": p["id"], "level_cm": level, "water_km2": p["water_km2"], "lost_route": lost})
    levels = [r["level_cm"] for r in rows]
    return {
        "available": True,
        "source": series["source"],
        "passes": rows,
        "water_vs_level": spearman(levels, [r["water_km2"] for r in rows]),
        "lost_route_vs_level": spearman(levels, [r["lost_route"] for r in rows]),
    }


def field_section(passes: list[dict], communities, truth: dict, known_as: dict[str, set[str]]) -> dict:
    """Field and report checks (exam/ground_truth.json) against the record. A check names its community by id (any id
    it was known by) or by name."""
    by_name = {fold(c.name): c for c in communities}
    by_id = {alias: c for c in communities for alias in known_as.get(c.id, {c.id})}
    rows = []
    for t in truth.get("checks", []):
        c = by_id.get(t.get("community_id")) or by_name.get(fold(t["community"]))
        row = {"community": t["community"], "expected": t["expected"], "kind": t["kind"], "source": t["source"],
               "found": c is not None, "passes": []}  # fmt: skip
        if c is not None:
            for p in passes:
                if not p["evaluated"] or not (t["from"] <= p["date"] <= t["to"]):
                    continue
                code = (p["status"].get(c.id) or [NO_DATA])[0]
                if code not in JUDGED:
                    continue
                ok = code in LINKED if t["expected"] == "linked" else code == ISOLATED
                row["passes"].append({"pass": p["id"], "status": code, "correct": ok})
        rows.append(row)
    judged = [x for r in rows for x in r["passes"]]
    by_kind: dict[str, dict] = {}
    for r in rows:
        k = by_kind.setdefault(r["kind"], {"checks": 0, "judged": 0, "correct": 0})
        k["checks"] += 1
        k["judged"] += len(r["passes"])
        k["correct"] += sum(x["correct"] for x in r["passes"])
    return {"checks": rows, "by_kind": by_kind, "correct_share": ratio(sum(x["correct"] for x in judged), len(judged))}


def scorecard(result: dict) -> dict:
    """The headline numbers of one result, the ones the history index shows."""
    syn = result["synthetic"]
    ref = (result.get("reference") or {}).get("summary", {})
    gauge, field = result.get("gauge", {}), result.get("field", {})
    xc = ((result.get("reference") or {}).get("crosscheck") or {}).get("summary", {})
    return {
        "synthetic_correct_share": syn["correct_share"],
        "synthetic_dangerous": syn["totals"]["dangerous"],
        "synthetic_conservative": syn["totals"]["conservative"],
        "optical_iou": ref.get("iou"),
        "optical_recall_narrow": (ref.get("recall_by_width") or {}).get("narrow_lt60m"),
        "optical_false_water_shore": (ref.get("false_water") or {}).get("shore"),
        "status_agreement": ref.get("status_agreement"),
        "false_route": ref.get("false_route"),
        "false_isolated": ref.get("false_isolated"),
        "gauge_rho_lost_route": (gauge.get("lost_route_vs_level") or {}).get("rho"),
        "field_correct_share": field.get("correct_share"),
        "status_undecided": ref.get("undecided"),
        "review_needed": ref.get("review_needed"),
        "false_route_confirmed": ((ref.get("reviews") or {}).get("false_route") or {}).get("confirmed"),
        "sentinel1_agreement": xc.get("agreement"),
        "crosscheck_sites": xc.get("sites"),
    }


def run_real(
    area,
    exam,
    cache_dir,
    label,
    truth,
    review_list,
    crosscheck_list,
    token,
    analyzer,
    inputs=None,
    statics_loader=static_layers.load,
    passes=None,
    gauge_series="cache",
) -> dict:
    """The real record: every exam pass judged by the worker and scored as it comes, so only one pass's rasters are in
    memory at a time."""
    passes = passes or nisar.frozen_passes(area.id, area.grid.bbox, exam["passes"], cache_dir)
    if gauge_series == "cache":
        first, last = (dt.date.fromisoformat(passes[i]["date"]) for i in (0, -1))
        gauge_series = gauges.series_for(
            area.file, cache_dir, first - dt.timedelta(days=10), last + dt.timedelta(days=10)
        )
    statics = None
    try:
        statics = statics_loader(area.id, area.grid, cache_dir)
    except Exception as e:  # rasterio and GDAL raise their own error types: run on without the static maps
        log.warning("static maps skipped: %s", e)
    ctx = Context(area, exam, cache_dir, gauge_series, statics, review_list, crosscheck_list, token)
    section = ReferenceSection(ctx)
    inputs = inputs or Inputs(cache_dir, token)
    records, skipped = [], []
    for i, p in enumerate(passes, 1):
        log.info("pass %d/%d: %s", i, len(passes), p["id"])
        try:
            job, rasters = inputs.assess_pass(area, p, gauge_series)
        except NoGranule as e:
            log.warning("%s, skipped", e)
            skipped.append({"pass": p["id"], "reason": "no HH granule reaches the area"})
            continue
        a = analyzer.assess(job, rasters)
        records.append(pass_record(p, a))
        save_images(a, os.path.join(cache_dir, "runs", area.id, label, p["id"]))
        section.add(p, a)
    access_m = area.spec.method.access_radius_m
    return {
        "passes": records,
        "skipped_passes": skipped,
        "reference": section.result(),
        "gauge": gauge_section(records, gauge_series, access_m),
        "field": field_section(records, area.spec.communities, truth, ctx.known_as),
    }


def run(
    label: str,
    cache_dir: str,
    exam_path: str | None = None,
    history_dir: str = HISTORY_DIR,
    areas_dir: str = areas.AREAS_DIR,
    skip_real: bool = False,
    now: dt.datetime | None = None,
    analyzer=None,
    token=earthdata_token,
) -> tuple[dict, str, str]:
    """Run the whole exam and write its result to history_dir. Returns (result, json path, markdown path)."""
    exam_dir = os.path.dirname(exam_path) if exam_path else EXAM_DIR
    exam = load_json(exam_path or os.path.join(EXAM_DIR, "exam.json"))
    area = areas.load(exam["area"], areas_dir)
    analyzer = analyzer or RadarPassAnalyzer()
    commit, dirty = git_state()
    now = now or dt.datetime.now(dt.UTC)
    skip = ("communities", "circle", "hub", "river", "gauge", "name", "country", "step_deg", "bbox")
    result = {
        "exam_version": exam["version"],
        "label": label,
        "created_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "dirty": dirty,
        "area": area.id,
        "method": {k: v for k, v in area.file.items() if k not in skip},
    }
    log.info("synthetic scenes")
    result["synthetic"] = synthetic.run(area.file, exam["synthetic"]["looks"], exam["synthetic"]["seeds"], analyzer)
    if not skip_real:
        log.info("real record (%d passes)", len(exam["passes"]))
        real = run_real(
            area,
            exam,
            cache_dir,
            label,
            load_json(os.path.join(exam_dir, "ground_truth.json")),
            reviews.load(os.path.join(exam_dir, "reviews.json")),
            crosscheck.load_reviews(os.path.join(exam_dir, "crosscheck_reviews.json")),
            token(),
            analyzer,
        )
        result.update(real)
    result["scorecard"] = scorecard(result)
    stem = f"{now.strftime('%Y%m%dT%H%M%SZ')}_{label}"
    json_path = os.path.join(history_dir, stem + ".json")
    md_path = os.path.join(history_dir, stem + ".md")
    save_json(json_path, result)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(report.markdown(result))
    report.update_index(history_dir)
    return result, json_path, md_path
