package com.riverlifeline.pipeline.application.service;

import com.riverlifeline.pipeline.application.port.in.EarlyWarningObservations;
import com.riverlifeline.pipeline.application.port.out.AreaCatalog;
import com.riverlifeline.pipeline.application.port.out.PassRepository;
import com.riverlifeline.pipeline.application.port.out.ResultRepository;
import com.riverlifeline.pipeline.application.port.out.SceneRepository;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.job.JobInputs.PassRoutes;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;

/** The classes and every judged status of an area's communities: evaluated NISAR passes and Sentinel-1 scenes. */
public final class ObservationService implements EarlyWarningObservations {
    private final AreaCatalog areas;
    private final PassRepository passes;
    private final SceneRepository scenes;
    private final ResultRepository results;

    public ObservationService(
            AreaCatalog areas, PassRepository passes, SceneRepository scenes, ResultRepository results) {
        this.areas = Objects.requireNonNull(areas, "areas");
        this.passes = Objects.requireNonNull(passes, "passes");
        this.scenes = Objects.requireNonNull(scenes, "scenes");
        this.results = Objects.requireNonNull(results, "results");
    }

    @Override
    public Optional<AreaObservations> of(String areaId) {
        AreaId id;
        try {
            id = new AreaId(areaId);
        } catch (IllegalArgumentException e) {
            return Optional.empty();
        }
        if (areas.find(id).isEmpty()) {
            return Optional.empty();
        }
        List<Observation> out = new ArrayList<>();
        for (PassRoutes pass : passes.evaluatedRoutes(id)) {
            add(out, pass.passId().value(), Observation.NISAR, pass.date(), pass.communities());
        }
        for (SceneRepository.SceneRoutes scene : scenes.assessedRoutes(id)) {
            add(out, "sentinel1-" + scene.date(), Observation.SENTINEL1, scene.date(), scene.communities());
        }
        out.sort(Comparator.comparing(Observation::date).thenComparing(Observation::id));
        return Optional.of(new AreaObservations(id, results.classes(id), out));
    }

    /** Adds the statuses the pass or scene judged (no {@code no_data}); one that judged none is left out. */
    private static void add(
            List<Observation> out, String id, String sensor, LocalDate date, List<CommunityRoute> routes) {
        Map<String, RouteStatus> judged = new LinkedHashMap<>();
        for (CommunityRoute route : routes) {
            if (route.route().status() != RouteStatus.NO_DATA) {
                judged.put(route.communityId(), route.route().status());
            }
        }
        if (!judged.isEmpty()) {
            out.add(new Observation(id, sensor, date, judged));
        }
    }
}
