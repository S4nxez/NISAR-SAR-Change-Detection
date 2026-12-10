package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.monitoring.domain.exception.CatalogUnavailableException;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import java.time.Instant;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class StoredEarlyWarningRepositoryTest {
    static final AoiId TEFE = AoiId.of("tefe");

    static String report(String issuedAt) {
        return """
                {"schema_version": "1.2.0", "aoi_id": "tefe", "experimental": true, "method": {},
                 "issued_at": "%s", "communities": [], "hindcast": {}}""".formatted(issuedAt);
    }

    /** One area's stored reports by issue day, counting the documents read. */
    static final class Rows implements EarlyWarningRows {
        final Map<LocalDate, String> reports = new HashMap<>();
        Instant storedAt = Instant.parse("2026-12-09T10:00:00Z");
        int reads;

        @Override
        public Optional<Stamp> latest(String areaId) {
            return reports.keySet().stream()
                    .max(LocalDate::compareTo)
                    .filter(day -> areaId.equals("tefe"))
                    .map(day -> new Stamp(day, storedAt));
        }

        @Override
        public Optional<String> report(String areaId, LocalDate issuedAt) {
            reads++;
            return Optional.ofNullable(reports.get(issuedAt));
        }
    }

    private final Rows rows = new Rows();
    private final StoredEarlyWarningRepository repository = new StoredEarlyWarningRepository(rows, new ObjectMapper());

    @Test
    void anAreaWithoutStoredReportHasNone() {
        assertThat(repository.find(TEFE)).isEmpty();
        assertThat(repository.find(AoiId.of("other"))).isEmpty();
    }

    @Test
    void theLatestReportIsServedAndReadAgainOnlyWhenANewOneIsStored() {
        rows.reports.put(LocalDate.parse("2026-12-07"), report("2026-12-07"));
        rows.reports.put(LocalDate.parse("2026-12-08"), report("2026-12-08"));

        EarlyWarningReport first = repository.find(TEFE).orElseThrow();
        EarlyWarningReport again = repository.find(TEFE).orElseThrow();

        assertThat(first.json()).contains("2026-12-08");
        assertThat(again).isSameAs(first);
        assertThat(rows.reads).isEqualTo(1);

        rows.storedAt = rows.storedAt.plusSeconds(60);
        assertThat(repository.find(TEFE)).get().isNotSameAs(first);
        assertThat(rows.reads).isEqualTo(2);

        rows.reports.put(LocalDate.parse("2026-12-09"), report("2026-12-09"));
        assertThat(repository.find(TEFE).orElseThrow().json()).contains("2026-12-09");
    }

    @Test
    void aStoredReportTheApiCannotServeIsAnError() {
        rows.reports.put(LocalDate.parse("2026-12-08"), "{\"aoi_id\": \"tefe\"}");

        assertThatThrownBy(() -> repository.find(TEFE)).isInstanceOf(CatalogUnavailableException.class);
    }
}
