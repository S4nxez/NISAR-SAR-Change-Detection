package com.riverlifeline.pipeline.application;

import static com.riverlifeline.pipeline.PipelineTestData.AREA_ID;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.riverlifeline.pipeline.PipelineFakes.SceneRow;
import com.riverlifeline.pipeline.PipelineTestData;
import com.riverlifeline.pipeline.application.exception.InvalidResultException;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.application.service.SceneArchiveService;
import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.job.JobInputs;
import com.riverlifeline.pipeline.domain.model.job.JobState;
import com.riverlifeline.pipeline.domain.model.job.JobType;
import com.riverlifeline.pipeline.domain.model.job.LeasedJob;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.RouteResult;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import com.riverlifeline.pipeline.domain.model.result.SceneAssessment;
import java.time.Duration;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import org.junit.jupiter.api.Test;

class SceneArchiveServiceTest {
    private final PipelineHarness h = new PipelineHarness();

    private static LocalDate day(String date) {
        return LocalDate.parse(date);
    }

    private void found(String... dates) {
        for (String date : dates) {
            h.sentinel1.scenes.add(new Scene("S1_" + date, day(date), "https://pc/" + date + ".tif"));
        }
    }

    private static SceneAssessment assessment(String date, RouteStatus a, RouteStatus b) {
        return new SceneAssessment(
                AREA_ID,
                day(date),
                0.7,
                12.5,
                new RouteResult(RouteStatus.CONNECTED, 100, 0),
                List.of(
                        new CommunityRoute("a", new RouteResult(a, null, 0)),
                        new CommunityRoute("b", new RouteResult(b, null, 0))),
                40.0);
    }

    @Test
    void theSearchRecordsEveryDateSinceTheArchiveStartYearByYear() {
        found("2024-05-30", "2024-06-10", "2025-03-01", "2026-11-10");
        h.sentinel1.scenes.add(new Scene("S1_2024-06-10_b", day("2024-06-10"), "https://pc/b.tif"));

        assertThat(h.archive().discover()).isEqualTo(3);

        assertThat(h.sentinel1.searches)
                .extracting(range -> range[0] + "/" + range[1])
                .containsExactly("2024-06-01/2024-12-31", "2025-01-01/2025-12-31", "2026-01-01/2026-11-14");
        assertThat(h.scenes.rows).containsOnlyKeys("lake/2024-06-10", "lake/2025-03-01", "lake/2026-11-10");
        assertThat(h.scenes.row(AREA_ID, day("2024-06-10")).scenes).hasSize(2);
    }

    @Test
    void withoutAStartOrASentinel1MethodNothingIsSearched() {
        found("2025-03-01");
        h.archiveSettings = new SceneArchiveService.Settings(null, 1);

        assertThat(h.archive().discover()).isZero();
        assertThat(h.archive().stage()).isZero();

        h.archiveSettings = new SceneArchiveService.Settings(day("2024-06-01"), 1);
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
                        PipelineTestData.method(null),
                        area.gauge(),
                        area.upstreamGauges(),
                        area.digest()));
        assertThat(h.archive().discover()).isZero();
        assertThat(h.sentinel1.searches).isEmpty();
    }

    @Test
    void theNewestDateIsStagedFirstWithItsTilesWithinTheBudget() {
        found("2024-10-09", "2025-10-04", "2026-10-20");
        h.archive().discover();

        assertThat(h.archive().stage()).isEqualTo(1);
        assertThat(h.archive().stage()).isZero(); // one job with inputs on disk at a time

        JobInputs.AssessScene inputs = h.encoder.of(JobInputs.AssessScene.class).get(0);
        assertThat(inputs.scene().date()).isEqualTo(day("2026-10-20"));
        assertThat(inputs.scene().tiles()).hasSize(1);
        assertThat(inputs.area().id()).isEqualTo(AREA_ID);
        var job = h.jobs.ofType(JobType.ASSESS_SCENE).get(0);
        assertThat(job.job.subject()).isEqualTo("lake/sentinel1/2026-10-20");
        assertThat(job.rasters).hasSize(1);
    }

    @Test
    void aSceneIsReadAtTheAreaPixelEvenWhenThePassesReadSentinel1AtFullResolution() {
        h.areas.areas.set(0, PipelineTestData.area("digest-1", PipelineTestData.fullResolutionSentinel1()));
        found("2026-10-20");
        h.archive().discover();

        assertThat(h.archive().stage()).isEqualTo(1);

        assertThat(h.sentinel1.pixels).containsOnly(PipelineTestData.GRID.pixelM());
    }

    @Test
    void aDateNoTileReachesIsGivenUpAndAFailedReadIsTriedAgainLater() {
        h.sentinel1.scenes.add(new Scene("off_2026-10-20", day("2026-10-20"), "https://pc/off.tif"));
        found("2025-10-04");
        h.sentinel1.broken.add("S1_2025-10-04");
        h.archive().discover();

        assertThat(h.archive().stage()).isZero();

        SceneRow outside = h.scenes.row(AREA_ID, day("2026-10-20"));
        assertThat(outside.givenUp).isTrue();
        assertThat(outside.stagingError).isEqualTo("no tile reaches the area");
        SceneRow failed = h.scenes.row(AREA_ID, day("2025-10-04"));
        assertThat(failed.givenUp).isFalse();
        assertThat(failed.stagingAfter).isAfter(h.clock.instant());
        assertThat(failed.stagingAfter).isBefore(h.clock.instant().plus(Duration.ofHours(24)));
        assertThat(h.jobs.jobs).isEmpty();
    }

    @Test
    void anAcceptedSceneIsStoredAndADateJudgedWithOlderAreaFilesIsJudgedAgain() {
        found("2026-10-20");
        h.archive().discover();
        h.archive().stage();
        LeasedJob job = h.worker.next(Set.of("assess_scene"), Set.of(1)).orElseThrow();
        h.decoder.results.put("ok", assessment("2026-10-20", RouteStatus.ISOLATED, RouteStatus.NO_DATA));

        h.worker.complete(job.lease().value(), "ok");

        SceneRow row = h.scenes.row(AREA_ID, day("2026-10-20"));
        assertThat(row.assessment.communities()).hasSize(2);
        assertThat(row.digest).isEqualTo("digest-1");
        assertThat(h.jobs.ofType(JobType.ASSESS_SCENE).get(0).job.state()).isEqualTo(JobState.DONE);
        assertThat(h.jobs.ofType(JobType.CLASSIFY_COMMUNITIES)).isEmpty(); // never part of the main record
        assertThat(h.archive().stage()).isZero();

        h.areas.areas.set(0, PipelineTestData.area("digest-2"));
        assertThat(h.archive().stage()).isEqualTo(1);
    }

    @Test
    void aSceneResultAboutAnotherDateOrMissingACommunityIsRefused() {
        found("2026-10-20");
        h.archive().discover();
        h.archive().stage();
        LeasedJob job = h.worker.next(Set.of("assess_scene"), Set.of(1)).orElseThrow();
        h.decoder.results.put("other", assessment("2026-10-08", RouteStatus.ISOLATED, RouteStatus.ISOLATED));
        h.decoder.results.put(
                "short",
                new SceneAssessment(
                        AREA_ID,
                        day("2026-10-20"),
                        0.7,
                        1,
                        null,
                        List.of(new CommunityRoute("a", new RouteResult(RouteStatus.CONNECTED, 60, 0))),
                        null));

        assertThatThrownBy(() -> h.worker.complete(job.lease().value(), "other"))
                .isInstanceOf(InvalidResultException.class)
                .hasMessageContaining("not the job's scene");
        assertThatThrownBy(() -> h.worker.complete(job.lease().value(), "short"))
                .isInstanceOf(InvalidResultException.class)
                .hasMessageContaining("one route per community");
    }

    @Test
    void aSceneWhoseJobFailsForGoodWaitsOrIsGivenUp() {
        found("2026-10-20", "2026-10-08");
        h.archive().discover();
        h.archive().stage();
        LeasedJob first = h.worker.next(Set.of("assess_scene"), Set.of(1)).orElseThrow();

        h.worker.fail(first.lease().value(), "InvalidJob: assess_scene needs the area's Sentinel-1 method", false);

        assertThat(h.scenes.row(AREA_ID, day("2026-10-20")).givenUp).isTrue();
        h.archive().stage();
        LeasedJob second = h.worker.next(Set.of("assess_scene"), Set.of(1)).orElseThrow();
        h.worker.fail(second.lease().value(), "MemoryError", true);
        h.worker.fail(
                h.worker
                        .next(Set.of("assess_scene"), Set.of(1))
                        .orElseThrow()
                        .lease()
                        .value(),
                "MemoryError",
                true);

        SceneRow waiting = h.scenes.row(AREA_ID, day("2026-10-08"));
        assertThat(waiting.givenUp).isFalse();
        assertThat(waiting.stagingAfter).isEqualTo(h.clock.instant().plus(Duration.ofHours(24)));
    }
}
