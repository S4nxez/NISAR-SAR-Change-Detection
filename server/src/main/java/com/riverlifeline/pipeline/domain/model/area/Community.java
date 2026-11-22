package com.riverlifeline.pipeline.domain.model.area;

import com.riverlifeline.shared.domain.GeoPoint;
import java.util.List;
import java.util.Objects;

/**
 * A place of the area's communities file. {@code access} is where people reach the water, if known. What the maps say
 * about its access besides the radar (docs/community-classes.md): {@code mappedWaterM}, the distance to the nearest
 * mapped waterway (null when none is mapped nearby), and {@code landLinks}, the places it reaches along mapped land
 * paths, nearest first.
 */
public record Community(
        String id,
        String name,
        String place,
        GeoPoint position,
        GeoPoint access,
        Double mappedWaterM,
        List<LandLink> landLinks) {
    public Community {
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("A community needs an id");
        }
        Objects.requireNonNull(name, "name");
        Objects.requireNonNull(place, "place");
        Objects.requireNonNull(position, "position");
        if (mappedWaterM != null && !(mappedWaterM >= 0)) {
            throw new IllegalArgumentException("mappedWaterM can't be " + mappedWaterM);
        }
        landLinks = landLinks == null ? List.of() : List.copyOf(landLinks);
    }

    /** A community the maps say nothing more about. */
    public Community(String id, String name, String place, GeoPoint position, GeoPoint access) {
        this(id, name, place, position, access, null, List.of());
    }

    /** Whether the maps add anything to the radar about this community. */
    public boolean hasMappedAccess() {
        return mappedWaterM != null || !landLinks.isEmpty();
    }
}
