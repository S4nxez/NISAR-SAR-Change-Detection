package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import java.time.Instant;
import java.time.LocalDate;
import java.util.Optional;

/** The early warnings the pipeline stored (table {@code early_warning}, V9). */
public interface EarlyWarningRows {
    /** The issue day and storing time of an area's latest early warning; empty when it has none. */
    Optional<Stamp> latest(String areaId);

    /** The document of an area's early warning of one issue day; empty when there is none. */
    Optional<String> report(String areaId, LocalDate issuedAt);

    record Stamp(LocalDate issuedAt, Instant storedAt) {}
}
