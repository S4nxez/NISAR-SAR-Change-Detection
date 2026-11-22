package com.riverlifeline.monitoring.domain.model.community;

import java.util.Arrays;
import java.util.Optional;

/** Why a community is not monitored at all (docs/community-classes.md). */
public enum ExclusionReason {
    /** No water seen nearby, no waterway mapped nearby, no mapped path to the hub or a monitored community. */
    TERRA_FIRME("terra_firme"),
    /** Water seen nearby, but only through channels narrower than the narrowest width level. */
    NEVER_NAVIGABLE("never_navigable"),
    /** No water seen nearby, but a waterway mapped within the access radius: a channel the radar can't see. */
    UNSEEN_CHANNEL("unseen_channel"),
    /** No water seen nearby, and a mapped land path to the hub town: supplied by road. */
    ROAD_SERVED("road_served"),
    NO_BOARDING_POINT("no_boarding_point");

    private final String code;

    ExclusionReason(String code) {
        this.code = code;
    }

    public String code() {
        return code;
    }

    public static Optional<ExclusionReason> fromCode(String code) {
        return Arrays.stream(values())
                .filter(reason -> reason.code.equals(code))
                .findFirst();
    }
}
