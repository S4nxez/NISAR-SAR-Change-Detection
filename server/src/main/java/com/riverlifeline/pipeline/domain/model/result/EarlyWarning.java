package com.riverlifeline.pipeline.domain.model.result;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.raster.RasterMeta;
import com.riverlifeline.pipeline.domain.model.raster.ResultRasterName;
import java.time.LocalDate;
import java.util.Map;
import java.util.Objects;

/**
 * Result of {@code build_early_warning}: the area's {@code early_warning.json} (CONTRACTS.md) issued on {@code
 * issuedAt}, kept as the worker wrote it and served as it is.
 *
 * @param report the document, a JSON object whose {@code aoi_id} and {@code issued_at} are the job's
 */
public record EarlyWarning(AreaId areaId, LocalDate issuedAt, String report) implements JobResult {
    public EarlyWarning {
        Objects.requireNonNull(areaId, "areaId");
        Objects.requireNonNull(issuedAt, "issuedAt");
        if (report == null || report.isBlank()) {
            throw new IllegalArgumentException("the early warning report is empty");
        }
    }

    @Override
    public Map<ResultRasterName, RasterMeta> rasters() {
        return Map.of();
    }
}
