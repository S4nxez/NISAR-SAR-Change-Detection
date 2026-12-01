-- Classes from what the maps add to the radar (docs/community-classes.md): `road` (linked by land to the hub) and
-- `dependent` (linked by land to monitored communities, its anchors), why each `unresolved` community is
-- (`narrow_channel` or `unseen_channel`), the anchors of each dependent community, and its status on each pass.
-- The worker's next classification of each area fills them: until then they stay NULL, as before.
ALTER TABLE community_class DROP CHECK chk_community_class;
ALTER TABLE community_class
    ADD COLUMN reason  VARCHAR(20) NULL AFTER class,
    -- Community ids (JSON list), nearest first; only for dependent communities
    ADD COLUMN anchors TEXT        NULL AFTER reason,
    ADD CONSTRAINT chk_community_class
        CHECK (class IN ('monitored', 'dependent', 'unresolved', 'road', 'inland', 'no_data')),
    ADD CONSTRAINT chk_community_class_reason
        CHECK (reason IS NULL OR reason IN ('narrow_channel', 'unseen_channel'));

-- Each dependent community's status on the pass, from its anchors' (JSON object {community id: status})
ALTER TABLE pass_counts ADD COLUMN dependents TEXT NULL AFTER unconfirmed;
