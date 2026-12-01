-- =====================================================================================================================
-- V8: the Sentinel-1 archive over each area, judged date by date by the worker (assess_scene, api/worker-api.md).
-- Each date's community statuses are observations for the experimental early warning's thresholds
-- (docs/early-warning.md); they never enter the main record, which only NISAR passes make.
-- =====================================================================================================================

-- One Sentinel-1 date over an area: found by the archive search, then judged (assess_scene)
CREATE TABLE sentinel1_scene (
    area_id          VARCHAR(50) NOT NULL,
    acquired_on      DATE        NOT NULL,
    -- The STAC items of the date over the area (JSON list of {id, href}), replaced until the date is assessed
    items            LONGTEXT    NOT NULL,
    discovered_at    DATETIME(3) NOT NULL,
    -- Reading the inputs of its assess_scene job: failures, the last error, and when to try again (NULL: at once,
    -- unless staging_given_up)
    staging_attempts INT         NOT NULL DEFAULT 0,
    staging_error    TEXT        NULL,
    staging_after    DATETIME(3) NULL,
    staging_given_up BOOLEAN     NOT NULL DEFAULT FALSE,
    -- The assessment (SceneAssessment), NULL until the first result; method_digest is the version of the area files it
    -- was judged with (a different one stages the date again)
    assessed_at      DATETIME(3) NULL,
    lease_id         VARCHAR(80) NULL,
    method_digest    CHAR(64)    NULL,
    coverage         DOUBLE      NULL,
    water_km2        DOUBLE      NULL,
    hub_status       VARCHAR(10) NULL,
    stats_seconds    DOUBLE      NULL,
    PRIMARY KEY (area_id, acquired_on),
    CONSTRAINT chk_sentinel1_scene_hub CHECK (hub_status IS NULL OR hub_status IN ('connected', 'at_risk', 'isolated', 'no_data'))
);

CREATE INDEX idx_sentinel1_scene_staging ON sentinel1_scene (area_id, staging_given_up, assessed_at, acquired_on);

-- What a Sentinel-1 date says about one community's route to the hub
CREATE TABLE scene_route (
    area_id             VARCHAR(50) NOT NULL,
    acquired_on         DATE        NOT NULL,
    community_id        VARCHAR(80) NOT NULL,
    status              VARCHAR(10) NOT NULL,
    bottleneck_m        INT         NULL,
    distance_to_water_m INT         NULL,
    PRIMARY KEY (area_id, acquired_on, community_id),
    CONSTRAINT fk_scene_route_scene FOREIGN KEY (area_id, acquired_on) REFERENCES sentinel1_scene (area_id, acquired_on) ON DELETE CASCADE,
    CONSTRAINT chk_scene_route_status CHECK (status IN ('connected', 'at_risk', 'isolated', 'no_data'))
);
