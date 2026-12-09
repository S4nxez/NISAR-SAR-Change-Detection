package com.riverlifeline.pipeline.application;

import static com.riverlifeline.pipeline.PipelineTestData.AREA_ID;
import static com.riverlifeline.pipeline.PipelineTestData.STATION;
import static org.assertj.core.api.Assertions.assertThat;

import com.riverlifeline.pipeline.PipelineTestData;
import com.riverlifeline.pipeline.application.port.out.GaugeHistorySource.GaugeHistory;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.application.service.EarlyWarningService;
import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.area.GaugeStation;
import com.riverlifeline.pipeline.domain.model.job.JobInputs;
import com.riverlifeline.pipeline.domain.model.job.JobSubject;
import com.riverlifeline.pipeline.domain.model.job.JobType;
import com.riverlifeline.pipeline.domain.model.job.LeaseId;
import com.riverlifeline.pipeline.domain.model.result.Classification;
import com.riverlifeline.pipeline.domain.model.result.CommunityClass;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.EarlyWarning;
import com.riverlifeline.pipeline.domain.model.result.RouteResult;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import com.riverlifeline.pipeline.domain.model.result.SceneAssessment;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class EarlyWarningServiceTest {
    private static final String UPSTREAM = "12351000";
    private static final String UPSTREAM_WITHOUT_HISTORY = "10100000";
    private static final LocalDate LAST_DAY = LocalDate.parse("2026-12-08");

    private final PipelineHarness h = new PipelineHarness();

    private static GaugeDay day(String date, double cm) {
        return new GaugeDay(LocalDate.parse(date), cm);
    }

    private static Optional<LocalDate> date(String text) {
        return Optional.of(LocalDate.parse(text));
    }

    @BeforeEach
    void anAreaWithAGaugeItsHistoryAndAnUpstreamGauge() {
        Area area = PipelineTestData.area();
        h.areas.areas.set(
                0,
                new Area(
                        area.id(),
                        area.name(),
                        area.grid(),
                        area.hub(),
                        area.river(),
                        area.communities(),
                        area.method(),
                        area.gauge(),
                        List.of(
                                new GaugeStation("Upstream", UPSTREAM),
                                new GaugeStation("Upstream without history", UPSTREAM_WITHOUT_HISTORY)),
                        area.digest()));
        h.histories.histories.put(
                STATION,
                new GaugeHistory(STATION, "moved +497 cm", List.of(day("1990-01-01", 1500), day("2026-11-14", 822.5))));
        h.histories.histories.put(UPSTREAM, new GaugeHistory(UPSTREAM, null, List.of(day("1990-01-01", 900))));
        h.gauges.save(STATION, List.of(day("2026-12-07", 760), day("2026-12-08", 755)));
        h.gauges.save(UPSTREAM, List.of(day("2026-12-08", 400)));
        h.results.saveClassification(
                new Classification(
                        AREA_ID, Map.of("a", CommunityClass.MONITORED, "b", CommunityClass.INLAND), List.of()),
                h.clock.instant());
        LocalDate scene = LocalDate.parse("2025-10-04");
        h.scenes.saveDiscovered(AREA_ID, scene, List.of(new Scene("S1", scene, "x")), h.clock.instant());
        h.scenes.saveAssessment(
                AREA_ID,
                new SceneAssessment(
                        AREA_ID,
                        scene,
                        0.8,
                        10,
                        null,
                        List.of(
                                new CommunityRoute("a", new RouteResult(RouteStatus.ISOLATED, null, 0)),
                                new CommunityRoute("b", new RouteResult(RouteStatus.NO_DATA, null, 0))),
                        null),
                "digest-1",
                LeaseId.random(),
                h.clock.instant());
    }

    private List<JobInputs.BuildEarlyWarning> queued() {
        return h.encoder.of(JobInputs.BuildEarlyWarning.class);
    }

    @Test
    void anEarlyWarningIsDueOnTheGaugesLastDayOnceTheLastOneIsOldEnough() {
        assertThat(EarlyWarningService.due(Optional.empty(), Optional.empty(), 1))
                .isEmpty();
        assertThat(EarlyWarningService.due(date("2026-12-08"), Optional.empty(), 1))
                .isEqualTo(date("2026-12-08"));
        assertThat(EarlyWarningService.due(date("2026-12-08"), date("2026-12-08"), 1))
                .isEmpty();
        assertThat(EarlyWarningService.due(date("2026-12-08"), date("2026-12-07"), 1))
                .isEqualTo(date("2026-12-08"));
        assertThat(EarlyWarningService.due(date("2026-12-08"), date("2026-12-07"), 3))
                .isEmpty();
        assertThat(EarlyWarningService.due(date("2026-12-10"), date("2026-12-07"), 3))
                .isEqualTo(date("2026-12-10"));
        // A gauge that went back (a day deleted) never issues one older than the last
        assertThat(EarlyWarningService.due(date("2026-12-05"), date("2026-12-07"), 1))
                .isEmpty();
    }

    @Test
    void theJobCarriesTheHistoriesTheirTelemetryTheClassesAndTheObservations() {
        h.tasks.queueEarlyWarnings();

        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING))
                .singleElement()
                .satisfies(job -> assertThat(job.job.subject())
                        .isEqualTo(JobSubject.earlyWarning(AREA_ID, LAST_DAY))
                        .isEqualTo("lake/early-warning/2026-12-08"));
        JobInputs.BuildEarlyWarning inputs = queued().get(0);
        assertThat(inputs.issuedAt()).isEqualTo(LAST_DAY);
        assertThat(inputs.gauge().station()).isEqualTo(STATION);
        assertThat(inputs.gauge().datumNote()).isEqualTo("moved +497 cm");
        assertThat(inputs.gauge().history()).hasSize(2);
        assertThat(inputs.gauge().telemetry()).extracting(GaugeDay::levelCm).containsExactly(760.0, 755.0);
        assertThat(inputs.upstream()).singleElement().satisfies(u -> {
            assertThat(u.station()).isEqualTo(UPSTREAM);
            assertThat(u.telemetry()).hasSize(1);
        });
        assertThat(inputs.classes()).containsEntry("a", CommunityClass.MONITORED);
        assertThat(inputs.observations()).singleElement().satisfies(o -> {
            assertThat(o.id()).isEqualTo("sentinel1-2025-10-04");
            assertThat(o.statuses()).containsOnlyKeys("a");
        });
        assertThat(inputs.hindcastIssues()).hasSize(2);
        assertThat(inputs.forecastDays()).isEqualTo(120);
        assertThat(inputs.levelHindcastFirst()).isEqualTo(LocalDate.parse("1990-01-01"));
        assertThat(inputs.levelHindcastLast()).isEqualTo(LAST_DAY.minusDays(30));
        assertThat(inputs.rasters()).containsExactly(inputs.occurrence());
    }

    @Test
    void nothingIsQueuedWhileAnEarlyWarningWaitsOrRuns() {
        h.tasks.queueEarlyWarnings();
        h.gauges.save(STATION, List.of(day("2026-12-09", 750)));

        h.tasks.queueEarlyWarnings();

        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).hasSize(1);
    }

    @Test
    void anAreaWhoseLastIssueKnowsTheGaugesLastDayIsLeftAlone() {
        h.results.saveEarlyWarning(new EarlyWarning(AREA_ID, LAST_DAY, "{}"), h.clock.instant());

        h.tasks.queueEarlyWarnings();

        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();
    }

    @Test
    void theNextDayOfTheGaugeIssuesANewOne() {
        h.results.saveEarlyWarning(new EarlyWarning(AREA_ID, LAST_DAY.minusDays(1), "{}"), h.clock.instant());

        h.tasks.queueEarlyWarnings();

        assertThat(queued()).extracting(JobInputs.BuildEarlyWarning::issuedAt).containsExactly(LAST_DAY);
    }

    @Test
    void withoutTelemetryHistoryOrOccurrenceNothingIsQueued() {
        h.gauges.days.clear();
        h.tasks.queueEarlyWarnings();
        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();

        h.gauges.save(STATION, List.of(day("2026-12-08", 755)));
        h.histories.histories.remove(STATION);
        h.tasks.queueEarlyWarnings();
        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();

        h.histories.histories.put(STATION, new GaugeHistory(STATION, null, List.of(day("1990-01-01", 1500))));
        h.occurrenceSource.present = false;
        h.tasks.queueEarlyWarnings();
        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();

        h.occurrenceSource.present = true;
        h.tasks.queueEarlyWarnings();
        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).hasSize(1);
    }

    @Test
    void aFailingHistoryReadSkipsTheAreaWithoutThrowing() {
        h.histories.failing = true;

        h.tasks.queueEarlyWarnings();

        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();
    }

    @Test
    void anAreaWithoutGaugeHasNoEarlyWarning() {
        Area area = h.areas.areas.get(0);
        h.areas.areas.set(
                0,
                new Area(
                        area.id(),
                        area.name(),
                        area.grid(),
                        area.hub(),
                        area.river(),
                        area.communities(),
                        area.method(),
                        null,
                        List.of(),
                        area.digest()));

        h.tasks.queueEarlyWarnings();

        assertThat(h.jobs.ofType(JobType.BUILD_EARLY_WARNING)).isEmpty();
    }

    @Test
    void withoutALongHindcastStartTheJobLeavesItOut() {
        h.earlyWarningSettings = new EarlyWarningService.Settings(
                1, List.of(), LocalDate.parse("1984-01-01"), LocalDate.parse("2021-12-31"), 120, null);

        h.earlyWarnings().queue();

        JobInputs.BuildEarlyWarning inputs = queued().get(0);
        assertThat(inputs.levelHindcastFirst()).isNull();
        assertThat(inputs.levelHindcastLast()).isNull();
    }
}
