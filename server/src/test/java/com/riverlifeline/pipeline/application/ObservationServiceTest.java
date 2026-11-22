package com.riverlifeline.pipeline.application;

import static com.riverlifeline.pipeline.PipelineTestData.AREA_ID;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.groups.Tuple.tuple;

import com.riverlifeline.pipeline.PipelineTestData;
import com.riverlifeline.pipeline.application.port.in.EarlyWarningObservations.AreaObservations;
import com.riverlifeline.pipeline.application.port.in.EarlyWarningObservations.Observation;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.application.service.ObservationService;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.job.LeaseId;
import com.riverlifeline.pipeline.domain.model.pass.NisarPass;
import com.riverlifeline.pipeline.domain.model.raster.ResultRasterName;
import com.riverlifeline.pipeline.domain.model.result.Classification;
import com.riverlifeline.pipeline.domain.model.result.CommunityClass;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.RouteResult;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import com.riverlifeline.pipeline.domain.model.result.SceneAssessment;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class ObservationServiceTest {
    private final PipelineHarness h = new PipelineHarness();
    private final ObservationService service = new ObservationService(h.areas, h.passes, h.scenes, h.results);

    private static CommunityRoute route(String id, RouteStatus status) {
        return new CommunityRoute(id, new RouteResult(status, null, 0));
    }

    private void scene(String date, CommunityRoute... routes) {
        LocalDate day = LocalDate.parse(date);
        h.scenes.saveDiscovered(AREA_ID, day, List.of(new Scene("S1_" + date, day, "x")), h.clock.instant());
        h.scenes.saveAssessment(
                AREA_ID,
                new SceneAssessment(AREA_ID, day, 0.8, 10, null, List.of(routes), null),
                "digest-1",
                LeaseId.random(),
                h.clock.instant());
    }

    @Test
    void everyJudgedStatusOfTheAreaComesWithTheClassesOldestFirst() {
        NisarPass pass = PipelineTestData.pass("2026-10-23", 161);
        h.passes.saveDiscovered(AREA_ID, pass, h.clock.instant());
        h.passes.saveAssessment(
                AREA_ID,
                PipelineTestData.assessment(
                        pass.info().id(), Map.of(ResultRasterName.WATER, PipelineTestData.classes())),
                Map.of(),
                "digest-1",
                LeaseId.random(),
                h.clock.instant());
        scene("2024-10-09", route("a", RouteStatus.ISOLATED), route("b", RouteStatus.NO_DATA));
        scene("2025-10-04", route("a", RouteStatus.NO_DATA), route("b", RouteStatus.NO_DATA));
        h.results.saveClassification(
                new Classification(
                        AREA_ID, Map.of("a", CommunityClass.MONITORED, "b", CommunityClass.INLAND), List.of()),
                h.clock.instant());

        AreaObservations found = service.of("lake").orElseThrow();

        assertThat(found.area()).isEqualTo(AREA_ID);
        assertThat(found.classes()).containsEntry("a", CommunityClass.MONITORED);
        assertThat(found.observations())
                .extracting(Observation::id, Observation::sensor)
                .containsExactly(tuple("sentinel1-2024-10-09", "sentinel1"), tuple("2026-10-23_t161A", "nisar"));
        assertThat(found.observations().get(0).statuses()).containsOnlyKeys("a"); // no_data left out
    }

    @Test
    void anUnknownOrMalformedAreaHasNoObservations() {
        assertThat(service.of("nowhere")).isEmpty();
        assertThat(service.of("../etc")).isEmpty();
        assertThat(service.of(new AreaId("lake").value()).orElseThrow().observations())
                .isEmpty();
    }
}
