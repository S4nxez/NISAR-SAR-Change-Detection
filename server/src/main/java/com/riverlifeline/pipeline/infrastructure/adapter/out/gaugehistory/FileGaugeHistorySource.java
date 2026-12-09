package com.riverlifeline.pipeline.infrastructure.adapter.out.gaugehistory;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.pipeline.application.port.out.GaugeHistorySource;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

/**
 * Reads the gauge histories written by scripts/fetch_gauge_history.py under a data folder: the area's own gauge in
 * {@code aois/<id>/gauge_history.json}, each upstream gauge in {@code aois/<id>/upstream/<station>.json}. Each file is
 * {@code {"station_code", "datum_changes": [{"note"}], "days": [["YYYY-MM-DD", level_cm]]}}.
 */
public class FileGaugeHistorySource implements GaugeHistorySource {
    static final String GAUGE_FILE = "gauge_history.json";
    static final String UPSTREAM_DIR = "upstream";

    private final Path directory;
    private final ObjectMapper json;

    public FileGaugeHistorySource(Path directory, ObjectMapper json) {
        this.directory = directory;
        this.json = json;
    }

    @Override
    public Optional<GaugeHistory> history(AreaId area, String station) throws IOException {
        Path aoi = directory.resolve("aois").resolve(area.value());
        Optional<GaugeHistory> own = read(aoi.resolve(GAUGE_FILE), station);
        if (own.isPresent() && own.get().station().equals(station)) {
            return own;
        }
        if (!station.matches("[A-Za-z0-9_-]+")) {
            return Optional.empty();
        }
        return read(aoi.resolve(UPSTREAM_DIR).resolve(station + ".json"), station)
                .filter(history -> history.station().equals(station));
    }

    /** The history in {@code file}, under the station code it names (else {@code fallback}); empty without the file. */
    private Optional<GaugeHistory> read(Path file, String fallback) throws IOException {
        if (!Files.isRegularFile(file)) {
            return Optional.empty();
        }
        JsonNode root = json.readTree(file.toFile());
        if (root == null || !root.isObject() || !root.path("days").isArray()) {
            throw new IOException(file + " is not a gauge history (no days)");
        }
        String station =
                root.hasNonNull("station_code") ? root.get("station_code").asText() : fallback;
        List<String> notes = new ArrayList<>();
        root.path("datum_changes").forEach(change -> {
            if (change.hasNonNull("note") && !change.get("note").asText().isBlank()) {
                notes.add(change.get("note").asText().strip());
            }
        });
        List<GaugeDay> days = new ArrayList<>();
        for (JsonNode day : root.get("days")) {
            if (!day.isArray() || day.size() < 2 || !day.get(1).isNumber()) {
                continue;
            }
            double level = day.get(1).asDouble();
            if (Double.isFinite(level)) {
                days.add(new GaugeDay(LocalDate.parse(day.get(0).asText()), level));
            }
        }
        days.sort(Comparator.comparing(GaugeDay::day));
        return Optional.of(new GaugeHistory(station, notes.isEmpty() ? null : String.join("; ", notes), days));
    }
}
