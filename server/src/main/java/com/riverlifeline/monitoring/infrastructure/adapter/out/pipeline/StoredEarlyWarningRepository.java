package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.monitoring.application.port.out.EarlyWarningRepository;
import com.riverlifeline.monitoring.domain.exception.CatalogUnavailableException;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import com.riverlifeline.monitoring.infrastructure.adapter.out.filesystem.FileSystemEarlyWarningRepository;
import java.io.IOException;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The latest early warning the pipeline's {@code build_early_warning} jobs stored for an area. A stored report is read
 * once: it is read again only when a newer one (or the same day's again) is stored, so each request costs one small
 * query.
 */
public final class StoredEarlyWarningRepository implements EarlyWarningRepository {
    private final EarlyWarningRows rows;
    private final ObjectMapper json;
    private final Map<AoiId, Loaded> cache = new ConcurrentHashMap<>();

    private record Loaded(EarlyWarningRows.Stamp stamp, EarlyWarningReport report) {}

    public StoredEarlyWarningRepository(EarlyWarningRows rows, ObjectMapper json) {
        this.rows = rows;
        this.json = json;
    }

    @Override
    public Optional<EarlyWarningReport> find(AoiId aoiId) {
        Optional<EarlyWarningRows.Stamp> stamp = rows.latest(aoiId.value());
        if (stamp.isEmpty()) {
            cache.remove(aoiId);
            return Optional.empty();
        }
        Loaded last = cache.get(aoiId);
        if (last != null && last.stamp().equals(stamp.get())) {
            return Optional.of(last.report());
        }
        Optional<String> text = rows.report(aoiId.value(), stamp.get().issuedAt());
        if (text.isEmpty()) {
            return Optional.empty();
        }
        try {
            EarlyWarningReport report = FileSystemEarlyWarningRepository.parse(aoiId, text.get(), json);
            cache.put(aoiId, new Loaded(stamp.get(), report));
            return Optional.of(report);
        } catch (IOException | RuntimeException e) {
            throw new CatalogUnavailableException(aoiId, "invalid stored early warning: " + e.getMessage(), e);
        }
    }
}
