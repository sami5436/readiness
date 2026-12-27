-- What happened to each source row, and how each name was matched.

CREATE SCHEMA quality;

CREATE TABLE quality.row_outcome (
    source            text NOT NULL,
    row_number        integer NOT NULL,
    outcome           text NOT NULL
                      CHECK (outcome IN ('loaded', 'duplicate', 'quarantined', 'out of scope')),
    kept_row          integer,  -- for a duplicate, the row that was kept
    reason            text,     -- for a quarantined row, what was missing
    PRIMARY KEY (source, row_number),
    CHECK ((outcome = 'duplicate') = (kept_row IS NOT NULL)),
    CHECK ((outcome = 'quarantined') = (reason IS NOT NULL))
);

CREATE TABLE quality.entity_match (
    source            text NOT NULL,
    row_number        integer NOT NULL,
    entity            text NOT NULL CHECK (entity IN ('aircraft', 'part')),
    raw_value         text NOT NULL,
    ata_chapter       text NOT NULL,
    resolved_id       text,
    method            text NOT NULL,
    score             numeric(4, 1) NOT NULL,
    PRIMARY KEY (source, row_number, entity)
);

-- The review list: each value nobody could match, most common first.
CREATE VIEW quality.unresolved AS
SELECT entity, raw_value, ata_chapter, source, count(*) AS times_seen
FROM quality.entity_match
WHERE resolved_id IS NULL
GROUP BY entity, raw_value, ata_chapter, source
ORDER BY times_seen DESC, raw_value;
