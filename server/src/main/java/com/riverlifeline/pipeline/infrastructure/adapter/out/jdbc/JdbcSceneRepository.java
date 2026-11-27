package com.riverlifeline.pipeline.infrastructure.adapter.out.jdbc;

import static com.riverlifeline.pipeline.infrastructure.adapter.out.jdbc.Sql.ts;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.pipeline.application.port.out.SceneRepository;
import com.riverlifeline.pipeline.application.port.out.Sentinel1Scenes.Scene;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.job.LeaseId;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.RouteResult;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import com.riverlifeline.pipeline.domain.model.result.SceneAssessment;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.core.namedparam.SqlParameterSource;

/** The Sentinel-1 archive of each area: {@code sentinel1_scene} and {@code scene_route}. */
public class JdbcSceneRepository implements SceneRepository {
    private static final TypeReference<List<Map<String, String>>> ITEMS = new TypeReference<>() {};

    private final NamedParameterJdbcTemplate jdbc;
    private final ObjectMapper json;

    public JdbcSceneRepository(NamedParameterJdbcTemplate jdbc, ObjectMapper json) {
        this.jdbc = jdbc;
        this.json = json;
    }

    @Override
    public void saveDiscovered(AreaId area, LocalDate date, List<Scene> scenes, Instant now) {
        List<Map<String, String>> items = scenes.stream()
                .map(s -> Map.of("id", s.id(), "href", s.vvHref()))
                .toList();
        jdbc.update(
                """
                INSERT INTO sentinel1_scene (area_id, acquired_on, items, discovered_at)
                VALUES (:area, :date, :items, :now) AS new
                ON DUPLICATE KEY UPDATE
                    items = IF(sentinel1_scene.assessed_at IS NULL, new.items, sentinel1_scene.items)
                """,
                new MapSqlParameterSource()
                        .addValue("area", area.value())
                        .addValue("date", date)
                        .addValue("items", write(items))
                        .addValue("now", ts(now)));
    }

    @Override
    public Optional<SceneCandidate> nextToStage(AreaId area, String digest, Instant now) {
        return jdbc
                .query(
                        """
                        SELECT s.* FROM sentinel1_scene s
                        WHERE s.area_id = :area AND s.staging_given_up = FALSE
                          AND (s.assessed_at IS NULL OR s.method_digest IS NULL OR s.method_digest <> :digest)
                          AND (s.staging_after IS NULL OR s.staging_after <= :now)
                          AND NOT EXISTS (SELECT 1 FROM job j WHERE j.type = 'assess_scene'
                              AND j.subject = CONCAT(s.area_id, '/sentinel1/', DATE_FORMAT(s.acquired_on, '%Y-%m-%d'))
                              AND j.state IN ('pending', 'leased'))
                        ORDER BY s.assessed_at IS NULL DESC, s.acquired_on DESC
                        LIMIT 1
                        """,
                        new MapSqlParameterSource()
                                .addValue("area", area.value())
                                .addValue("digest", digest)
                                .addValue("now", ts(now)),
                        (rs, i) -> new SceneCandidate(
                                new AreaId(rs.getString("area_id")),
                                rs.getDate("acquired_on").toLocalDate(),
                                scenes(rs.getDate("acquired_on").toLocalDate(), rs.getString("items")),
                                rs.getInt("staging_attempts")))
                .stream()
                .findFirst();
    }

    @Override
    public void stagingFailed(AreaId area, LocalDate date, String error, Instant retryAfter) {
        jdbc.update(
                """
                UPDATE sentinel1_scene SET staging_attempts = staging_attempts + 1, staging_error = :error,
                    staging_after = :after, staging_given_up = :givenUp
                WHERE area_id = :area AND acquired_on = :date
                """,
                new MapSqlParameterSource()
                        .addValue("area", area.value())
                        .addValue("date", date)
                        .addValue("error", error)
                        .addValue("after", ts(retryAfter))
                        .addValue("givenUp", retryAfter == null));
    }

    @Override
    public void saveAssessment(AreaId area, SceneAssessment a, String digest, LeaseId lease, Instant now) {
        MapSqlParameterSource p = new MapSqlParameterSource()
                .addValue("area", area.value())
                .addValue("date", a.date())
                .addValue("now", ts(now))
                .addValue("lease", lease == null ? null : lease.value())
                .addValue("digest", digest)
                .addValue("coverage", a.coverage())
                .addValue("water", a.waterKm2())
                .addValue(
                        "hubStatus",
                        a.hubLink() == null ? null : a.hubLink().status().wire())
                .addValue("seconds", a.seconds());
        int updated = jdbc.update("""
                UPDATE sentinel1_scene SET assessed_at = :now, lease_id = :lease, method_digest = :digest,
                    coverage = :coverage, water_km2 = :water, hub_status = :hubStatus, stats_seconds = :seconds,
                    staging_error = NULL
                WHERE area_id = :area AND acquired_on = :date
                """, p);
        if (updated == 0) {
            throw new IllegalStateException("No Sentinel-1 scene of " + a.date() + " in " + area);
        }
        jdbc.update("DELETE FROM scene_route WHERE area_id = :area AND acquired_on = :date", p);
        SqlParameterSource[] rows = a.communities().stream()
                .map(c -> new MapSqlParameterSource()
                        .addValue("area", area.value())
                        .addValue("date", a.date())
                        .addValue("community", c.communityId())
                        .addValue("status", c.route().status().wire())
                        .addValue("bottleneck", c.route().bottleneckM())
                        .addValue("distance", c.route().distanceToWaterM()))
                .toArray(SqlParameterSource[]::new);
        if (rows.length > 0) {
            jdbc.batchUpdate("""
                    INSERT INTO scene_route (area_id, acquired_on, community_id, status, bottleneck_m,
                        distance_to_water_m)
                    VALUES (:area, :date, :community, :status, :bottleneck, :distance)
                    """, rows);
        }
    }

    @Override
    public List<SceneRoutes> assessedRoutes(AreaId area) {
        Map<LocalDate, List<CommunityRoute>> routes = new LinkedHashMap<>();
        MapSqlParameterSource p = new MapSqlParameterSource("area", area.value());
        jdbc.query("""
                SELECT acquired_on FROM sentinel1_scene WHERE area_id = :area AND assessed_at IS NOT NULL
                ORDER BY acquired_on
                """, p, rs -> {
            routes.put(rs.getDate("acquired_on").toLocalDate(), new ArrayList<>());
        });
        jdbc.query("""
                SELECT r.acquired_on, r.community_id, r.status, r.bottleneck_m, r.distance_to_water_m
                FROM scene_route r WHERE r.area_id = :area ORDER BY r.acquired_on, r.community_id
                """, p, rs -> {
            List<CommunityRoute> list = routes.get(rs.getDate("acquired_on").toLocalDate());
            if (list != null) {
                list.add(new CommunityRoute(
                        rs.getString("community_id"),
                        new RouteResult(
                                RouteStatus.fromWire(rs.getString("status")),
                                Sql.integer(rs, "bottleneck_m"),
                                Sql.integer(rs, "distance_to_water_m"))));
            }
        });
        List<SceneRoutes> out = new ArrayList<>();
        routes.forEach((date, list) -> out.add(new SceneRoutes(date, list)));
        return out;
    }

    private List<Scene> scenes(LocalDate date, String text) {
        try {
            return json.readValue(text, ITEMS).stream()
                    .map(item -> new Scene(item.get("id"), date, item.get("href")))
                    .toList();
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Unreadable JSON column: " + e.getOriginalMessage(), e);
        }
    }

    private String write(Object value) {
        try {
            return json.writeValueAsString(value);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }
}
