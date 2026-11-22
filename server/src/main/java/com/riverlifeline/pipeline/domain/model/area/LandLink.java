package com.riverlifeline.pipeline.domain.model.area;

import java.util.Objects;

/**
 * A place a community reaches along mapped land paths: another community's id, or {@link #HUB} for the hub town, and
 * the length of the way there.
 */
public record LandLink(String to, double km) {
    /** The target of a link that reaches the hub town. */
    public static final String HUB = "hub";

    public LandLink {
        Objects.requireNonNull(to, "to");
        if (to.isBlank()) {
            throw new IllegalArgumentException("A land link needs a target");
        }
        if (!(km >= 0)) {
            throw new IllegalArgumentException("A land link can't be " + km + " km long");
        }
    }
}
