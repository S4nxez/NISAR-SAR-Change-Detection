package com.riverlifeline.monitoring.domain.model.community;

import com.riverlifeline.monitoring.domain.model.Identifier;

/**
 * {@code geo-<geohash>} for a community of an area file built by {@code tools/area-data}: the 8-character geohash of
 * where it was first placed, kept when it moves later; {@code manual-<slug>} for a community added by hand.
 */
public record CommunityId(String value) {
    public CommunityId {
        Identifier.require(value, "community");
    }

    public static CommunityId of(String value) {
        return new CommunityId(value);
    }

    @Override
    public String toString() {
        return value;
    }
}
