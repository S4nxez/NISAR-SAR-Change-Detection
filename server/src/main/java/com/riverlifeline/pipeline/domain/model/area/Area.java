package com.riverlifeline.pipeline.domain.model.area;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

/**
 * A study area as its files describe it. {@code gauge} is null when the area has none; {@code upstreamGauges} are the
 * gauges upstream of it whose levels the early warning's forecast reads (empty when none); {@code digest} changes
 * whenever the area file or its communities change, which calls for re-evaluating the stored passes.
 */
public record Area(
        AreaId id,
        String name,
        AreaGrid grid,
        Target hub,
        Target river,
        List<Community> communities,
        Method method,
        GaugeStation gauge,
        List<GaugeStation> upstreamGauges,
        String digest) {

    public Area {
        Objects.requireNonNull(id, "id");
        Objects.requireNonNull(name, "name");
        Objects.requireNonNull(grid, "grid");
        Objects.requireNonNull(hub, "hub");
        Objects.requireNonNull(river, "river");
        communities = List.copyOf(communities);
        Objects.requireNonNull(method, "method");
        upstreamGauges = upstreamGauges == null ? List.of() : List.copyOf(upstreamGauges);
        Objects.requireNonNull(digest, "digest");
    }

    /** The area's gauge, if any, then its upstream gauges: every station whose levels the backend keeps for it. */
    public List<GaugeStation> gaugeStations() {
        List<GaugeStation> out = new ArrayList<>();
        if (gauge != null) {
            out.add(gauge);
        }
        for (GaugeStation upstream : upstreamGauges) {
            if (out.stream().noneMatch(g -> g.code().equals(upstream.code()))) {
                out.add(upstream);
            }
        }
        return out;
    }

    public List<String> communityIds() {
        return communities.stream().map(Community::id).toList();
    }
}
