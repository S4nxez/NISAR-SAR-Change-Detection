package com.riverlifeline.pipeline.application.service;

import com.riverlifeline.pipeline.application.port.out.AreaCatalog;
import com.riverlifeline.pipeline.application.port.out.JobRepository;
import com.riverlifeline.pipeline.application.port.out.RasterSink;
import com.riverlifeline.pipeline.application.port.out.SceneRepository;
import com.riverlifeline.pipeline.application.port.out.SceneRepository.SceneCandidate;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.job.JobInputs;
import com.riverlifeline.pipeline.domain.model.job.JobInputs.Sentinel1Date;
import com.riverlifeline.pipeline.domain.model.job.JobSubject;
import com.riverlifeline.pipeline.domain.model.job.JobType;
import com.riverlifeline.pipeline.domain.model.raster.RasterRef;
import java.io.IOException;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.TreeMap;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * The Sentinel-1 archive over each area, judged date by date ({@code assess_scene}) as observations for the early
 * warning's thresholds (docs/early-warning.md). The search records every date since {@link Settings#from()}; staging
 * reads a date's tiles and queues its job, never judged dates first and the newest of them first, at most
 * {@link Settings#stagedJobs()} with inputs on disk at once. A date judged with an earlier version of the area files is
 * judged again. Areas without a Sentinel-1 method are left out.
 */
public final class SceneArchiveService {
    private static final Logger log = LoggerFactory.getLogger(SceneArchiveService.class);
    private static final int MAX_BACKOFF_STEPS = 5;

    /**
     * @param from the archive's first day; null turns the archive off
     * @param stagedJobs most {@code assess_scene} jobs with their inputs on disk at once
     */
    public record Settings(LocalDate from, int stagedJobs) {
        public Settings {
            if (stagedJobs < 1) {
                throw new IllegalArgumentException("stagedJobs must be positive");
            }
        }

        public boolean enabled() {
            return from != null;
        }
    }

    private enum Staged {
        QUEUED,
        FAILED,
        ALREADY_QUEUED
    }

    private final AreaCatalog areas;
    private final SceneRepository scenes;
    private final JobRepository jobs;
    private final Sentinel1Scenes sentinel1;
    private final JobFactory factory;
    private final RasterSink inputs;
    private final Duration retryBase;
    private final Settings settings;
    private final Clock clock;

    public SceneArchiveService(
            AreaCatalog areas,
            SceneRepository scenes,
            JobRepository jobs,
            Sentinel1Scenes sentinel1,
            JobFactory factory,
            RasterSink inputSink,
            PipelineSettings pipeline,
            Settings settings,
            Clock clock) {
        this.areas = Objects.requireNonNull(areas, "areas");
        this.scenes = Objects.requireNonNull(scenes, "scenes");
        this.jobs = Objects.requireNonNull(jobs, "jobs");
        this.sentinel1 = Objects.requireNonNull(sentinel1, "sentinel1");
        this.factory = Objects.requireNonNull(factory, "factory");
        this.inputs = Objects.requireNonNull(inputSink, "inputSink");
        this.retryBase = pipeline.stagingRetry().dividedBy(1L << MAX_BACKOFF_STEPS);
        this.settings = Objects.requireNonNull(settings, "settings");
        this.clock = Objects.requireNonNull(clock, "clock");
    }

    /** Searches the archive year by year and records every date with a scene; returns how many dates were found. */
    public int discover() {
        if (!settings.enabled()) {
            return 0;
        }
        LocalDate today = LocalDate.now(clock.withZone(ZoneOffset.UTC));
        int found = 0;
        for (Area area : archived()) {
            try {
                Map<LocalDate, List<Scene>> byDate = new TreeMap<>();
                for (int year = settings.from().getYear(); year <= today.getYear(); year++) {
                    LocalDate from = later(settings.from(), LocalDate.of(year, 1, 1));
                    LocalDate to = earlier(today, LocalDate.of(year, 12, 31));
                    if (from.isAfter(to)) {
                        continue;
                    }
                    for (Scene scene : sentinel1.search(area.grid().bbox(), from, to)) {
                        byDate.computeIfAbsent(scene.date(), d -> new ArrayList<>())
                                .add(scene);
                    }
                }
                Instant now = clock.instant();
                byDate.forEach((date, list) -> scenes.saveDiscovered(area.id(), date, list, now));
                found += byDate.size();
                log.info("Sentinel-1 archive over {}: {} dates since {}", area.id(), byDate.size(), settings.from());
            } catch (IOException | RuntimeException e) {
                log.warn("Sentinel-1 archive search over {} failed: {}", area.id(), e.toString());
            }
        }
        return found;
    }

    /** Stages archive dates until the budget is used or none is due; returns how many jobs were queued. */
    public int stage() {
        if (!settings.enabled()) {
            return 0;
        }
        int queued = 0;
        for (Area area : archived()) {
            while (jobs.countActive(JobType.ASSESS_SCENE) < settings.stagedJobs()) {
                Optional<SceneCandidate> next = scenes.nextToStage(area.id(), area.digest(), clock.instant());
                if (next.isEmpty()) {
                    break;
                }
                Staged staged = stage(area, next.get());
                if (staged == Staged.ALREADY_QUEUED) {
                    break;
                }
                if (staged == Staged.QUEUED) {
                    queued++;
                }
            }
        }
        return queued;
    }

    private Staged stage(Area area, SceneCandidate candidate) {
        Instant now = clock.instant();
        try {
            List<RasterRef> tiles = new ArrayList<>();
            for (Scene scene : candidate.scenes()) {
                // assess_scene judges the date on the area grid: the scene is read at its pixel
                sentinel1.read(scene, area.grid(), area.grid().pixelM(), inputs).ifPresent(tiles::add);
            }
            if (tiles.isEmpty()) {
                scenes.stagingFailed(area.id(), candidate.date(), "no tile reaches the area", null);
                return Staged.FAILED;
            }
            JobInputs.AssessScene job = new JobInputs.AssessScene(area, new Sentinel1Date(candidate.date(), tiles));
            if (!factory.submit(job, area.id(), JobSubject.scene(area.id(), candidate.date()))) {
                return Staged.ALREADY_QUEUED;
            }
            log.info("Staged the Sentinel-1 scene of {} over {} ({} tiles)", candidate.date(), area.id(), tiles.size());
            return Staged.QUEUED;
        } catch (IOException | RuntimeException e) {
            log.warn("Sentinel-1 scene of {} over {} not staged: {}", candidate.date(), area.id(), e.toString());
            scenes.stagingFailed(area.id(), candidate.date(), e.toString(), retry(candidate, now));
            return Staged.FAILED;
        }
    }

    /** Waits longer after every failed staging of the same date, up to the pipeline's staging retry. */
    private Instant retry(SceneCandidate candidate, Instant now) {
        int step = Math.min(candidate.stagingAttempts(), MAX_BACKOFF_STEPS);
        return now.plus(retryBase.multipliedBy(1L << step));
    }

    private List<Area> archived() {
        return areas.all().stream().filter(a -> a.method().sentinel1() != null).toList();
    }

    private static LocalDate later(LocalDate a, LocalDate b) {
        return a.isAfter(b) ? a : b;
    }

    private static LocalDate earlier(LocalDate a, LocalDate b) {
        return a.isBefore(b) ? a : b;
    }
}
