package com.riverlifeline.monitoring.domain.model.community;

import com.riverlifeline.shared.domain.GeoPoint;
import java.util.List;
import java.util.Objects;

/**
 * A riverside community ({@code communities.geojson}). Its status is measured from its boarding point, or, when it
 * reaches the river by land through other communities ({@code dependsOn}, nearest first), taken from theirs
 * (docs/community-classes.md).
 */
public record Community(
        CommunityId id,
        String name,
        CommunityKind kind,
        String municipality,
        String osmRef,
        Integer population,
        boolean monitored,
        ExclusionReason exclusionReason,
        GeoPoint villageLocation,
        BoardingPoint boardingPoint,
        Integer referenceMaxWidthClassM,
        List<CommunityId> dependsOn) {

    public Community {
        Objects.requireNonNull(id, "id");
        Objects.requireNonNull(name, "name");
        Objects.requireNonNull(kind, "kind");
        Objects.requireNonNull(villageLocation, "villageLocation");
        dependsOn = dependsOn == null ? List.of() : List.copyOf(dependsOn);
    }

    /** A community that reaches the river from its own boarding point. */
    public Community(
            CommunityId id,
            String name,
            CommunityKind kind,
            String municipality,
            String osmRef,
            Integer population,
            boolean monitored,
            ExclusionReason exclusionReason,
            GeoPoint villageLocation,
            BoardingPoint boardingPoint,
            Integer referenceMaxWidthClassM) {
        this(
                id,
                name,
                kind,
                municipality,
                osmRef,
                population,
                monitored,
                exclusionReason,
                villageLocation,
                boardingPoint,
                referenceMaxWidthClassM,
                List.of());
    }

    /** Where the measurement is made: the boarding point, or the village centre when there is none. */
    public GeoPoint measurementPoint() {
        return boardingPoint != null ? boardingPoint.location() : villageLocation;
    }
}
