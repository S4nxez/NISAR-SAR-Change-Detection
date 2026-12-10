-- The experimental early warning (docs/early-warning.md): one early_warning.json (CONTRACTS.md) per area and issue day,
-- as the worker's build_early_warning job returned it. /api/v1 serves the latest one of an area.
CREATE TABLE early_warning (
    area_id    VARCHAR(50) NOT NULL,
    issued_at  DATE        NOT NULL,
    report     LONGTEXT    NOT NULL,
    created_at DATETIME(3) NOT NULL,
    PRIMARY KEY (area_id, issued_at)
);
