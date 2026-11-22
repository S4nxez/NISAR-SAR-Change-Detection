package com.riverlifeline.pipeline.domain.model.result;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.raster.RasterMeta;
import com.riverlifeline.pipeline.domain.model.raster.ResultRasterName;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Result of {@code assess_scene}: the route of every community to the hub on one Sentinel-1 date of the archive. An
 * observation for the early warning's thresholds, never part of the main record. It declares no raster.
 *
 * @param hubLink the main river's link to the hub; null when the scene saw nothing of the area
 * @param seconds informative only; null when not reported
 */
public record SceneAssessment(
        AreaId areaId,
        LocalDate date,
        double coverage,
        double waterKm2,
        RouteResult hubLink,
        List<CommunityRoute> communities,
        Double seconds)
        implements JobResult {

    public SceneAssessment {
        Objects.requireNonNull(areaId, "areaId");
        Objects.requireNonNull(date, "date");
        if (coverage < 0 || coverage > 1) {
            throw new IllegalArgumentException("coverage must be within [0, 1]");
        }
        communities = List.copyOf(communities);
    }

    @Override
    public Map<ResultRasterName, RasterMeta> rasters() {
        return Map.of();
    }
}
