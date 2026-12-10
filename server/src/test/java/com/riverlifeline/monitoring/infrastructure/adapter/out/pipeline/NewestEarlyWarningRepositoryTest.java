package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import static com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.StoredEarlyWarningRepositoryTest.TEFE;
import static com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.StoredEarlyWarningRepositoryTest.report;
import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.monitoring.application.port.out.EarlyWarningRepository;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import com.riverlifeline.shared.domain.SchemaVersion;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class NewestEarlyWarningRepositoryTest {
    private static EarlyWarningReport issued(String day) {
        return new EarlyWarningReport(TEFE, SchemaVersion.parse("1.2.0"), report(day));
    }

    private static EarlyWarningRepository serving(EarlyWarningReport report) {
        return aoi -> Optional.ofNullable(report);
    }

    private static Optional<EarlyWarningReport> newest(EarlyWarningReport first, EarlyWarningReport second) {
        return new NewestEarlyWarningRepository(List.of(serving(first), serving(second)), new ObjectMapper())
                .find(TEFE);
    }

    @Test
    void theReportOfTheLatestIssueDayIsServed() {
        EarlyWarningReport stored = issued("2026-12-08");
        EarlyWarningReport published = issued("2026-12-09");

        assertThat(newest(stored, published)).containsSame(published);
        assertThat(newest(published, stored)).containsSame(published);
    }

    @Test
    void onTheSameDayTheFirstSourceWins() {
        EarlyWarningReport stored = issued("2026-12-08");

        assertThat(newest(stored, issued("2026-12-08"))).containsSame(stored);
    }

    @Test
    void aSourceWithoutReportLeavesTheOther() {
        EarlyWarningReport published = issued("2026-09-01");

        assertThat(newest(null, published)).containsSame(published);
        assertThat(newest(published, null)).containsSame(published);
        assertThat(newest(null, null)).isEmpty();
    }

    @Test
    void aReportWithoutADateLosesToOneWithIt() {
        EarlyWarningReport undated = new EarlyWarningReport(
                TEFE, SchemaVersion.parse("1.2.0"), report("2026-12-08").replace("\"2026-12-08\"", "\"soon\""));
        EarlyWarningReport dated = issued("2026-09-01");

        assertThat(newest(undated, dated)).containsSame(dated);
        assertThat(newest(dated, undated)).containsSame(dated);
    }
}
