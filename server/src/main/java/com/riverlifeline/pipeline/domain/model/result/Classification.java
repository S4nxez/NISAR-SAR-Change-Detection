package com.riverlifeline.pipeline.domain.model.result;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.pass.PassId;
import com.riverlifeline.pipeline.domain.model.raster.RasterMeta;
import com.riverlifeline.pipeline.domain.model.raster.ResultRasterName;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Result of {@code classify_communities}: whole-record classes, why each unresolved community is, the anchors of each
 * dependent one, and per-pass counts over monitored and dependent communities (docs/community-classes.md).
 */
public record Classification(
        AreaId areaId,
        Map<String, CommunityClass> classes,
        Map<String, UnresolvedReason> reasons,
        Map<String, List<String>> anchors,
        List<PassCounts> passes)
        implements JobResult {
    public Classification {
        Objects.requireNonNull(areaId, "areaId");
        classes = Map.copyOf(classes);
        reasons = Map.copyOf(reasons);
        Map<String, List<String>> copied = new LinkedHashMap<>();
        anchors.forEach((id, list) -> copied.put(id, List.copyOf(list)));
        anchors = Map.copyOf(copied);
        passes = List.copyOf(passes);
    }

    /** A classification without unresolved reasons nor dependents. */
    public Classification(AreaId areaId, Map<String, CommunityClass> classes, List<PassCounts> passes) {
        this(areaId, classes, Map.of(), Map.of(), passes);
    }

    @Override
    public Map<ResultRasterName, RasterMeta> rasters() {
        return Map.of();
    }

    /**
     * Counts of one pass; an unconfirmed isolation counts as at risk. {@code dependents} is each dependent community's
     * status on the pass, the best of its anchors', before the confirmation rule.
     */
    public record PassCounts(
            PassId passId,
            int connected,
            int atRisk,
            int isolated,
            int noData,
            List<String> unconfirmed,
            Map<String, RouteStatus> dependents) {
        public PassCounts {
            Objects.requireNonNull(passId, "passId");
            if (connected < 0 || atRisk < 0 || isolated < 0 || noData < 0) {
                throw new IllegalArgumentException("Counts must not be negative");
            }
            unconfirmed = List.copyOf(unconfirmed);
            dependents = dependents == null ? Map.of() : Map.copyOf(dependents);
        }

        public PassCounts(
                PassId passId, int connected, int atRisk, int isolated, int noData, List<String> unconfirmed) {
            this(passId, connected, atRisk, isolated, noData, unconfirmed, Map.of());
        }
    }
}
