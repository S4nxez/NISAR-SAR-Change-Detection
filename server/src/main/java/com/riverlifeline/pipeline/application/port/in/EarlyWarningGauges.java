package com.riverlifeline.pipeline.application.port.in;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.area.GaugeStation;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

/**
 * The daily levels the backend keeps of an area's gauge and of its upstream gauges (ANA telemetry, the daily median of
 * each day's readings), for the early warning that the worker's CLI builds offline (docs/early-warning.md): they carry
 * the gauge histories it forecasts from up to the last reading.
 */
public interface EarlyWarningGauges {
    /** Empty when there is no such area. */
    Optional<AreaGauges> of(String areaId);

    /** {@code gauge} is null when the area has none. */
    record AreaGauges(AreaId area, StationDays gauge, List<StationDays> upstream) {
        public AreaGauges {
            Objects.requireNonNull(area, "area");
            upstream = List.copyOf(upstream);
        }
    }

    /** Every stored day of one station, oldest first. */
    record StationDays(GaugeStation station, List<GaugeDay> days) {
        public StationDays {
            Objects.requireNonNull(station, "station");
            days = List.copyOf(days);
        }
    }
}
