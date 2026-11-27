package com.riverlifeline.pipeline.application.service;

import com.riverlifeline.pipeline.application.port.in.EarlyWarningGauges;
import com.riverlifeline.pipeline.application.port.out.AreaCatalog;
import com.riverlifeline.pipeline.application.port.out.GaugeRepository;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.area.GaugeStation;
import java.time.LocalDate;
import java.util.Objects;
import java.util.Optional;

/** Every stored day of an area's gauge and of its upstream gauges, as the backend's gauge refresh kept them. */
public final class GaugeRecordService implements EarlyWarningGauges {
    /** The range the store is asked for: every day it keeps. */
    static final LocalDate FIRST = LocalDate.of(1900, 1, 1);

    static final LocalDate LAST = LocalDate.of(9999, 12, 31);

    private final AreaCatalog areas;
    private final GaugeRepository gauges;

    public GaugeRecordService(AreaCatalog areas, GaugeRepository gauges) {
        this.areas = Objects.requireNonNull(areas, "areas");
        this.gauges = Objects.requireNonNull(gauges, "gauges");
    }

    @Override
    public Optional<AreaGauges> of(String areaId) {
        AreaId id;
        try {
            id = new AreaId(areaId);
        } catch (IllegalArgumentException e) {
            return Optional.empty();
        }
        return areas.find(id)
                .map(area -> new AreaGauges(
                        id,
                        area.gauge() == null ? null : days(area.gauge()),
                        area.upstreamGauges().stream().map(this::days).toList()));
    }

    private StationDays days(GaugeStation station) {
        return new StationDays(station, gauges.between(station.code(), FIRST, LAST));
    }
}
