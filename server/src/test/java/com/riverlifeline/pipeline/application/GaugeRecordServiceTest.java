package com.riverlifeline.pipeline.application;

import static com.riverlifeline.pipeline.PipelineTestData.STATION;
import static org.assertj.core.api.Assertions.assertThat;

import com.riverlifeline.pipeline.PipelineTestData;
import com.riverlifeline.pipeline.application.port.in.EarlyWarningGauges.AreaGauges;
import com.riverlifeline.pipeline.application.service.GaugeRecordService;
import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.area.GaugeStation;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.time.LocalDate;
import java.util.List;
import org.junit.jupiter.api.Test;

class GaugeRecordServiceTest {
    private final PipelineHarness h = new PipelineHarness();
    private final GaugeRecordService service = new GaugeRecordService(h.areas, h.gauges);

    private static GaugeDay day(String date, double level) {
        return new GaugeDay(LocalDate.parse(date), level);
    }

    private void upstream(GaugeStation... stations) {
        Area area = PipelineTestData.area();
        h.areas.areas.set(
                0,
                new Area(
                        area.id(),
                        area.name(),
                        area.grid(),
                        area.hub(),
                        area.river(),
                        area.communities(),
                        area.method(),
                        area.gauge(),
                        List.of(stations),
                        area.digest()));
    }

    @Test
    void everyStoredDayOfTheGaugeAndOfEachUpstreamGaugeOldestFirst() {
        upstream(new GaugeStation("Fonte Boa", "12351000"), new GaugeStation("Tabatinga", "10100000"));
        h.gauges.save(STATION, List.of(day("2026-11-22", 842), day("2025-10-20", 1071.5)));
        h.gauges.save("12351000", List.of(day("2026-11-21", 1268), day("2026-11-22", 1270)));
        h.gauges.save("99999999", List.of(day("2026-11-22", 1)));

        AreaGauges found = service.of(PipelineTestData.AREA_ID.value()).orElseThrow();

        assertThat(found.gauge().station().code()).isEqualTo(STATION);
        assertThat(found.gauge().days())
                .extracting(GaugeDay::day)
                .containsExactly(LocalDate.parse("2025-10-20"), LocalDate.parse("2026-11-22"));
        assertThat(found.upstream()).extracting(s -> s.station().code()).containsExactly("12351000", "10100000");
        assertThat(found.upstream().get(0).days()).hasSize(2);
        assertThat(found.upstream().get(1).days()).isEmpty(); // listed, never read yet
    }

    @Test
    void anUnknownAreaHasNoGauges() {
        assertThat(service.of("nowhere")).isEmpty();
        assertThat(service.of("not an id!")).isEmpty();
    }
}
