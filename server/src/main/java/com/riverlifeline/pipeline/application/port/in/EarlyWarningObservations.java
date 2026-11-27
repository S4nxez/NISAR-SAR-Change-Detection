package com.riverlifeline.pipeline.application.port.in;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.result.CommunityClass;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

/**
 * What the record says about each community, for the early warning that the worker's CLI builds offline
 * (docs/early-warning.md): the whole-record classes and every status a NISAR pass or a Sentinel-1 scene judged.
 */
public interface EarlyWarningObservations {
    /** Empty when there is no such area. */
    Optional<AreaObservations> of(String areaId);

    record AreaObservations(AreaId area, Map<String, CommunityClass> classes, List<Observation> observations) {
        public AreaObservations {
            Objects.requireNonNull(area, "area");
            classes = Map.copyOf(classes);
            observations = List.copyOf(observations);
        }
    }

    /**
     * The statuses of one pass or scene, only where it judged the community (no {@code no_data}).
     *
     * @param sensor {@code nisar} (an evaluated pass of the main record) or {@code sentinel1} (a scene of the archive)
     */
    record Observation(String id, String sensor, LocalDate date, Map<String, RouteStatus> statuses) {
        public static final String NISAR = "nisar";
        public static final String SENTINEL1 = "sentinel1";

        public Observation {
            Objects.requireNonNull(id, "id");
            Objects.requireNonNull(sensor, "sensor");
            Objects.requireNonNull(date, "date");
            statuses = Map.copyOf(statuses);
        }
    }
}
