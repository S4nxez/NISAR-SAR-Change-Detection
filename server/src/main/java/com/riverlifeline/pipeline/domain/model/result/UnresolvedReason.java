package com.riverlifeline.pipeline.domain.model.result;

/** Why the radar can't judge an unresolved community's water (docs/community-classes.md). */
public enum UnresolvedReason {
    /** Water seen nearby, but only through channels narrower than the narrowest width level. */
    NARROW_CHANNEL("narrow_channel"),
    /** No water seen nearby, but a waterway mapped within the access radius. */
    UNSEEN_CHANNEL("unseen_channel");

    private final String wire;

    UnresolvedReason(String wire) {
        this.wire = wire;
    }

    public String wire() {
        return wire;
    }

    public static UnresolvedReason fromWire(String value) {
        for (UnresolvedReason r : values()) {
            if (r.wire.equals(value)) {
                return r;
            }
        }
        throw new IllegalArgumentException("Unknown unresolved reason: " + value);
    }
}
