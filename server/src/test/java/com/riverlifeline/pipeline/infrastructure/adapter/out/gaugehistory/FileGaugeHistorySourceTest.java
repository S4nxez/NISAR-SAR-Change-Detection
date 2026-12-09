package com.riverlifeline.pipeline.infrastructure.adapter.out.gaugehistory;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.pipeline.application.port.out.GaugeHistorySource.GaugeHistory;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class FileGaugeHistorySourceTest {
    private static final AreaId TEFE = new AreaId("tefe");

    @TempDir
    Path data;

    private FileGaugeHistorySource source;
    private Path aoi;

    @BeforeEach
    void aDataFolder() throws IOException {
        aoi = Files.createDirectories(data.resolve("aois/tefe/upstream"));
        source = new FileGaugeHistorySource(data, new ObjectMapper());
    }

    @Test
    void theAreasGaugeIsReadOldestFirstWithItsDatumNotes() throws IOException {
        Files.writeString(aoi.getParent().resolve("gauge_history.json"), """
                {"station_code": "12900001",
                 "datum_changes": [{"note": "moved +497 cm"}, {"note": "  "}, {"note": "second change"}],
                 "days": [["2026-11-14", 822.5], ["1990-01-01", 1500], ["1990-01-02", null], "junk"]}""");

        GaugeHistory history = source.history(TEFE, "12900001").orElseThrow();

        assertThat(history.station()).isEqualTo("12900001");
        assertThat(history.datumNote()).isEqualTo("moved +497 cm; second change");
        assertThat(history.days())
                .containsExactly(
                        new GaugeDay(LocalDate.parse("1990-01-01"), 1500),
                        new GaugeDay(LocalDate.parse("2026-11-14"), 822.5));
    }

    @Test
    void anUpstreamGaugeIsReadFromItsOwnFile() throws IOException {
        Files.writeString(aoi.getParent().resolve("gauge_history.json"), """
                {"station_code": "12900001", "days": [["2026-11-14", 822.5]]}""");
        Files.writeString(aoi.resolve("12351000.json"), """
                {"station_code": "12351000", "days": [["2026-06-30", 900]]}""");

        GaugeHistory history = source.history(TEFE, "12351000").orElseThrow();

        assertThat(history.datumNote()).isNull();
        assertThat(history.days()).hasSize(1);
    }

    @Test
    void aMissingFileOrAnotherStationsFileIsNoHistory() throws IOException {
        assertThat(source.history(TEFE, "12900001")).isEmpty();
        assertThat(source.history(new AreaId("other"), "12900001")).isEmpty();
        Files.writeString(aoi.resolve("10100000.json"), """
                {"station_code": "99999999", "days": [["2026-06-30", 900]]}""");
        assertThat(source.history(TEFE, "10100000")).isEmpty();
        assertThat(source.history(TEFE, "../../etc")).isEmpty();
    }

    @Test
    void aFileWithoutDaysIsAnError() throws IOException {
        Files.writeString(aoi.getParent().resolve("gauge_history.json"), "{\"station_code\": \"12900001\"}");

        assertThatThrownBy(() -> source.history(TEFE, "12900001"))
                .isInstanceOf(IOException.class)
                .hasMessageContaining("no days");
    }
}
