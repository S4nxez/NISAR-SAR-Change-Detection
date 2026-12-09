package com.riverlifeline.pipeline.application.service;

import com.riverlifeline.pipeline.application.port.in.EarlyWarningObservations;
import com.riverlifeline.pipeline.application.port.in.EarlyWarningObservations.AreaObservations;
import com.riverlifeline.pipeline.application.port.out.AreaCatalog;
import com.riverlifeline.pipeline.application.port.out.GaugeHistorySource;
import com.riverlifeline.pipeline.application.port.out.GaugeHistorySource.GaugeHistory;
import com.riverlifeline.pipeline.application.port.out.GaugeRepository;
import com.riverlifeline.pipeline.application.port.out.JobRepository;
import com.riverlifeline.pipeline.application.port.out.ResultRepository;
import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.area.GaugeStation;
import com.riverlifeline.pipeline.domain.model.job.JobInputs;
import com.riverlifeline.pipeline.domain.model.job.JobInputs.GaugeRecord;
import com.riverlifeline.pipeline.domain.model.job.JobInputs.ObservedStatuses;
import com.riverlifeline.pipeline.domain.model.job.JobSubject;
import com.riverlifeline.pipeline.domain.model.job.JobType;
import com.riverlifeline.pipeline.domain.model.raster.RasterRef;
import java.io.IOException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Queues the experimental early warning of each area (docs/early-warning.md) when the gauge has read a day the last
 * stored one did not know, and at most every {@link Settings#everyDays()}: one {@code build_early_warning} job at a time,
 * since it keeps a worker busy for a long while. It is issued on the gauge's last day, with everything the backend
 * knows by then: the gauges' long histories and their telemetry, the area's classes and every judged observation.
 */
public final class EarlyWarningService {
    private static final Logger log = LoggerFactory.getLogger(EarlyWarningService.class);

    private final AreaCatalog areas;
    private final GaugeRepository gauges;
    private final GaugeHistorySource histories;
    private final EarlyWarningObservations observations;
    private final ResultRepository results;
    private final OccurrenceService occurrence;
    private final JobRepository jobs;
    private final JobFactory factory;
    private final Settings settings;

    /**
     * @param everyDays least days between two issues of an area
     * @param hindcastIssues past issue dates of the radar hindcast
     * @param recordFirst first day of the gauge years the water occurrence covers
     * @param recordLast last day of them
     * @param forecastDays days of the level forecast
     * @param levelHindcastFrom first issue of the long hindcast of the level forecast (its last is {@link
     *     #LEVEL_HINDCAST_LAG_DAYS} before the issue); null leaves it out
     */
    public record Settings(
            int everyDays,
            List<LocalDate> hindcastIssues,
            LocalDate recordFirst,
            LocalDate recordLast,
            int forecastDays,
            LocalDate levelHindcastFrom) {
        public Settings {
            if (everyDays < 1 || forecastDays < 1) {
                throw new IllegalArgumentException("everyDays and forecastDays must be positive");
            }
            hindcastIssues = List.copyOf(hindcastIssues);
            Objects.requireNonNull(recordFirst, "recordFirst");
            Objects.requireNonNull(recordLast, "recordLast");
        }
    }

    /** The long hindcast ends this many days before the issue, so each of its forecasts can be scored. */
    static final int LEVEL_HINDCAST_LAG_DAYS = 30;

    public EarlyWarningService(
            AreaCatalog areas,
            GaugeRepository gauges,
            GaugeHistorySource histories,
            EarlyWarningObservations observations,
            ResultRepository results,
            OccurrenceService occurrence,
            JobRepository jobs,
            JobFactory factory,
            Settings settings) {
        this.areas = Objects.requireNonNull(areas, "areas");
        this.gauges = Objects.requireNonNull(gauges, "gauges");
        this.histories = Objects.requireNonNull(histories, "histories");
        this.observations = Objects.requireNonNull(observations, "observations");
        this.results = Objects.requireNonNull(results, "results");
        this.occurrence = Objects.requireNonNull(occurrence, "occurrence");
        this.jobs = Objects.requireNonNull(jobs, "jobs");
        this.factory = Objects.requireNonNull(factory, "factory");
        this.settings = Objects.requireNonNull(settings, "settings");
    }

    /**
     * The day a new early warning is to be issued on: the gauge's last day, when the last stored one was issued before
     * it and at least {@code everyDays} before it. Empty when the gauge has no day or nothing is due.
     */
    public static Optional<LocalDate> due(
            Optional<LocalDate> lastGaugeDay, Optional<LocalDate> lastIssue, int everyDays) {
        if (lastGaugeDay.isEmpty()) {
            return Optional.empty();
        }
        LocalDate day = lastGaugeDay.get();
        if (lastIssue.isPresent() && day.isBefore(lastIssue.get().plusDays(everyDays))) {
            return Optional.empty();
        }
        return Optional.of(day);
    }

    /** Queues one area's early warning that is due, if no early warning is waiting or running. */
    public void queue() {
        if (jobs.countActive(JobType.BUILD_EARLY_WARNING) > 0) {
            return;
        }
        for (Area area : areas.all()) {
            try {
                if (queue(area)) {
                    return;
                }
            } catch (Exception e) {
                log.warn("Early warning of {} not queued: {}", area.id(), e.toString());
            }
        }
    }

    private boolean queue(Area area) throws IOException {
        if (area.gauge() == null) {
            return false;
        }
        Optional<LocalDate> issuedAt = due(
                gauges.latestDay(area.gauge().code()),
                results.latestEarlyWarningIssue(area.id()),
                settings.everyDays());
        if (issuedAt.isEmpty()) {
            return false;
        }
        Optional<GaugeHistory> history =
                histories.history(area.id(), area.gauge().code());
        if (history.isEmpty() || history.get().days().isEmpty()) {
            log.info(
                    "{}: no history of gauge {}, so no early warning",
                    area.id(),
                    area.gauge().code());
            return false;
        }
        Optional<RasterRef> water = occurrence.occurrence(area);
        if (water.isEmpty()) {
            log.info("{}: no water occurrence, so no early warning", area.id());
            return false;
        }
        Optional<AreaObservations> observed = observations.of(area.id().value());
        if (observed.isEmpty()) {
            return false;
        }
        JobInputs inputs = inputs(area, issuedAt.get(), water.get(), history.get(), observed.get());
        boolean queued = factory.submit(inputs, area.id(), JobSubject.earlyWarning(area.id(), issuedAt.get()));
        if (queued) {
            log.info("{}: early warning of {} queued", area.id(), issuedAt.get());
        }
        return queued;
    }

    private JobInputs inputs(
            Area area, LocalDate issuedAt, RasterRef water, GaugeHistory history, AreaObservations observed)
            throws IOException {
        List<GaugeRecord> upstream = new ArrayList<>();
        for (GaugeStation station : area.upstreamGauges()) {
            Optional<GaugeHistory> upstreamHistory = histories.history(area.id(), station.code());
            if (upstreamHistory.isEmpty() || upstreamHistory.get().days().isEmpty()) {
                log.info("{}: no history of upstream gauge {}, left out", area.id(), station.code());
                continue;
            }
            upstream.add(record(upstreamHistory.get()));
        }
        List<ObservedStatuses> statuses = observed.observations().stream()
                .map(o -> new ObservedStatuses(o.id(), o.sensor(), o.date(), o.statuses()))
                .toList();
        LocalDate levelFrom = settings.levelHindcastFrom();
        LocalDate levelTo = issuedAt.minusDays(LEVEL_HINDCAST_LAG_DAYS);
        boolean levelHindcast = levelFrom != null && !levelTo.isBefore(levelFrom);
        return new JobInputs.BuildEarlyWarning(
                area,
                water,
                issuedAt,
                settings.hindcastIssues(),
                settings.recordFirst(),
                settings.recordLast(),
                settings.forecastDays(),
                levelHindcast ? levelFrom : null,
                levelHindcast ? levelTo : null,
                record(history),
                upstream,
                observed.classes(),
                statuses);
    }

    /** A history with every telemetry day the backend keeps of its station. */
    private GaugeRecord record(GaugeHistory history) {
        return new GaugeRecord(
                history.station(),
                history.datumNote(),
                history.days(),
                gauges.between(history.station(), GaugeRecordService.FIRST, GaugeRecordService.LAST));
    }
}
