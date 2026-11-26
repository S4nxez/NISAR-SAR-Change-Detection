package com.riverlifeline.pipeline.domain.model.area;

import java.util.List;
import java.util.Objects;

/**
 * Parameters of the worker's method, from the area file. The backend only carries them to the worker; it reads
 * {@code sentinel1.maxDays} to know which scenes and gauge days a pass needs, and {@code sentinel1.pixelM} to know at
 * which resolution to stage them.
 */
public record Method(
        double accessRadiusM,
        double minCoverage,
        double minCoverageShown,
        double validFloorDb,
        double edgeMarginM,
        double waterDb,
        Double waterDbWeak,
        AdaptiveThreshold waterDbAdaptive,
        Speckle speckle,
        List<Double> widthsM,
        double safeWidthM,
        VegetatedWater vegetatedWater,
        LowWater lowWater,
        Sentinel1Method sentinel1) {

    public Method {
        Objects.requireNonNull(speckle, "speckle");
        widthsM = List.copyOf(widthsM);
        if (widthsM.isEmpty()) {
            throw new IllegalArgumentException("widths_m needs at least one width");
        }
    }

    /** Days around a pass the gauge must cover: the Sentinel-1 window plus one. */
    public int gaugeDays() {
        return (sentinel1 == null ? 0 : sentinel1.maxDays()) + 1;
    }

    public record AdaptiveThreshold(double rangeDbLow, double rangeDbHigh, double tileM, int minTiles) {}

    public record Speckle(String filter, Double looks, Double windowM) {
        public Speckle {
            if (!"refined_lee".equals(filter) && !"box".equals(filter)) {
                throw new IllegalArgumentException("Unknown speckle filter: " + filter);
            }
        }
    }

    public record VegetatedWater(double hhMinDb, double ratioMinDb, double nearWaterM) {}

    public record LowWater(
            double gaugeMaxCm,
            double seasonalPctLow,
            double seasonalPctHigh,
            double patchRadiusM,
            double vetoRadiusM) {}

    /**
     * The Sentinel-1 scenes near a pass. {@code pixelM}: the pixel the scenes are staged at (null: the area's);
     * {@code channels}: the rule that adds the channels Sentinel-1 sees at that resolution to NISAR's water (null: off);
     * {@code landMinFraction}: land (the mud of the low-water rule) is classed at that resolution, an area pixel being
     * land when at least this share of it is (null: land is classed on the area grid).
     */
    public record Sentinel1Method(
            int maxDays,
            double levelToleranceCm,
            double waterDb,
            Double weakDb,
            double landDb,
            Double pixelM,
            Sentinel1Channels channels,
            Double landMinFraction) {
        public Sentinel1Method {
            if (maxDays < 0) {
                throw new IllegalArgumentException("sentinel1.max_days must not be negative: " + maxDays);
            }
            if (pixelM != null && !(pixelM > 0)) {
                throw new IllegalArgumentException("sentinel1.pixel_m must be positive: " + pixelM);
            }
            if (landMinFraction != null && !(landMinFraction > 0 && landMinFraction <= 1)) {
                throw new IllegalArgumentException("sentinel1.land_min_fraction must be in (0, 1]: " + landMinFraction);
            }
        }

        public Sentinel1Method(int maxDays, double levelToleranceCm, double waterDb, Double weakDb, double landDb) {
            this(maxDays, levelToleranceCm, waterDb, weakDb, landDb, null, null, null);
        }

        /** The pixel to stage the scenes at on a grid of {@code gridPixelM}. */
        public double stagingPixelM(double gridPixelM) {
            return pixelM == null ? gridPixelM : pixelM;
        }
    }

    /** See the worker's Sentinel1Channels (api/worker-api.md). */
    public record Sentinel1Channels(
            int maxDates,
            String speckleFilter,
            double looks,
            double waterDb,
            Double weakDb,
            AdaptiveThreshold waterDbAdaptive,
            double minFraction,
            double minPatchM2,
            double maxGapM) {
        public Sentinel1Channels {
            if (maxDates < 1) {
                throw new IllegalArgumentException("sentinel1.channels.max_dates must be at least 1: " + maxDates);
            }
            if (!"refined_lee".equals(speckleFilter) && !"none".equals(speckleFilter)) {
                throw new IllegalArgumentException("Unknown sentinel1.channels.speckle_filter: " + speckleFilter);
            }
            if (!(minFraction > 0 && minFraction <= 1)) {
                throw new IllegalArgumentException("sentinel1.channels.min_fraction must be in (0, 1]: " + minFraction);
            }
        }
    }
}
