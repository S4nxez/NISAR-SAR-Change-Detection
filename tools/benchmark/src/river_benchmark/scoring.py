"""Pure scoring functions of the exam: water mask agreement, community status agreement, rank correlation.

A community status is a (status, bottleneck_m, distance_to_water_m) triple, status one of the worker's RouteStatus
values ("connected", "at_risk", "isolated", "no_data").
"""

import math

import numpy as np
from scipy import ndimage, stats
from worker.adapters.imaging.water import disk, width_mask
from worker.domain.passes import RouteResult, RouteStatus

CONNECTED, AT_RISK, ISOLATED, NO_DATA = (s.value for s in RouteStatus)
LINKED = (CONNECTED, AT_RISK)
JUDGED = (CONNECTED, AT_RISK, ISOLATED)
SHORE_M = 100.0  # commission within this distance of reference water is a shoreline error, beyond it a far one


def status_of(route: RouteResult) -> list:
    """A worker route as the exam stores it: [status, bottleneck_m, distance_to_water_m]."""
    return [route.status.value, route.bottleneck_m, route.distance_to_water_m]


def confusion(pred: np.ndarray, ref: np.ndarray, mask: np.ndarray) -> dict[str, int]:
    """Pixel counts {tp, fp, fn, tn} of a predicted against a reference boolean mask, inside `mask`."""
    p, r = pred[mask], ref[mask]
    return {"tp": int((p & r).sum()), "fp": int((p & ~r).sum()), "fn": int((~p & r).sum()), "tn": int((~p & ~r).sum())}


def add_counts(a: dict, b: dict) -> dict:
    return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b)}


def ratio(num, den):
    return None if den == 0 else round(num / den, 4)


def rates(c: dict) -> dict:
    """IoU, F1, precision and recall of the positive class from confusion counts (None when undefined)."""
    tp, fp, fn = c["tp"], c["fp"], c["fn"]
    return {
        "iou": ratio(tp, tp + fp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
    }


def width_strata(ref_water: np.ndarray, px_m: float) -> dict[str, np.ndarray]:
    """Reference water split by channel width: narrow (< 60 m), medium (60-200 m) and wide (>= 200 m), with the width
    rule the worker uses for its own channels."""
    inside_m = ndimage.distance_transform_edt(ref_water) * px_m
    w60 = channels_wider_than(ref_water, inside_m, 60.0, px_m)
    w200 = channels_wider_than(ref_water, inside_m, 200.0, px_m)
    return {"narrow_lt60m": ref_water & ~w60, "medium_60_200m": w60 & ~w200, "wide_ge200m": w200}


def channels_wider_than(water: np.ndarray, inside_m: np.ndarray, width_m: float, px_m: float) -> np.ndarray:
    """Every water pixel of the channels at least width_m wide, banks included: the worker's width_mask keeps only
    their centre line, which is grown back here to the channel (a pixel within half the width of it)."""
    core = width_mask(water, inside_m, width_m, px_m)
    return water & ndimage.binary_dilation(core, structure=disk(width_m / 2.0 / px_m + 1))


def water_scores(pred: np.ndarray, ref: np.ndarray, common: np.ndarray, px_m: float) -> dict:
    """Agreement of a predicted water mask with a reference one on the pixels both cover (`common`): overall counts
    and rates, recall per reference width class, and commission near and far from the shore."""
    c = confusion(pred, ref, common)
    out = {"counts": c, **rates(c), "recall_by_width": {}}
    for name, stratum in width_strata(ref, px_m).items():
        m = common & stratum
        out["recall_by_width"][name] = {"pixels": int(m.sum()), "recall": ratio(int((pred & m).sum()), int(m.sum()))}
    near = ndimage.distance_transform_edt(~ref) * px_m <= SHORE_M
    land = common & ~ref
    out["false_water"] = {
        "shore": {
            "pixels": int((land & near).sum()),
            "rate": ratio(int((pred & land & near).sum()), int((land & near).sum())),
        },
        "far": {
            "pixels": int((land & ~near).sum()),
            "rate": ratio(int((pred & land & ~near).sum()), int((land & ~near).sum())),
        },
    }
    return out


def cohen_kappa(pairs: list[tuple], labels) -> float | None:
    """Cohen's kappa of (predicted, reference) label pairs; None with no pairs or no chance disagreement."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    pe = sum((sum(a == k for a, _ in pairs) / n) * (sum(b == k for _, b in pairs) / n) for k in labels)
    return None if pe >= 1 else round((po - pe) / (1 - pe), 4)


def inland_in_both(a, b, access_m: float) -> bool:
    """No water within the access radius on either side: the community does not depend on the river then."""
    return all(r[2] is not None and r[2] > access_m for r in (a, b))


def status_scores(pred: dict, ref: dict, ids, access_m: float) -> dict:
    """Community status of one pass against a reference status (both {id: status triple}). Only communities both judge
    (no no_data) and that are not inland in both count.
      false_route     the method shows a route (connected or at risk) the reference does not have: the dangerous error
      overconfident   connected where the reference only finds a narrow route (at risk)
      false_isolated  no route where the reference has one: the safe-side error
    """
    pairs, matrix = [], {p: {r: 0 for r in JUDGED} for p in JUDGED}
    for cid in ids:
        a, b = pred.get(cid), ref.get(cid)
        if not a or not b or a[0] not in JUDGED or b[0] not in JUDGED or inland_in_both(a, b, access_m):
            continue
        pairs.append((a[0], b[0]))
        matrix[a[0]][b[0]] += 1
    n = len(pairs)
    ref_iso = sum(r == ISOLATED for _, r in pairs)
    return {
        "n": n,
        "agreement": ratio(sum(p == r for p, r in pairs), n),
        "kappa": cohen_kappa(pairs, JUDGED),
        "false_route": sum(p in LINKED and r == ISOLATED for p, r in pairs),
        "overconfident": sum(p == CONNECTED and r == AT_RISK for p, r in pairs),
        "false_isolated": sum(p == ISOLATED and r in LINKED for p, r in pairs),
        "isolated_recall": ratio(sum(p == r == ISOLATED for p, r in pairs), ref_iso),
        "matrix_pred_by_ref": matrix,
    }


def spearman(x, y) -> dict:
    """Spearman rank correlation {rho, n} (rho None with fewer than 3 pairs or a constant series)."""
    pairs = [(a, b) for a, b in zip(x, y, strict=True) if a is not None and b is not None]
    if len(pairs) < 3 or len({a for a, _ in pairs}) < 2 or len({b for _, b in pairs}) < 2:
        return {"rho": None, "n": len(pairs)}
    rho = stats.spearmanr([a for a, _ in pairs], [b for _, b in pairs]).statistic
    return {"rho": None if math.isnan(rho) else round(float(rho), 4), "n": len(pairs)}


def grade(expected: str, status: str) -> str:
    """Grade of one synthetic community status against what the scene allows:
      expected "connected"  correct only when connected; at_risk or isolated is a conservative miss
      expected "narrow"     channel narrower than the safe width: at_risk or isolated are correct (going the safe way
                            is accepted), connected is dangerous
      expected "isolated"   no navigable route (blocked by vegetation or mud): isolated is correct, any route is
                            dangerous
    Returns "correct", "conservative", "dangerous" or "no_data"."""
    if status not in JUDGED:
        return "no_data"
    if expected == "connected":
        return "correct" if status == CONNECTED else "conservative"
    if expected == "narrow":
        return "dangerous" if status == CONNECTED else "correct"
    if expected == "isolated":
        return "correct" if status == ISOLATED else "dangerous"
    raise ValueError(f"unknown expectation {expected!r}")
