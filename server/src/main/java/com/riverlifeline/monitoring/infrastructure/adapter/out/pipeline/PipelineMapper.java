package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.riverlifeline.monitoring.domain.model.aoi.Aoi;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.aoi.AoiParameters;
import com.riverlifeline.monitoring.domain.model.aoi.Destination;
import com.riverlifeline.monitoring.domain.model.aoi.RiverGauge;
import com.riverlifeline.monitoring.domain.model.catalog.Catalog;
import com.riverlifeline.monitoring.domain.model.catalog.MethodInfo;
import com.riverlifeline.monitoring.domain.model.community.BoardingPoint;
import com.riverlifeline.monitoring.domain.model.community.Community;
import com.riverlifeline.monitoring.domain.model.community.CommunityId;
import com.riverlifeline.monitoring.domain.model.community.CommunityKind;
import com.riverlifeline.monitoring.domain.model.community.ExclusionReason;
import com.riverlifeline.monitoring.domain.model.pass.LayerId;
import com.riverlifeline.monitoring.domain.model.pass.LayerImage;
import com.riverlifeline.monitoring.domain.model.pass.LowWaterRule;
import com.riverlifeline.monitoring.domain.model.pass.OrbitDirection;
import com.riverlifeline.monitoring.domain.model.pass.Pass;
import com.riverlifeline.monitoring.domain.model.pass.PassId;
import com.riverlifeline.monitoring.domain.model.pass.StatusCounts;
import com.riverlifeline.monitoring.domain.model.riverlevel.RiverLevelReading;
import com.riverlifeline.monitoring.domain.model.riverlevel.RiverLevelSeries;
import com.riverlifeline.monitoring.domain.model.status.CommunityAssessment;
import com.riverlifeline.monitoring.domain.model.status.PassStatuses;
import com.riverlifeline.monitoring.domain.model.status.Reason;
import com.riverlifeline.monitoring.domain.model.status.Status;
import com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.PipelineRows.AssessmentRow;
import com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.PipelineRows.ClassRow;
import com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.PipelineRows.GaugeRow;
import com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.PipelineRows.PassRow;
import com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline.PipelineRows.RasterBox;
import com.riverlifeline.shared.domain.BoundingBox;
import com.riverlifeline.shared.domain.SchemaVersion;
import java.time.Instant;
import java.time.LocalTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;

/**
 * Turns the worker's stored results into the public API's model.
 *
 * <ul>
 *   <li>A pass's statuses apply the whole-record rules: an isolation the next pass has not confirmed yet is at risk
 *       ({@code no_route_unconfirmed}), and each status says what it was on the community's previous evaluated pass.
 *   <li>A community is monitored when its whole-record class is {@code monitored} or {@code dependent}
 *       (docs/community-classes.md). A dependent community reaches the river by land through its anchors: its status
 *       on a pass is the one the worker derived from theirs, with the same confirmation rule. The others say why they
 *       are left out: {@code inland} is terra firme as far as radar and maps tell, {@code road} is served by road
 *       from the hub, and {@code unresolved} is never navigable (only channels narrower than the radar resolves) or
 *       on an unseen channel (a mapped waterway the radar never saw). Before the first classification every
 *       community counts as monitored.
 *   <li>A community rebuilt with a new id keeps the results stored under its former ids (the first of them with one)
 *       until the worker stores its own: the passes re-evaluated and the area classified again after the rebuild.
 *   <li>The layer images are rendered from the stored rasters ({@link RasterLayerImageRepository}): their path names
 *       the raster and the layer, their bounds are the raster's outer edges.
 * </ul>
 */
public final class PipelineMapper {
    /** The public schema the catalog is served with (the same major the file catalogs use). */
    static final SchemaVersion SCHEMA = new SchemaVersion(1, 0, 0);

    static final String PLATFORM = "NISAR";

    private PipelineMapper() {}

    /** Everything the public API serves of an area. */
    public record Snapshot(
            Catalog catalog,
            List<Community> communities,
            Map<PassId, PassStatuses> statuses,
            Optional<RiverLevelSeries> riverLevel) {}

    public static Snapshot snapshot(
            AreaFile area,
            List<PassRow> passes,
            List<AssessmentRow> assessments,
            Map<String, ClassRow> storedClasses,
            List<GaugeRow> gauge,
            ObjectMapper json) {
        Map<String, ClassRow> classes = byCurrentId(area, storedClasses);
        Set<String> monitored = monitoredIds(area, classes);
        Set<String> dependent = idsOf(classes, "dependent");
        boolean classesAsStored = classes.size() == storedClasses.size()
                && classes.keySet().stream().allMatch(storedClasses::containsKey);
        Map<String, List<AssessmentRow>> stored = new HashMap<>();
        assessments.forEach(row ->
                stored.computeIfAbsent(row.passId(), k -> new ArrayList<>()).add(row));

        Map<PassId, PassStatuses> statuses = new LinkedHashMap<>();
        Map<String, CommunityAssessment> previous = new HashMap<>();
        Map<String, PassId> previousPass = new HashMap<>();
        List<Pass> catalogPasses = new ArrayList<>();
        for (PassRow row : passes) {
            PassId id = publicPassId(row.passId());
            Instant acquiredAt = acquiredAt(row);
            List<CommunityAssessment> judged = new ArrayList<>();
            int changed = 0;
            // The stored counts are over the communities the classification and the routes were stored for
            boolean countsHold = classesAsStored;
            if (row.evaluated()) {
                Set<String> unconfirmed = row.counts() == null
                        ? Set.of()
                        : new HashSet<>(row.counts().unconfirmed());
                // Like the routes, by current id; the entry keeps the id the status was stored under
                Map<String, Map.Entry<String, String>> derived = row.counts() == null
                        ? Map.of()
                        : byCurrentId(area, entriesById(row.counts().dependents()));
                List<AssessmentRow> passRows = stored.getOrDefault(row.passId(), List.of());
                Map<String, AssessmentRow> current = currentRows(area, passRows);
                countsHold &= current.size() == passRows.size()
                        && current.entrySet().stream()
                                .allMatch(e -> e.getKey().equals(e.getValue().communityId()));
                for (Map.Entry<String, AssessmentRow> entry : current.entrySet()) {
                    String cid = entry.getKey();
                    AssessmentRow assessment = entry.getValue();
                    if (dependent.contains(cid) && derived.containsKey(cid)) {
                        continue;
                    }
                    CommunityAssessment before = previous.get(cid);
                    CommunityAssessment now = assessment(
                            cid,
                            assessment,
                            monitored.contains(cid) && unconfirmed.contains(assessment.communityId()),
                            before,
                            previousPass.get(cid));
                    judged.add(now);
                    if (now.changed() && monitored.contains(cid)) {
                        changed++;
                    }
                    previous.put(cid, now);
                    previousPass.put(cid, id);
                }
                for (Map.Entry<String, Map.Entry<String, String>> entry : derived.entrySet()) {
                    String cid = entry.getKey();
                    Map.Entry<String, String> derivedRow = entry.getValue();
                    if (!dependent.contains(cid)) {
                        continue;
                    }
                    CommunityAssessment now = dependentAssessment(
                            cid,
                            derivedRow.getValue(),
                            unconfirmed.contains(derivedRow.getKey()),
                            previous.get(cid),
                            previousPass.get(cid));
                    judged.add(now);
                    if (now.changed()) {
                        changed++;
                    }
                    previous.put(cid, now);
                    previousPass.put(cid, id);
                }
            }
            statuses.put(id, new PassStatuses(id, acquiredAt, row.evaluated(), judged));
            catalogPasses.add(pass(row, id, acquiredAt, counts(row, countsHold, monitored, judged, changed), json));
        }

        Instant generatedAt = passes.stream()
                .map(PassRow::assessedAt)
                .filter(Objects::nonNull)
                .max(Comparator.naturalOrder())
                .orElse(Instant.EPOCH);
        Catalog catalog = new Catalog(
                SCHEMA,
                generatedAt,
                aoi(area),
                List.of(),
                new MethodInfo("pipeline", "NISAR L2 GCOV judged by the worker (api/worker-api.md)"),
                catalogPasses);
        return new Snapshot(catalog, communities(area, classes), statuses, riverLevel(area, gauge));
    }

    /**
     * The public id of a pipeline pass: the API's ids are lower case letters, digits and hyphens, the pipeline's look
     * like {@code 2026-10-23_t161A}, so it becomes {@code 2026-10-23-t161a}.
     */
    static PassId publicPassId(String pipelineId) {
        String id = pipelineId
                .toLowerCase(java.util.Locale.ROOT)
                .replaceAll("[^a-z0-9]+", "-")
                .replaceAll("^-+|-+$", "");
        return PassId.of(id);
    }

    // --- area -------------------------------------------------------------------------------------------------------

    static Aoi aoi(AreaFile area) {
        AreaFile.Method m = area.method();
        int monitorMin = m.widthsM().isEmpty() ? m.safeWidthM() : m.widthsM().getFirst();
        return new Aoi(
                AoiId.of(area.id()),
                area.name(),
                null,
                area.country(),
                area.center(),
                area.radiusKm(),
                area.bbox(),
                null,
                new Destination(area.hub().name(), area.hub().waterAccess(), null),
                area.gauge() == null
                        ? null
                        : new RiverGauge(
                                "ANA", area.gauge().stationCode(), area.gauge().name()),
                new AoiParameters(
                        m.widthsM(),
                        m.safeWidthM(),
                        monitorMin,
                        m.minCoverage(),
                        m.lowWaterGaugeMaxCm() == null ? 0.0 : m.lowWaterGaugeMaxCm() / 100.0,
                        m.waterDb(),
                        m.waterDbWeak() == null ? m.waterDb() : m.waterDbWeak(),
                        m.validFloorDb(),
                        (int) Math.round(m.edgeMarginM())));
    }

    /**
     * The stored value of each community of the area by its id: the one stored under its id, else under the first of
     * its former ids that has one. Values stored under no community of the area are left out.
     */
    static <T> Map<String, T> byCurrentId(AreaFile area, Map<String, T> stored) {
        Map<String, T> current = new LinkedHashMap<>();
        for (AreaFile.CommunityPlace place : area.communities()) {
            T value = stored.get(place.id());
            for (int i = 0; value == null && i < place.formerIds().size(); i++) {
                value = stored.get(place.formerIds().get(i));
            }
            if (value != null) {
                current.put(place.id(), value);
            }
        }
        return current;
    }

    /** Each community's route on one pass, by its current id; the row keeps the id it was stored under. */
    static Map<String, AssessmentRow> currentRows(AreaFile area, List<AssessmentRow> pass) {
        Map<String, AssessmentRow> stored = new HashMap<>();
        pass.forEach(row -> stored.put(row.communityId(), row));
        return byCurrentId(area, stored);
    }

    private static Map<String, Map.Entry<String, String>> entriesById(Map<String, String> stored) {
        Map<String, Map.Entry<String, String>> entries = new HashMap<>();
        stored.entrySet().forEach(entry -> entries.put(entry.getKey(), entry));
        return entries;
    }

    /** The current id of each community by its id and its former ids. */
    private static Map<String, String> currentIds(AreaFile area) {
        Map<String, String> ids = new HashMap<>();
        area.communities().forEach(place -> ids.put(place.id(), place.id()));
        area.communities().forEach(place -> place.formerIds().forEach(former -> ids.putIfAbsent(former, place.id())));
        return ids;
    }

    /**
     * Every community of the area file, with its whole-record class ({@code classes} by its current id) and, if
     * dependent, its anchors (by their current ids; the ones no longer in the area are left out).
     */
    static List<Community> communities(AreaFile area, Map<String, ClassRow> classes) {
        Map<String, String> currentIds = currentIds(area);
        Set<String> monitored = monitoredIds(area, classes);
        return area.communities().stream()
                .map(place -> {
                    ClassRow row = classes.get(place.id());
                    return new Community(
                            CommunityId.of(place.id()),
                            place.name(),
                            kind(place.place()),
                            null,
                            place.id(),
                            null,
                            monitored.contains(place.id()),
                            exclusion(row),
                            place.location(),
                            place.access() == null ? null : new BoardingPoint(place.access(), null, null, null),
                            null,
                            row != null && "dependent".equals(row.communityClass())
                                    ? row.anchors().stream()
                                            .map(currentIds::get)
                                            .filter(Objects::nonNull)
                                            .distinct()
                                            .map(CommunityId::of)
                                            .toList()
                                    : List.of());
                })
                .toList();
    }

    /** The communities the counts cover: monitored and dependent ones, or all of them before the first classification. */
    private static Set<String> monitoredIds(AreaFile area, Map<String, ClassRow> classes) {
        Set<String> ids = new HashSet<>();
        for (AreaFile.CommunityPlace place : area.communities()) {
            ClassRow row = classes.get(place.id());
            if (classes.isEmpty()
                    || (row != null
                            && ("monitored".equals(row.communityClass())
                                    || "dependent".equals(row.communityClass())))) {
                ids.add(place.id());
            }
        }
        return ids;
    }

    private static Set<String> idsOf(Map<String, ClassRow> classes, String communityClass) {
        Set<String> ids = new HashSet<>();
        classes.forEach((id, row) -> {
            if (communityClass.equals(row.communityClass())) {
                ids.add(id);
            }
        });
        return ids;
    }

    static CommunityKind kind(String place) {
        return switch (place) {
            case "city", "town" -> CommunityKind.TOWN;
            case "village" -> CommunityKind.VILLAGE;
            case "hamlet" -> CommunityKind.HAMLET;
            default -> CommunityKind.OTHER;
        };
    }

    static ExclusionReason exclusion(ClassRow row) {
        if (row == null || row.communityClass() == null) {
            return null;
        }
        return switch (row.communityClass()) {
            case "inland" -> ExclusionReason.TERRA_FIRME;
            case "road" -> ExclusionReason.ROAD_SERVED;
            case "unresolved" ->
                "unseen_channel".equals(row.reason())
                        ? ExclusionReason.UNSEEN_CHANNEL
                        : ExclusionReason.NEVER_NAVIGABLE;
            default -> null;
        };
    }

    // --- passes -----------------------------------------------------------------------------------------------------

    static Instant acquiredAt(PassRow row) {
        return row.date().atTime(LocalTime.parse(row.timeUtc())).toInstant(ZoneOffset.UTC);
    }

    private static Pass pass(PassRow row, PassId id, Instant acquiredAt, StatusCounts counts, ObjectMapper json) {
        return new Pass(
                id,
                acquiredAt,
                PLATFORM,
                "L",
                24.0,
                "GCOV",
                firstGranule(row.granulesJson(), json),
                row.track(),
                null,
                null,
                OrbitDirection.fromCode(row.direction()).orElse(null),
                row.vegetatedKm2() == null ? List.of("HH") : List.of("HH", "HV"),
                row.spacingM(),
                row.coverage(),
                row.evaluated(),
                row.riverLevelCm() == null ? null : row.riverLevelCm() / 100.0,
                new LowWaterRule(
                        Boolean.TRUE.equals(row.lowWater()),
                        row.sentinel1Dates().stream().map(Object::toString).toList(),
                        null),
                counts,
                row.assessedAt(),
                row.methodDigest() == null
                        ? null
                        : row.methodDigest()
                                .substring(0, Math.min(12, row.methodDigest().length())),
                null,
                layers(row));
    }

    /** The layers a pass can show, each rendered from one of its rasters. */
    static Map<LayerId, LayerImage> layers(PassRow row) {
        Map<LayerId, LayerImage> layers = new EnumMap<>(LayerId.class);
        if (row.radar() != null) {
            layers.put(LayerId.RADAR_HH, layer(LayerId.RADAR_HH, row.radar()));
        }
        if (row.sentinel1Vv() != null) {
            layers.put(LayerId.SENTINEL1_VV, layer(LayerId.SENTINEL1_VV, row.sentinel1Vv()));
        }
        if (row.water() != null) {
            layers.put(LayerId.WATER, layer(LayerId.WATER, row.water()));
            layers.put(LayerId.NODATA, layer(LayerId.NODATA, row.water()));
            if (row.vegetatedKm2() != null) {
                layers.put(LayerId.FLOODED_VEGETATION, layer(LayerId.FLOODED_VEGETATION, row.water()));
            }
        }
        if (row.change() != null && row.change().raster() != null) {
            layers.put(LayerId.CHANGE, layer(LayerId.CHANGE, row.change().raster()));
        }
        return layers;
    }

    private static LayerImage layer(LayerId id, RasterBox raster) {
        return new LayerImage(
                id,
                LayerPath.of(raster.id(), id),
                new BoundingBox(raster.west(), raster.south(), raster.east(), raster.north()),
                raster.width(),
                raster.height());
    }

    /**
     * Counts over monitored communities: as the classification stored them when they hold for the area's communities
     * ({@code stored}), else over the pass's own statuses.
     */
    private static StatusCounts counts(
            PassRow row, boolean stored, Set<String> monitored, List<CommunityAssessment> judged, int changed) {
        if (!row.evaluated()) {
            return StatusCounts.notEvaluated(monitored.size());
        }
        if (stored && row.counts() != null) {
            var c = row.counts();
            return new StatusCounts(monitored.size(), c.connected(), c.atRisk(), c.isolated(), c.noData(), changed);
        }
        Map<Status, Integer> tally = new EnumMap<>(Status.class);
        for (Status status : Status.values()) {
            tally.put(status, 0);
        }
        Set<String> seen = new HashSet<>();
        for (CommunityAssessment a : judged) {
            if (monitored.contains(a.communityId().value())) {
                tally.merge(a.status(), 1, Integer::sum);
                seen.add(a.communityId().value());
            }
        }
        tally.merge(Status.NO_DATA, monitored.size() - seen.size(), Integer::sum);
        return new StatusCounts(
                monitored.size(),
                tally.get(Status.CONNECTED),
                tally.get(Status.AT_RISK),
                tally.get(Status.ISOLATED),
                tally.get(Status.NO_DATA),
                changed);
    }

    private static String firstGranule(String granulesJson, ObjectMapper json) {
        if (granulesJson == null) {
            return null;
        }
        try {
            JsonNode granules = json.readTree(granulesJson);
            return granules.isArray() && !granules.isEmpty()
                    ? granules.get(0).path("name").asText(null)
                    : null;
        } catch (Exception e) {
            return null;
        }
    }

    // --- statuses ---------------------------------------------------------------------------------------------------

    /**
     * The status of {@code communityId} on a pass from its stored route, with the reason the public API shows.
     * {@code unconfirmed} marks a monitored community isolated on this pass but not on its previous one with data: it
     * is at risk until a second pass confirms the isolation.
     */
    static CommunityAssessment assessment(
            String communityId,
            AssessmentRow row,
            boolean unconfirmed,
            CommunityAssessment previous,
            PassId previousPassId) {
        Status status;
        Reason reason;
        switch (row.status()) {
            case "connected" -> {
                status = Status.CONNECTED;
                reason = Reason.ROUTE_GE_60M;
            }
            case "at_risk" -> {
                status = Status.AT_RISK;
                reason = row.unverifiedRoute() ? Reason.ROUTE_UNVERIFIED : Reason.NARROW_ROUTE;
            }
            case "isolated" -> {
                status = unconfirmed ? Status.AT_RISK : Status.ISOLATED;
                reason = unconfirmed ? Reason.NO_ROUTE_UNCONFIRMED : Reason.NO_ROUTE_CONFIRMED;
            }
            default -> {
                status = Status.NO_DATA;
                // a distance to water means the place was covered: only a gap on its route left it undecided
                reason = row.distanceToWaterM() != null ? Reason.ROUTE_THROUGH_NODATA : Reason.OUTSIDE_COVERAGE;
            }
        }
        Status before = previous == null ? null : previous.status();
        return new CommunityAssessment(
                CommunityId.of(communityId),
                status,
                reason,
                status == Status.NO_DATA ? null : row.bottleneckM(),
                !row.unverifiedRoute(),
                before,
                previous == null ? null : previousPassId,
                before != null && before != status,
                null,
                null);
    }

    /**
     * A dependent community's status on a pass: the one the worker derived from its anchors'. {@code unconfirmed} marks
     * an isolation its previous pass with data did not show: at risk until a second pass confirms it.
     */
    static CommunityAssessment dependentAssessment(
            String communityId,
            String derived,
            boolean unconfirmed,
            CommunityAssessment previous,
            PassId previousPassId) {
        Status status;
        Reason reason;
        switch (derived) {
            case "connected" -> {
                status = Status.CONNECTED;
                reason = Reason.VIA_LAND_CONNECTED;
            }
            case "at_risk" -> {
                status = Status.AT_RISK;
                reason = Reason.VIA_LAND_AT_RISK;
            }
            case "isolated" -> {
                status = unconfirmed ? Status.AT_RISK : Status.ISOLATED;
                reason = unconfirmed ? Reason.NO_ROUTE_UNCONFIRMED : Reason.VIA_LAND_CUT;
            }
            default -> {
                status = Status.NO_DATA;
                reason = Reason.VIA_LAND_NO_DATA;
            }
        }
        Status before = previous == null ? null : previous.status();
        return new CommunityAssessment(
                CommunityId.of(communityId),
                status,
                reason,
                null,
                true,
                before,
                previous == null ? null : previousPassId,
                before != null && before != status,
                null,
                null);
    }

    // --- river level ------------------------------------------------------------------------------------------------

    static Optional<RiverLevelSeries> riverLevel(AreaFile area, List<GaugeRow> gauge) {
        if (area.gauge() == null || gauge.isEmpty()) {
            return Optional.empty();
        }
        return Optional.of(new RiverLevelSeries(
                "ANA",
                area.gauge().stationCode(),
                area.gauge().name(),
                "m",
                gauge.stream()
                        .map(day -> new RiverLevelReading(day.day(), day.levelCm() / 100.0))
                        .toList()));
    }
}
