package com.riverlifeline.pipeline.application.port.out;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.io.IOException;
import java.util.List;
import java.util.Objects;
import java.util.Optional;

/**
 * The long daily histories of an area's gauges (ANA's published series on the current datum,
 * scripts/fetch_gauge_history.py): what the early warning forecasts from. ANA publishes them months late; the backend's
 * telemetry carries them on.
 */
public interface GaugeHistorySource {
    /** The history of {@code station} kept for {@code area}; empty when there is none. */
    Optional<GaugeHistory> history(AreaId area, String station) throws IOException;

    /**
     * @param datumNote how the series was put on the current datum; null when it says nothing
     * @param days oldest first
     */
    record GaugeHistory(String station, String datumNote, List<GaugeDay> days) {
        public GaugeHistory {
            Objects.requireNonNull(station, "station");
            days = List.copyOf(days);
        }
    }
}
