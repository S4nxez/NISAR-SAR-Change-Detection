"""Sentinel-1 C-band water and land on the area grid: the second radar of a pass.

NISAR (L band, 24 cm) and Sentinel-1 (C band, 5.6 cm) see different surfaces as rough. The wet, smooth bed of a lake or
side channel drained at low water is as smooth as open water at 24 cm, so NISAR reads it as water; at 5.6 cm the same
mud is rough and Sentinel-1 reads it about 10 dB brighter than water. Sentinel-1 is therefore the judge of whether such
a bed still holds water (water.low_water_route). Under trees and on wind-roughened water it is the other way round, and
NISAR is trusted there.

The job carries the VV tiles (radiometrically terrain-corrected, linear power) of every date near the pass. A date's
tiles are averaged onto the area grid in linear power (the first tile with data wins) and filtered with refined Lee.
Classes of a filtered VV pixel: water (below water_db, or below weak_db and touching such water, as for NISAR), land
(at or above land_db) and undecided in between; not seen where no scene covers it.

With `channels`, the scenes are also read at their full resolution (10 m pixels, about 20 x 22 m of resolution):
every date is put by nearest pixel on a grid that splits each area pixel (e.g. 2 x 2), the 20 m view is the block mean
of it, and the `maxDates` closest dates are averaged (more looks), filtered and classed on the fine grid. A 20 m
average lets bright land outweigh water: a pixel half water reads about -11 dB and is land, so a channel narrower than
about two pixels is lost. Classed at 10 m, its pixels survive; an area pixel is a channel pixel when at least
`minFraction` of its fine pixels are water.

With `landMinFraction`, land (the mud of the low-water rule) is classed on that fine grid too: every date is filtered
there (refined Lee with the looks of one 10 m pixel), the darkest of them is classed, and an area pixel is land when at
least `landMinFraction` of the fine pixels Sentinel-1 saw in it are land. Mud is as bright as land, so in the 20 m
average it outweighs water the same way: an area pixel a quarter mud reads about -12.6 dB and is land, and the edge of
a channel beside a mud bank, or a narrow channel between two bars, turns to mud. Classed at 10 m, the edge of a bank is
placed to half an area pixel. Such a land pixel is no longer Sentinel-1 water; water and the pixels seen stay those of
the 20 m view.
"""

import logging
from collections.abc import Callable
from datetime import date

import numpy as np

from worker.adapters.imaging.arrays import class_raster, to_array, to_float
from worker.adapters.imaging.backscatter import Transform, average_onto, block_mean, linear_to_db, resample_into
from worker.adapters.imaging.grid import area_mask
from worker.adapters.imaging.refined_lee import refined_lee
from worker.adapters.imaging.water import Sentinel1View, bridge_gaps, pass_threshold, water_mask
from worker.application.ports import RasterSource
from worker.domain.area import AreaGrid, Sentinel1Channels, Sentinel1Method
from worker.domain.errors import InvalidJob
from worker.domain.passes import Gauge, Sentinel1Agreement, Sentinel1Date
from worker.domain.rasters import XY, DType, Raster, Sentinel1Class, Unit

log = logging.getLogger(__name__)

# Equivalent looks of a filtered scene: 4.4 looks of the GRD product, about 4 pixels of 10 m averaged per 20 m pixel,
# not independent
LOOKS = 6.0
# Equivalent looks of one 10 m pixel of the GRD product
FINE_LOOKS = 4.4

# Product CRS -> area CRS: a function from x/y arrays to lon/lat arrays
TransformFactory = Callable[[str, str], Transform]


def usable_dates(
    candidates: tuple[Sentinel1Date, ...], pass_date: date, gauge: Gauge | None, max_days: int, tolerance_cm: float
) -> list[Sentinel1Date]:
    """The scene dates that may judge a pass, closest first (ties: the earlier one). A scene is only used when the river
    at the gauge was within `tolerance_cm` of its level on the pass day: a scene taken after the river fell further
    could show mud that was still water on the pass day, and one taken while it was much higher could show water over
    a bed that had drained by then. Without a gauge level, the date window alone decides."""
    level = gauge.level_on(pass_date) if gauge else None
    usable = []
    for candidate in candidates:
        gap = (candidate.date - pass_date).days
        if abs(gap) > max_days:
            continue
        there = gauge.level_on(candidate.date) if gauge else None
        if level is not None and there is not None and abs(there - level) > tolerance_cm:
            continue
        usable.append((abs(gap), gap, candidate))
    return [candidate for _, _, candidate in sorted(usable, key=lambda item: (item[0], item[1]))]


def mosaic_date(
    scenes: Sentinel1Date, rasters: RasterSource, grid: AreaGrid, transform_factory: TransformFactory
) -> np.ndarray:
    """VV (dB, unfiltered) of one date on the area grid: its tiles averaged in linear power, first with data wins."""
    vv = np.full((grid.height, grid.width), np.nan, np.float32)
    for ref in scenes.tiles:
        tile = rasters.read(ref)
        if tile.meta.unit != Unit.LINEAR_POWER:
            raise InvalidJob(f"Sentinel-1 tile {ref.href}: VV must be linear power, got {tile.meta.unit}")
        to_lonlat = transform_factory(tile.meta.crs, grid.crs)
        db = linear_to_db(average_onto(to_float(tile), tile.meta.origin, tile.meta.step, grid, to_lonlat))
        del tile
        take = np.isnan(vv) & np.isfinite(db)
        vv[take] = db[take]
    return vv


def classify(vv: np.ndarray, method: Sentinel1Method, pixel_m: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(water, land, seen) of a filtered VV mosaic."""
    water, seen = water_mask(vv, method.water_db, method.weak_db, pixel_m)
    with np.errstate(invalid="ignore"):
        land = seen & ~water & (vv >= method.land_db)
    return water, land, seen


def pass_view(
    dates: list[Sentinel1Date],
    method: Sentinel1Method,
    rasters: RasterSource,
    grid: AreaGrid,
    transform_factory: TransformFactory,
) -> Sentinel1View | None:
    """What Sentinel-1 saw around a pass: the darkest filtered VV of the usable scenes on each pixel, classified; None
    without a usable scene. Wind roughens open water in C band (a lake reads about -15.5 dB on a windy day, -20 dB on a
    calm one) for a day or two, while a drained bed stays bright on every date: so a pixel is land only when every
    scene that saw it is bright. With `land_min_fraction`, land is classed so on the fine grid (land_pixels)."""
    if not dates:
        return None
    vv = np.full((grid.height, grid.width), np.nan, np.float32)
    channels = fine_land = None
    if method.channels is None and method.land_min_fraction is None:
        for scenes in dates:
            vv = np.fmin(vv, refined_lee(mosaic_date(scenes, rasters, grid, transform_factory), LOOKS))
    else:
        fine, factor = fine_grid(grid, method.pixel_m)
        if method.channels is not None:
            total = np.zeros((fine.height, fine.width), np.float32)
            count = np.zeros((fine.height, fine.width), np.uint8)
        darkest = np.full((fine.height, fine.width), np.nan, np.float32)
        used = 0
        for k, scenes in enumerate(dates):
            linear = mosaic_fine(scenes, rasters, fine, transform_factory)
            vv = np.fmin(vv, refined_lee(linear_to_db(block_mean(linear, factor)), LOOKS))
            if method.land_min_fraction is not None:
                darkest = np.fmin(darkest, refined_lee(linear_to_db(linear), FINE_LOOKS))
            if method.channels is not None and k < method.channels.max_dates:
                ok = np.isfinite(linear)
                total[ok] += linear[ok]
                count[ok] += 1
                used += 1
            del linear
        if method.channels is not None:
            channels = channel_pixels(total, count, used, method.channels, method.land_db, fine, factor)
        if method.land_min_fraction is not None:
            fine_land = land_pixels(darkest, method, fine, factor)
        del darkest
    water, land, seen = classify(vv, method, grid.pixel_m)
    if fine_land is not None:
        land = fine_land & seen
        water &= ~land
    return Sentinel1View(tuple(d.date for d in dates), water, land, seen, vv, channels)


def land_pixels(darkest: np.ndarray, method: Sentinel1Method, fine: AreaGrid, factor: int) -> np.ndarray:
    """The area pixels at least `method.land_min_fraction` of whose seen fine pixels are land in `darkest`, the darkest
    filtered VV (dB) of the dates on the fine grid."""
    _, land, seen = classify(darkest, method, fine.pixel_m)
    log.info("Sentinel-1 land: %.1f km2 on the %.0f m grid", land.sum() * fine.pixel_km2, fine.pixel_m)
    return block_fraction(land, seen, factor) >= method.land_min_fraction


def fine_grid(grid: AreaGrid, pixel_m: float | None) -> tuple[AreaGrid, int]:
    """(fine, factor): the area grid with every pixel split into factor x factor pixels, factor the area pixel over
    `pixel_m` rounded (at least 1). Area pixel (r, c) holds the fine pixels [r*f, (r+1)*f) x [c*f, (c+1)*f)."""
    factor = max(1, round(grid.pixel_m / pixel_m)) if pixel_m else 1
    step = XY(grid.step.x / factor, grid.step.y / factor)
    shift = (factor - 1) / 2
    origin = XY(grid.origin.x - shift * step.x, grid.origin.y - shift * step.y)
    fine = AreaGrid(
        grid.crs,
        grid.width * factor,
        grid.height * factor,
        origin,
        step,
        grid.pixel_m / factor,
        grid.bbox,
        grid.circle,
    )
    return fine, factor


def mosaic_fine(
    scenes: Sentinel1Date, rasters: RasterSource, fine: AreaGrid, transform_factory: TransformFactory
) -> np.ndarray:
    """VV (linear power, unfiltered, NaN where no tile has data) of one date on the fine grid: each fine pixel takes the
    nearest tile pixel, the first tile with data wins."""
    vv = np.full((fine.height, fine.width), np.nan, np.float32)
    for ref in scenes.tiles:
        tile = rasters.read(ref)
        if tile.meta.unit != Unit.LINEAR_POWER:
            raise InvalidJob(f"Sentinel-1 tile {ref.href}: VV must be linear power, got {tile.meta.unit}")
        spacing_m = abs(tile.meta.step.x)
        if spacing_m > 1.5 * fine.pixel_m:
            log.warning("Sentinel-1 tile %s: %.0f m pixels on a %.0f m grid", ref.href, spacing_m, fine.pixel_m)
        transform = transform_factory(fine.crs, tile.meta.crs)
        resample_into(vv, to_float(tile), fine, transform, tile.meta.origin, tile.meta.step)
        del tile
    return vv


def channel_pixels(
    total: np.ndarray,
    count: np.ndarray,
    dates: int,
    rule: Sentinel1Channels,
    land_db: float,
    fine: AreaGrid,
    factor: int,
) -> np.ndarray | None:
    """The area pixels at least `rule.min_fraction` of whose fine pixels Sentinel-1 sees as water: the mean of the
    `dates` closest dates (linear power, `total` / `count`), filtered (refined Lee with `rule.looks` x `dates` looks)
    or not, classed with the
    rule's thresholds, patches under `min_patch_m2` dropped and gaps up to `max_gap_m` not seen as land bridged. None
    when no date was averaged."""
    if dates == 0:
        return None
    with np.errstate(invalid="ignore", divide="ignore"):
        db = linear_to_db(np.where(count > 0, total / np.maximum(count, 1), np.nan))
    db[~area_mask(fine)] = np.nan
    if rule.speckle_filter == "refined_lee":
        filtered = refined_lee(db, rule.looks * dates)
    elif rule.speckle_filter == "none":
        filtered = db
    else:
        raise InvalidJob(f"unknown Sentinel-1 channels speckle filter {rule.speckle_filter!r}")
    del db
    threshold = pass_threshold(filtered, rule.water_db, rule.weak_db, rule.water_db_adaptive, fine.pixel_m)
    water, seen = water_mask(filtered, threshold.strong_db, threshold.weak_db, fine.pixel_m, rule.min_patch_m2, 0)
    if rule.max_gap_m > 0:
        with np.errstate(invalid="ignore"):
            bridgeable = seen & ~(filtered >= land_db)
        water = bridge_gaps(water, bridgeable, round(rule.max_gap_m / fine.pixel_m))
    log.info(
        "Sentinel-1 channels: %d dates, %s threshold %.2f dB, %.1f km2 of water on the %.0f m grid",
        dates,
        threshold.source,
        threshold.strong_db,
        water.sum() * fine.pixel_km2,
        fine.pixel_m,
    )
    return block_fraction(water, seen, factor) >= rule.min_fraction


def block_fraction(hit: np.ndarray, seen: np.ndarray, factor: int) -> np.ndarray:
    """Share of the seen fine pixels of each area pixel (a factor x factor block) that are `hit`; 0 where none is."""
    h, w = hit.shape[0] // factor, hit.shape[1] // factor
    wet = hit[: h * factor, : w * factor].reshape(h, factor, w, factor).sum(axis=(1, 3))
    looked = seen[: h * factor, : w * factor].reshape(h, factor, w, factor).sum(axis=(1, 3))
    return np.where(looked > 0, wet / np.maximum(looked, 1), 0.0)


def agreement(
    water: np.ndarray, valid: np.ndarray, view: Sentinel1View, pixel_m: float, mud: np.ndarray
) -> Sentinel1Agreement:
    """How a NISAR water mask and Sentinel-1 agree, over the pixels both judged (NISAR valid, Sentinel-1 water or land):
    the share that agrees, the area each one alone calls water, and the NISAR water the low-water rule left out as a
    drained bed (`mud`)."""
    both = valid & (view.water | view.land)
    nisar, s1 = water & both, view.water & both
    n = int(both.sum())
    agree = int((nisar & s1).sum()) + int((both & ~nisar & ~s1).sum())
    km2 = (pixel_m / 1000.0) ** 2
    return Sentinel1Agreement(
        dates=tuple(view.dates),
        judged_km2=round(n * km2, 1),
        agreement=round(agree / n, 4) if n else None,
        both_water_km2=round(float((nisar & s1).sum()) * km2, 2),
        nisar_only_km2=round(float((nisar & ~s1).sum()) * km2, 2),
        sentinel1_only_km2=round(float((s1 & ~nisar).sum()) * km2, 2),
        mud_km2=round(float(mud.sum()) * km2, 2),
    )


def encode(view: Sentinel1View, grid: AreaGrid) -> Raster:
    """The `sentinel1` result raster: 0 undecided, 1 water, 2 land, 255 not seen."""
    codes = np.full(view.seen.shape, Sentinel1Class.NOT_SEEN, np.uint8)
    codes[view.seen] = Sentinel1Class.UNDECIDED
    codes[view.seen & view.water] = Sentinel1Class.WATER
    codes[view.seen & view.land] = Sentinel1Class.LAND
    return class_raster(codes, grid.origin, grid.step, grid.crs)


def decode(raster: Raster, dates: tuple[date, ...], grid: AreaGrid) -> Sentinel1View:
    """The view a stored `sentinel1` raster holds."""
    if not grid.holds(raster.meta) or raster.meta.dtype != DType.UINT8 or raster.meta.unit != Unit.CLASS:
        raise InvalidJob("the stored sentinel1 raster is not a class raster on the area grid")
    codes = to_array(raster)
    return Sentinel1View(
        tuple(dates), codes == Sentinel1Class.WATER, codes == Sentinel1Class.LAND, codes != Sentinel1Class.NOT_SEEN
    )
