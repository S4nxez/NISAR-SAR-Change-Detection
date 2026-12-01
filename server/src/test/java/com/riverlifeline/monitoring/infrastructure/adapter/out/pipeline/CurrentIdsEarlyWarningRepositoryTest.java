package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.JsonNode;
import com.riverlifeline.monitoring.application.port.out.EarlyWarningRepository;
import com.riverlifeline.monitoring.domain.exception.CatalogUnavailableException;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import com.riverlifeline.shared.domain.SchemaVersion;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class CurrentIdsEarlyWarningRepositoryTest {
    static final AoiId TEFE = AoiId.of("tefe");

    /**
     * Written on the old list (TestArea.REBUILT): Caiambé (c) and Boa Vista (b) merged at Boa Vista's point, Dry Hill
     * (d) is gone.
     */
    static final String OLD_IDS = """
            {"schema_version": "1.2.0", "aoi_id": "tefe", "experimental": true, "method": {}, "issued_at": "2026-09-01",
             "communities": [
               {"community_id": "c", "class": "monitored", "isolated_below_cm": 900},
               {"community_id": "a", "class": "monitored", "isolated_below_cm": 1350},
               {"community_id": "b", "class": "monitored", "isolated_below_cm": 1100},
               {"community_id": "d", "class": "inland"}],
             "hindcast": {
               "communities": [{"community_id": "d", "lead_days": 3}, {"community_id": "c", "lead_days": 9}],
               "misses": ["c", "d", "b"],
               "false_alarms": ["a"],
               "predicted_cutoffs": {"2026-08-01": {"c": "2026-09-20", "b": "2026-09-03", "d": "2026-08-30"}}}}
            """;

    /** The reports the published repository holds, by area. */
    final Map<AoiId, EarlyWarningReport> files = new HashMap<>();

    final EarlyWarningRepository published = aoiId -> Optional.ofNullable(files.get(aoiId));

    final CurrentIdsEarlyWarningRepository repository =
            new CurrentIdsEarlyWarningRepository(published, TestArea.reader(TestArea.REBUILT), TestArea.JSON);

    static EarlyWarningReport report(String json) {
        return new EarlyWarningReport(TEFE, SchemaVersion.parse("1.2.0"), json);
    }

    JsonNode served() throws Exception {
        return TestArea.JSON.readTree(repository.find(TEFE).orElseThrow().json());
    }

    static List<String> texts(JsonNode array) {
        List<String> out = new ArrayList<>();
        array.forEach(
                item -> out.add(item.isObject() ? item.path("community_id").asText() : item.asText()));
        return out;
    }

    @Test
    void aReportOnTheOldListIsServedUnderTheCurrentIds() throws Exception {
        files.put(TEFE, report(OLD_IDS));

        JsonNode report = served();

        // the merged community keeps the entry of the point kept (b), wherever c came in the list
        assertThat(texts(report.path("communities"))).containsExactly("geo-bc", "geo-a");
        assertThat(report.path("communities").get(0).path("isolated_below_cm").asInt())
                .isEqualTo(1100);
        assertThat(texts(report.path("hindcast").path("communities"))).containsExactly("geo-bc");
        assertThat(report.path("hindcast")
                        .path("communities")
                        .get(0)
                        .path("lead_days")
                        .asInt())
                .isEqualTo(9);
        assertThat(texts(report.path("hindcast").path("misses"))).containsExactly("geo-bc");
        assertThat(texts(report.path("hindcast").path("false_alarms"))).containsExactly("geo-a");
        JsonNode cutoffs = report.path("hindcast").path("predicted_cutoffs").path("2026-08-01");
        assertThat(cutoffs.size()).isEqualTo(1);
        assertThat(cutoffs.path("geo-bc").asText()).isEqualTo("2026-09-03");
        // the rest of the document is as published
        assertThat(report.path("issued_at").asText()).isEqualTo("2026-09-01");
    }

    @Test
    void aReportOnTheCurrentIdsIsServedAsPublished() {
        EarlyWarningReport current = report("""
                {"schema_version": "1.2.0", "aoi_id": "tefe", "experimental": true, "method": {},
                 "issued_at": "2026-09-01", "hindcast": {"misses": ["gone"]},
                 "communities": [{"community_id": "geo-a", "class": "monitored"}, {"community_id": "gone"}]}
                """);
        files.put(TEFE, current);

        assertThat(repository.find(TEFE)).containsSame(current);
    }

    @Test
    void aReportIsTranslatedOnceUntilANewOneIsPublished() {
        files.put(TEFE, report(OLD_IDS));
        EarlyWarningReport first = repository.find(TEFE).orElseThrow();

        assertThat(repository.find(TEFE)).containsSame(first);
        files.put(TEFE, report(OLD_IDS.replace("1350", "1300")));
        assertThat(repository.find(TEFE).orElseThrow().json()).contains("1300");
    }

    @Test
    void withoutAReportOrAnAreaFileNothingIsTranslated() {
        EarlyWarningReport other = new EarlyWarningReport(AoiId.of("other"), SchemaVersion.parse("1.2.0"), OLD_IDS);
        files.put(AoiId.of("other"), other);

        assertThat(repository.find(TEFE)).isEmpty();
        assertThat(repository.find(AoiId.of("other"))).containsSame(other);
    }

    @Test
    void aReportThatIsNotJsonIsUnavailable() {
        files.put(TEFE, report("{not json"));

        assertThatThrownBy(() -> repository.find(TEFE)).isInstanceOf(CatalogUnavailableException.class);
    }
}
