package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.monitoring.application.port.out.EarlyWarningRepository;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import java.io.IOException;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The early warning of the latest issue day among several sources: the ones the pipeline builds and one published by
 * hand. On the same day the first source wins. A report's issue day is read once per report.
 */
public final class NewestEarlyWarningRepository implements EarlyWarningRepository {
    private final List<EarlyWarningRepository> sources;
    private final ObjectMapper json;
    // The issue day of the last report seen of each source and area: sources hand out the same report until it changes
    private final Map<String, Dated> days = new ConcurrentHashMap<>();

    private record Dated(EarlyWarningReport report, LocalDate issuedAt) {}

    public NewestEarlyWarningRepository(List<EarlyWarningRepository> sources, ObjectMapper json) {
        this.sources = List.copyOf(sources);
        this.json = json;
    }

    @Override
    public Optional<EarlyWarningReport> find(AoiId aoiId) {
        EarlyWarningReport best = null;
        LocalDate bestDay = null;
        for (int i = 0; i < sources.size(); i++) {
            Optional<EarlyWarningReport> report = sources.get(i).find(aoiId);
            if (report.isEmpty()) {
                continue;
            }
            LocalDate day = issuedAt(i + "/" + aoiId.value(), report.get());
            if (best == null || (day != null && (bestDay == null || day.isAfter(bestDay)))) {
                best = report.get();
                bestDay = day;
            }
        }
        return Optional.ofNullable(best);
    }

    /** The report's {@code issued_at}; null when it is not a date. */
    private LocalDate issuedAt(String key, EarlyWarningReport report) {
        Dated last = days.get(key);
        if (last != null && last.report() == report) {
            return last.issuedAt();
        }
        LocalDate day;
        try {
            day = LocalDate.parse(json.readTree(report.json()).path("issued_at").asText());
        } catch (IOException | RuntimeException e) {
            day = null;
        }
        days.put(key, new Dated(report, day));
        return day;
    }
}
