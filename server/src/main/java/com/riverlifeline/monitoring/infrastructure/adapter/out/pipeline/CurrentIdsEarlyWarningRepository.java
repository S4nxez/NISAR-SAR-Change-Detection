package com.riverlifeline.monitoring.infrastructure.adapter.out.pipeline;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.riverlifeline.monitoring.application.port.out.EarlyWarningRepository;
import com.riverlifeline.monitoring.domain.exception.CatalogUnavailableException;
import com.riverlifeline.monitoring.domain.model.aoi.AoiId;
import com.riverlifeline.monitoring.domain.model.earlywarning.EarlyWarningReport;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The published early warning with its communities under the area's current ids. A report written before the area's
 * communities were rebuilt names them by the ids they had then: each is served under its current id (by its former
 * ids, {@link AreaFile.CommunityPlace}), the entry under its own id winning, else the one under the first of its former
 * ids, and the communities no longer in the area are left out. A report that names none by a former id is served as
 * published.
 */
public final class CurrentIdsEarlyWarningRepository implements EarlyWarningRepository {
    private final EarlyWarningRepository published;
    private final AreaFileReader areas;
    private final ObjectMapper json;
    // The last report of each area as published and as served: a report is translated once
    private final Map<AoiId, Translated> cache = new ConcurrentHashMap<>();

    private record Translated(EarlyWarningReport published, EarlyWarningReport served) {}

    public CurrentIdsEarlyWarningRepository(EarlyWarningRepository published, AreaFileReader areas, ObjectMapper json) {
        this.published = published;
        this.areas = areas;
        this.json = json;
    }

    @Override
    public Optional<EarlyWarningReport> find(AoiId aoiId) {
        Optional<EarlyWarningReport> report = published.find(aoiId);
        Optional<AreaFile> area = areas.find(aoiId.value());
        if (report.isEmpty() || area.isEmpty()) {
            return report;
        }
        Translated last = cache.get(aoiId);
        if (last != null && last.published() == report.get()) {
            return Optional.of(last.served());
        }
        EarlyWarningReport served = translate(area.get(), report.get());
        cache.put(aoiId, new Translated(report.get(), served));
        return Optional.of(served);
    }

    private EarlyWarningReport translate(AreaFile area, EarlyWarningReport report) {
        try {
            String document = translate(new Ids(area), report.json(), json);
            return document == null ? report : new EarlyWarningReport(report.aoiId(), report.schemaVersion(), document);
        } catch (JsonProcessingException | RuntimeException e) {
            throw new CatalogUnavailableException(report.aoiId(), "invalid early_warning.json: " + e.getMessage(), e);
        }
    }

    /**
     * The document with its community ids made current: {@code communities[]}, {@code hindcast.communities[]}, {@code
     * hindcast.misses}, {@code hindcast.false_alarms} and the keys of {@code hindcast.predicted_cutoffs}. Null when
     * it names no community by a former id.
     */
    static String translate(Ids ids, String document, ObjectMapper json) throws JsonProcessingException {
        JsonNode root = json.readTree(document);
        if (!(root instanceof ObjectNode report) || !ids.anyFormer(report)) {
            return null;
        }
        entries(report, "communities", ids);
        if (report.get("hindcast") instanceof ObjectNode hindcast) {
            entries(hindcast, "communities", ids);
            names(hindcast, "misses", ids);
            names(hindcast, "false_alarms", ids);
            if (hindcast.get("predicted_cutoffs") instanceof ObjectNode cutoffs) {
                for (Iterator<Map.Entry<String, JsonNode>> it = cutoffs.fields(); it.hasNext(); ) {
                    Map.Entry<String, JsonNode> issue = it.next();
                    if (issue.getValue() instanceof ObjectNode byCommunity) {
                        cutoffs.set(issue.getKey(), keyed(byCommunity, ids, json));
                    }
                }
            }
        }
        return json.writeValueAsString(report);
    }

    /** {@code parent[field]}: objects with a {@code community_id}, one per current community. */
    private static void entries(ObjectNode parent, String field, Ids ids) {
        if (!(parent.get(field) instanceof ArrayNode items)) {
            return;
        }
        Map<String, Ranked> kept = new LinkedHashMap<>();
        for (JsonNode item : items) {
            Current current = ids.current(item.path("community_id").asText(null));
            if (current != null && item instanceof ObjectNode entry) {
                kept.merge(current.id(), new Ranked(current.rank(), entry), Ranked::better);
            }
        }
        ArrayNode out = parent.arrayNode();
        kept.forEach((id, ranked) -> out.add(((ObjectNode) ranked.node()).put("community_id", id)));
        parent.set(field, out);
    }

    /** {@code parent[field]}: community ids, each current community once. */
    private static void names(ObjectNode parent, String field, Ids ids) {
        if (!(parent.get(field) instanceof ArrayNode items)) {
            return;
        }
        Map<String, Boolean> kept = new LinkedHashMap<>();
        for (JsonNode item : items) {
            Current current = ids.current(item.asText(null));
            if (current != null) {
                kept.put(current.id(), Boolean.TRUE);
            }
        }
        ArrayNode out = parent.arrayNode();
        kept.keySet().forEach(out::add);
        parent.set(field, out);
    }

    /** An object keyed by community id, keyed by the current ids. */
    private static ObjectNode keyed(ObjectNode byCommunity, Ids ids, ObjectMapper json) {
        Map<String, Ranked> kept = new LinkedHashMap<>();
        for (Iterator<Map.Entry<String, JsonNode>> it = byCommunity.fields(); it.hasNext(); ) {
            Map.Entry<String, JsonNode> entry = it.next();
            Current current = ids.current(entry.getKey());
            if (current != null) {
                kept.merge(current.id(), new Ranked(current.rank(), entry.getValue()), Ranked::better);
            }
        }
        ObjectNode out = json.createObjectNode();
        kept.forEach((id, ranked) -> out.set(id, ranked.node()));
        return out;
    }

    /** A value stored under one of a community's ids: 0 its own, then its former ids in their order. */
    private record Ranked(int rank, JsonNode node) {
        Ranked better(Ranked other) {
            return other.rank < rank ? other : this;
        }
    }

    /** The community an id stands for and its rank among that community's ids. */
    record Current(String id, int rank) {}

    /** Every id of the area's communities, own and former; an own id is never taken as another one's former id. */
    static final class Ids {
        private final Map<String, Current> byId = new HashMap<>();

        Ids(AreaFile area) {
            area.communities().forEach(place -> byId.put(place.id(), new Current(place.id(), 0)));
            for (AreaFile.CommunityPlace place : area.communities()) {
                for (int i = 0; i < place.formerIds().size(); i++) {
                    byId.putIfAbsent(place.formerIds().get(i), new Current(place.id(), i + 1));
                }
            }
        }

        Current current(String id) {
            return id == null ? null : byId.get(id);
        }

        /** Whether the report's communities name any community by a former id. */
        boolean anyFormer(ObjectNode report) {
            for (JsonNode item : report.path("communities")) {
                Current current = current(item.path("community_id").asText(null));
                if (current != null && current.rank() > 0) {
                    return true;
                }
            }
            return false;
        }
    }
}
