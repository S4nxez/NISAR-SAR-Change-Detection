package com.riverlifeline.pipeline.application.port.out;

import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.job.LeaseId;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.SceneAssessment;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

/** The Sentinel-1 archive over each area, one row per date: found by the archive search, then judged by the worker. */
public interface SceneRepository {
    /** Records the scenes of a date the search found; a date not assessed yet gets the scenes found now. */
    void saveDiscovered(AreaId area, LocalDate date, List<Scene> scenes, Instant now);

    /**
     * The date of the area to stage next, whose staging is due at {@code now} and that no job waits for or runs: one
     * never assessed first (the newest), then one assessed with another version of the area files ({@code digest}).
     */
    Optional<SceneCandidate> nextToStage(AreaId area, String digest, Instant now);

    /** Staging (or the job) failed: tried again after {@code retryAfter}, or never when it is null. */
    void stagingFailed(AreaId area, LocalDate date, String error, Instant retryAfter);

    /** Stores a date's assessment in place of the previous one. */
    void saveAssessment(AreaId area, SceneAssessment assessment, String digest, LeaseId lease, Instant now);

    /** Every assessed date of the area with its community routes, oldest first. */
    List<SceneRoutes> assessedRoutes(AreaId area);

    record SceneCandidate(AreaId area, LocalDate date, List<Scene> scenes, int stagingAttempts) {
        public SceneCandidate {
            scenes = List.copyOf(scenes);
        }
    }

    record SceneRoutes(LocalDate date, List<CommunityRoute> communities) {
        public SceneRoutes {
            communities = List.copyOf(communities);
        }
    }
}
