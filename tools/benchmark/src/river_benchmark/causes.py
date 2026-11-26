"""Why the method and the reference disagree, and which disagreements a person has to look at.

Two levels:

- **Pixels**: every pixel where the NISAR water mask and the reference consensus disagree gets the first cause, in a
  fixed order, whose rule it meets (CAUSES). Commission = NISAR water on reference land; omission = reference water
  NISAR misses.
- **Cases**: every community and pass whose status differs from the reference. The pixels responsible are the fewest
  disputed pixels a route has to cross (`bridge_pixels`): for a route the reference does not have, the NISAR water
  pixels the reference calls land that the cheapest route between the hub and the community uses; for a route NISAR
  misses, the reference water pixels NISAR calls land. The case takes the most common cause of those pixels, a
  location (the culprit pixel closest to their centre) and links to look at it in the Copernicus Browser.
- **Places** (`sites`): cases of the same side whose culprits lie close together, named after the nearest community:
  the unit of the manual review (docs/river-monitor-benchmark.md, "Manual review").

The rules are evidence, not proof: the cases flagged `review` are the ones a person has to check.
"""

import numpy as np
from scipy import ndimage
from worker.adapters.imaging.water import EIGHT_NEIGHBOURS, disk, width_mask

from river_benchmark.area import Area, distance_m, water_access
from river_benchmark.consensus import shore_band
from river_benchmark.references.static_layers import NO_DATA, optical_blind
from river_benchmark.scoring import AT_RISK, CONNECTED, ISOLATED, LINKED, inland_in_both, width_strata
from river_benchmark.scoring import NO_DATA as NO_STATUS

FOUR_NEIGHBOURS = ndimage.generate_binary_structure(2, 1)

FAMILIES = {
    "reference": "the reference itself may be wrong",
    "timing": "the river changed between the pass and the reference",
    "processing": "a step of our processing",
    "resolution": "the 20 m grid cannot resolve it",
    "radar_physics": "L-band radar sees the surface differently from optical sensors",
    "unexplained": "no rule explains it",
}

# (cause, family, needs a person, applies to commission, applies to omission, meaning); the order is the priority
CAUSES = [
    ("sentinel1_mud", "radar_physics", True, False, True,
     "NISAR water left out of the routes at low water because Sentinel-1 saw mud there (ADR-007)"),
    ("cloud_edge", "reference", True, True, True,
     "near a cloud or cloud shadow of the Sentinel-2 scene: the optical reference may be wrong"),
    ("river_level_change", "timing", False, True, True,
     "seasonal ground, and the river level changed between the pass and the reference date"),
    ("swath_edge", "processing", True, True, True, "near the edge of the NISAR swath or a data gap"),
    ("narrow_channel", "resolution", False, False, True, "reference channel narrower than 60 m"),
    ("shore_mixed_pixel", "resolution", False, True, True,
     "within one pixel of the shore: a 20 m pixel holds both water and land"),
    ("vegetation", "radar_physics", False, False, True,
     "plants on the water (NISAR vegetated class, DSWx-S1 inundated vegetation or a WorldCover wetland): "
     "L-band double bounce, not open water"),
    ("threshold", "processing", False, True, True,
     "backscatter within the margin of the water threshold: a small change of threshold flips it"),
    ("smooth_ground", "radar_physics", True, True, False, "seasonal ground (bank, mud, sand) clearly dark in L-band"),
    ("wind_roughness", "radar_physics", False, False, True,
     "permanent water clearly brighter than the threshold: wind or rain roughens it"),
    ("unexplained", "unexplained", True, True, True, "no rule explains it"),
]  # fmt: skip
CODE = {c[0]: i + 1 for i, c in enumerate(CAUSES)}
NAME = {i + 1: c[0] for i, c in enumerate(CAUSES)}
FAMILY = {c[0]: c[1] for c in CAUSES}
NEEDS_REVIEW = {c[0]: c[2] for c in CAUSES}
MEANING = {c[0]: c[5] for c in CAUSES}

COPERNICUS_BROWSER = "https://browser.dataspace.copernicus.eu/"
SITE_MERGE_M = 1500  # cases whose culprit pixels lie closer than this are one place to look at
DANGEROUS = ("false_route", "overconfident")


def _distance_m(mask: np.ndarray, px_m: float) -> np.ndarray:
    """Distance (m) of every pixel to the nearest pixel of mask (inf when mask is empty)."""
    if not mask.any():
        return np.full(mask.shape, np.inf)
    return ndimage.distance_transform_edt(~mask) * px_m


def conditions(ctx: dict, rules: dict, px_m: float) -> dict[str, np.ndarray]:
    """Boolean maps of every rule (a rule whose inputs are missing is all False)."""
    shape = ctx["ref_water"].shape
    none = np.zeros(shape, bool)
    occ = ctx.get("occurrence")
    known_occ = none if occ is None else occ != NO_DATA
    s0, s1 = rules["seasonal_occurrence"]
    seasonal = none if occ is None else known_occ & (occ >= s0) & (occ < s1)
    permanent = none if occ is None else known_occ & (occ >= rules["permanent_occurrence"])
    cloudy = ctx.get("cloudy")
    level = ctx.get("level_change_cm")
    gaps = ~ctx["nisar_valid"] & ctx["in_area"]
    hh = ctx.get("hh")
    strong = ctx["strong_db"]
    weak = ctx.get("weak_db")
    weak = strong if weak is None else weak
    margin = rules["threshold_margin_db"]
    veg = none.copy()
    for k in ("vegetated", "s1_vegetated"):
        if ctx.get(k) is not None:
            veg |= ctx[k]
    if ctx.get("worldcover") is not None:
        veg |= optical_blind(ctx["worldcover"])
    mud = ctx.get("sentinel1_mud")
    with np.errstate(invalid="ignore"):
        return {
            "sentinel1_mud": none if mud is None else mud,
            "cloud_edge": none if cloudy is None else _distance_m(cloudy, px_m) <= rules["cloud_near_m"],
            "river_level_change": none if level is None or abs(level) < rules["level_change_cm"] else seasonal,
            "swath_edge": _distance_m(gaps, px_m) <= rules["swath_edge_m"],
            "shore_mixed_pixel": shore_band(ctx["ref_water"], ctx["ref_known"], rules["mixed_px"]),
            "narrow_channel": width_strata(ctx["ref_water"], px_m)["narrow_lt60m"],
            "vegetation": veg,
            "threshold_commission": none if hh is None else hh >= strong - margin,
            "threshold_omission": none if hh is None else hh < weak + margin,
            "smooth_ground": seasonal,
            "wind_roughness": none if hh is None else permanent & (hh >= weak + margin),
        }


def pixel_causes(kind: str, mask: np.ndarray, cond: dict) -> np.ndarray:
    """Cause code of every pixel of `mask` (0 elsewhere). kind: "commission" or "omission"."""
    codes = np.zeros(mask.shape, np.uint8)
    left = mask.copy()
    for name, _, _, com, om, _ in CAUSES:
        if not left.any():
            break
        if (kind == "commission" and not com) or (kind == "omission" and not om):
            continue
        if name == "unexplained":
            rule = left
        elif name == "threshold":
            rule = cond["threshold_commission" if kind == "commission" else "threshold_omission"]
        else:
            rule = cond[name]
        hit = left & rule
        codes[hit] = CODE[name]
        left &= ~hit
    return codes


def cause_counts(codes: np.ndarray) -> dict[str, int]:
    """{cause: pixels} of a code map, causes with no pixel left out."""
    n = np.bincount(codes.ravel(), minlength=len(CAUSES) + 1)
    return {NAME[i]: int(n[i]) for i in range(1, len(CAUSES) + 1) if n[i]}


def by_family(counts: dict[str, int]) -> dict[str, int]:
    out: dict[str, int] = {}
    for name, n in counts.items():
        out[FAMILY[name]] = out.get(FAMILY[name], 0) + n
    return out


def _box(mask: np.ndarray, pad: int = 1):
    rows = np.flatnonzero(mask.any(1))
    cols = np.flatnonzero(mask.any(0))
    return (
        slice(max(0, rows[0] - pad), min(mask.shape[0], rows[-1] + pad + 1)),
        slice(max(0, cols[0] - pad), min(mask.shape[1], cols[-1] + pad + 1)),
    )


def _dilate(mask: np.ndarray, structure) -> np.ndarray:
    """Binary dilation computed only around the mask's pixels (the arrays are large, the fronts small)."""
    out = np.zeros_like(mask)
    if mask.any():
        box = _box(mask)
        out[box] = ndimage.binary_dilation(mask[box], structure)
    return out


class BridgeSearch:
    """The fewest non-free pixels a route through `path` must cross from `starts` (0-1 breadth-first search: free
    pixels cost nothing, the others one each), searched once for every end: all the communities of a pass share the
    hub, the path and the free pixels, and only their ends differ. The search goes level by level only as far as the
    ends asked for need, and never beyond max_px."""

    def __init__(self, path, free, starts, structure=EIGHT_NEIGHBOURS, max_px=250):
        self.st = np.asarray(structure, bool)
        self.path, self.max_px = path, max_px
        self.free = free & path
        self.level = np.full(path.shape, -1, np.int32)
        self.reached = np.zeros(path.shape, bool)
        # every connected group of pixels of one level gets its own id; for the way back, each level keeps its
        # non-free pixels in row-major order with their group ids, those next to the level below apart (_back)
        self._group = np.zeros(path.shape, np.int32)
        self._groups = 0
        self._back: dict[int, tuple] = {}
        self._frontier = starts & path
        self._below = None
        self._k = 0
        self._lab = None

    def _done(self) -> bool:
        return self._k > self.max_px or not self._frontier.any()

    def _step(self) -> None:
        """Search the next level: the frontier and every free pixel connected to it."""
        if self._lab is None:
            self._lab, _ = ndimage.label(self.free, self.st)
        frontier, reached, lab = self._frontier, self.reached, self._lab
        touch = (frontier | _dilate(frontier, self.st)) & self.free & ~reached
        ids = np.unique(lab[touch])
        ids = ids[ids > 0]
        if ids.size:
            frontier = frontier | (np.isin(lab, ids) & ~reached)
        self.level[frontier] = self._k
        reached |= frontier
        if self._k > 0:
            self._index_level(frontier)
        self._below = frontier
        self._frontier = _dilate(frontier, self.st) & self.path & ~reached & ~self.free
        self._k += 1

    def _index_level(self, same) -> None:
        # the box has one pixel of margin around the level, so the dilation of the level below is exact on it
        box = _box(same)
        lab_k, n = ndimage.label(same[box], self.st)
        inside = lab_k > 0
        self._group[box][inside] = lab_k[inside] + self._groups
        self._groups += n
        seeds = same[box] & ~self.free[box]
        near = seeds & ndimage.binary_dilation(self._below[box], self.st)
        width = self.path.shape[1]

        def flat(mask):
            rr, cc = np.nonzero(mask)
            return (rr + box[0].start) * width + cc + box[1].start, lab_k[rr, cc] + self._groups - n

        self._back[self._k] = (flat(near), flat(seeds))

    def culprits(self, ends):
        """That set of pixels for a route to `ends` (bool array; empty when a free route exists), or None when no route
        exists or it needs more than max_px of them."""
        ends = ends & self.path
        if not ends.any():
            return None
        while not (self.reached & ends).any() and not self._done():
            self._step()
        level, st, shape = self.level, self.st, self.path.shape
        hit = np.flatnonzero((ends & self.reached).ravel())
        if not hit.size:
            return None
        cur = np.unravel_index(hit[np.argmin(level.ravel()[hit])], shape)
        culprits = np.zeros(shape, bool)
        while level[cur] > 0:
            k = level[cur]
            # the first non-free pixel of cur's group of level k next to level k - 1, else its first non-free pixel
            group = self._group[cur]
            (near, near_group), (seeds, seeds_group) = self._back[k]
            mine = near[near_group == group]
            if not mine.size:
                mine = seeds[seeds_group == group]
            s = np.unravel_index(mine[0], shape)
            culprits[s] = True
            nbr = None
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    r, c = s[0] + dr, s[1] + dc
                    if (
                        (dr or dc)
                        and st[dr + 1, dc + 1]
                        and 0 <= r < shape[0]
                        and 0 <= c < shape[1]
                        and 0 <= level[r, c] < k
                        and (nbr is None or level[r, c] > level[nbr])
                    ):
                        nbr = (r, c)
            if nbr is None:  # cannot happen for a pixel reached at level k > 0; stop rather than loop
                break
            cur = nbr
        return culprits


def bridge_pixels(path, free, starts, ends, structure=EIGHT_NEIGHBOURS, max_px=250):
    """BridgeSearch for a single end."""
    return BridgeSearch(path, free, starts, structure, max_px).culprits(ends)


def disk_mask(shape, row: int, col: int, radius_px: float) -> np.ndarray:
    out = np.zeros(shape, bool)
    k = disk(radius_px)
    r = k.shape[0] // 2
    a0, b0 = max(0, row - r), max(0, col - r)
    a1, b1 = min(shape[0], row + r + 1), min(shape[1], col + r + 1)
    if a1 > a0 and b1 > b0:
        out[a0:a1, b0:b1] = k[a0 - (row - r) : a1 - (row - r), b0 - (col - r) : b1 - (col - r)]
    return out


def case_kind(pred: str, ref: str) -> str | None:
    """Kind of a status disagreement, or None when they agree."""
    if pred == ref:
        return None
    if pred in LINKED and ref == ISOLATED:
        return "false_route"
    if pred == ISOLATED and ref in LINKED:
        return "false_isolated"
    if pred == CONNECTED and ref == AT_RISK:
        return "overconfident"
    return "underconfident"


def case_masks(kind: str, nisar: np.ndarray, ref: np.ndarray, px_m: float, safe_m: float):
    """(path, free, structure, pixel kind) of the route search behind one kind of case."""
    if kind == "false_route":
        return nisar, nisar & ref, EIGHT_NEIGHBOURS, "commission"
    if kind == "false_isolated":
        return ref, ref & nisar, EIGHT_NEIGHBOURS, "omission"
    inside_n = ndimage.distance_transform_edt(nisar) * px_m
    inside_r = ndimage.distance_transform_edt(ref) * px_m
    wide_n, wide_r = width_mask(nisar, inside_n, safe_m, px_m), width_mask(ref, inside_r, safe_m, px_m)
    if kind == "overconfident":
        return wide_n, wide_n & wide_r, FOUR_NEIGHBOURS, "commission"
    return wide_r, wide_r & wide_n, FOUR_NEIGHBOURS, "omission"


def central_pixel(mask: np.ndarray) -> tuple[int, int]:
    """(row, col) of the pixel of mask closest to the centre of its pixels: the centre itself can fall on the bank
    between two stretches of culprit pixels, where a person checking the link would see nothing wrong."""
    rr, cc = np.nonzero(mask)
    k = int(np.argmin((rr - rr.mean()) ** 2 + (cc - cc.mean()) ** 2))
    return int(rr[k]), int(cc[k])


def explain_case(kind: str, culprits, nisar, ref, cond) -> tuple[str, dict]:
    """(cause, {cause: pixels}) of one case from its culprit pixels."""
    if culprits is None:
        return "unexplained", {}
    if not culprits.any():
        # the route exists without disputed pixels at this width: the width rule decides it
        return "narrow_channel", {}
    pkind = "commission" if kind in DANGEROUS else "omission"
    disputed = culprits & ((nisar & ~ref) if pkind == "commission" else (ref & ~nisar))
    if not disputed.any():
        return "narrow_channel", {"narrow_channel": int(culprits.sum())}
    counts = cause_counts(pixel_causes(pkind, disputed, cond))
    return max(counts.items(), key=lambda kv: (kv[1], -CODE[kv[0]]))[0], counts


def copernicus_link(lon: float, lat: float, date: str, dataset: str, layer: str | None = None, zoom: int = 15) -> str:
    """Copernicus Browser (free; an account unlocks more tools) at a place and date."""
    url = (
        f"{COPERNICUS_BROWSER}?zoom={zoom}&lat={lat:.5f}&lng={lon:.5f}&themeId=DEFAULT-THEME"
        f"&datasetId={dataset}&fromTime={date}T00%3A00%3A00.000Z&toTime={date}T23%3A59%3A59.999Z"
    )
    return url + (f"&layerId={layer}" if layer else "")


def review_links(lon: float, lat: float, s2_date: str, s1_date: str | None = None) -> dict[str, str]:
    links = {
        "sentinel2": copernicus_link(lon, lat, s2_date, "S2_L2A_CDAS", "1_TRUE_COLOR"),
        "openstreetmap": f"https://www.openstreetmap.org/?mlat={lat:.5f}&mlon={lon:.5f}#map=15/{lat:.5f}/{lon:.5f}",
    }
    if s1_date:
        links["sentinel1"] = copernicus_link(lon, lat, s1_date, "S1_CDAS_IW_VVVH")
    return links


def nearest_community(lon: float, lat: float, communities) -> tuple[str | None, float | None]:
    """(name, distance in m) of the community closest to a point."""
    best = None
    for c in communities:
        d = distance_m(lon, lat, *water_access(c))
        if best is None or d < best[1]:
            best = (c.name, d)
    return best or (None, None)


def sites(found: list[dict], communities, merge_m: float = SITE_MERGE_M) -> list[dict]:
    """Cases grouped into the places to look at: cases of the same side (dangerous: false route or overconfident;
    safe: false isolated or underconfident) whose culprit locations are within merge_m of one another (single linkage).
    Each place is named after the nearest community, lists every community and pass it explains and keeps the links of
    each pass. Sorted with the places that need a person first, then by size."""
    groups: list[dict] = []
    for c in found:
        side = "dangerous" if c["kind"] in DANGEROUS else "safe"
        hits = [
            g
            for g in groups
            if g["side"] == side
            and any(distance_m(c["lon"], c["lat"], o["lon"], o["lat"]) <= merge_m for o in g["cases"])
        ]
        merged = {"side": side, "cases": [c]}
        for g in hits:
            merged["cases"] += g["cases"]
            groups.remove(g)
        groups.append(merged)
    out = []
    for g in groups:
        cs = g["cases"]
        lon = sum(c["lon"] for c in cs) / len(cs)
        lat = sum(c["lat"] for c in cs) / len(cs)
        name, d = nearest_community(lon, lat, communities)
        cause_n: dict[str, int] = {}
        for c in cs:
            cause_n[c["cause"]] = cause_n.get(c["cause"], 0) + 1
        cause = max(cause_n.items(), key=lambda kv: (kv[1], -CODE.get(kv[0], 99)))[0]
        by_pass: dict[str, dict] = {}
        for c in cs:
            by_pass.setdefault(c["pass"], c["links"])
        out.append(
            {
                "near": name,
                "distance_km": None if d is None else round(d / 1000, 1),
                "lon": round(lon, 5),
                "lat": round(lat, 5),
                "side": g["side"],
                "kinds": sorted({c["kind"] for c in cs}),
                "cause": cause,
                "family": FAMILY.get(cause, "unexplained"),
                "communities": sorted({c["community"] for c in cs}),
                "community_ids": sorted({c["community_id"] for c in cs}),
                "passes": sorted(by_pass),
                "links": dict(sorted(by_pass.items())),
                "cases": len(cs),
                "review": any(c["review"] for c in cs),
                "verdicts": sorted({(c.get("reviewed") or {}).get("verdict") for c in cs} - {None}),
            }
        )
    return sorted(out, key=lambda s: (not s["review"], s["side"] != "dangerous", -s["cases"]))


def cases(
    area: Area, pred: dict, ref_status: dict, nisar, ref_water, cond, targets, hub, s2_date, s1_date=None, max_px=250
) -> list[dict]:
    """Every community whose decided reference status differs from the method's, explained. `hub` is (row, col,
    radius_m); `targets` the (row, col) of every community of the area, in its order."""
    out = []
    method, px_m = area.spec.method, area.grid.pixel_m
    starts = disk_mask(nisar.shape, hub[0], hub[1], hub[2] / px_m)
    access_px = method.access_radius_m / px_m
    searches = {}  # one route search per kind of case, shared by its communities
    for c, (row, col) in zip(area.spec.communities, targets, strict=True):
        a, b = pred.get(c.id), ref_status.get(c.id)
        if not a or not b or NO_STATUS in (a[0], b[0]) or inland_in_both(a, b, method.access_radius_m):
            continue
        kind = case_kind(a[0], b[0])
        if kind is None:
            continue
        if kind not in searches:
            path, free, st, _ = case_masks(kind, nisar, ref_water, px_m, method.safe_width_m)
            searches[kind] = BridgeSearch(path, free, starts, st, max_px)
        culprits = searches[kind].culprits(disk_mask(nisar.shape, row, col, access_px))
        cause, counts = explain_case(kind, culprits, nisar, ref_water, cond)
        if culprits is not None and culprits.any():
            lon, lat = area.lonlat(*central_pixel(culprits))
        else:
            lon, lat = water_access(c)
        out.append(
            {
                "community_id": c.id,
                "community": c.name,
                "kind": kind,
                "status": a[0],
                "reference_status": b[0],
                "cause": cause,
                "family": FAMILY[cause],
                "causes": counts,
                "culprit_px": None if culprits is None else int(culprits.sum()),
                "lon": round(lon, 5),
                "lat": round(lat, 5),
                "review": kind == "false_route" or NEEDS_REVIEW[cause],
                "links": review_links(lon, lat, s2_date, s1_date),
            }
        )
    return out
