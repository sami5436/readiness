-- The object model: what the squadron has and what happens to it.
-- Constraints hold the rules, so a bug in the pipeline fails loudly instead of storing bad data.

CREATE SCHEMA ops;

CREATE TABLE ops.aircraft (
    tail              text PRIMARY KEY,
    serial            text NOT NULL UNIQUE,
    variant           text NOT NULL,
    base              text NOT NULL,
    delivered_on      date,
    baseline_hours    numeric(8, 1) NOT NULL,
    baseline_on       date NOT NULL
);

CREATE TABLE ops.part (
    part_number       text PRIMARY KEY,
    name              text NOT NULL UNIQUE,
    ata_chapter       text NOT NULL
);

-- Every spelling seen in the sources that resolved to a part.
CREATE TABLE ops.part_alias (
    alias             text NOT NULL,
    ata_chapter       text NOT NULL,  -- empty when the record gave no chapter
    part_number       text NOT NULL REFERENCES ops.part,
    times_seen        integer NOT NULL CHECK (times_seen > 0),
    PRIMARY KEY (alias, ata_chapter, part_number)
);

CREATE TABLE ops.stock (
    bin               text PRIMARY KEY,
    part_number       text NOT NULL REFERENCES ops.part,
    on_hand           integer NOT NULL CHECK (on_hand >= 0),
    unit_cost         numeric(10, 2),
    counted_on        date
);

CREATE TABLE ops.work_order (
    number            integer PRIMARY KEY,
    tail              text NOT NULL REFERENCES ops.aircraft,
    work_type         text NOT NULL CHECK (work_type IN ('REPAIR', '100HR', '500HR')),
    impact            text NOT NULL CHECK (impact IN ('NMC', 'PMC')),
    is_open           boolean NOT NULL,
    opened_on         date NOT NULL,
    closed_on         date,           -- can be missing on a closed order
    hours_down        numeric(8, 1),  -- missing while open, or when nothing supports a value
    hours_down_is_estimate boolean NOT NULL,
    aircraft_hours    numeric(8, 1),
    CHECK (NOT is_open OR closed_on IS NULL),
    CHECK (closed_on >= opened_on)
);

CREATE TABLE ops.work_order_part (
    work_order_number integer NOT NULL REFERENCES ops.work_order,
    part_number       text NOT NULL REFERENCES ops.part,
    quantity_needed   integer NOT NULL CHECK (quantity_needed > 0),
    PRIMARY KEY (work_order_number, part_number)
);

CREATE TABLE ops.failure (
    id                integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source            text NOT NULL CHECK (source IN ('squadron', 'faa')),
    tail              text REFERENCES ops.aircraft,
    work_order_number integer UNIQUE REFERENCES ops.work_order,
    faa_control_number text UNIQUE,
    part_number       text REFERENCES ops.part,  -- missing when the name is unresolved
    part_text         text NOT NULL,             -- the name as written
    ata_chapter       text,
    condition         text,
    occurred_on       date NOT NULL,
    description       text,
    -- FAA reports describe airline aircraft, so they can never point at one of ours.
    CONSTRAINT failure_source_rule CHECK (
        (source = 'squadron' AND tail IS NOT NULL AND work_order_number IS NOT NULL
            AND faa_control_number IS NULL)
        OR
        (source = 'faa' AND tail IS NULL AND work_order_number IS NULL
            AND faa_control_number IS NOT NULL)
    )
);

CREATE TABLE ops.inspection_type (
    code              text PRIMARY KEY,
    interval_hours    integer NOT NULL
);

INSERT INTO ops.inspection_type VALUES ('100HR', 100), ('500HR', 500);

-- Completed inspections. An inspection in progress is an open work order.
CREATE TABLE ops.inspection (
    id                integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tail              text NOT NULL REFERENCES ops.aircraft,
    type              text NOT NULL REFERENCES ops.inspection_type,
    aircraft_hours    numeric(8, 1) NOT NULL,
    completed_on      date,            -- unknown for inspections that came from the roster
    work_order_number integer UNIQUE REFERENCES ops.work_order
);

CREATE TABLE ops.flight (
    tail              text NOT NULL REFERENCES ops.aircraft,
    flown_on          date NOT NULL,
    departed_at       time NOT NULL,
    hours             numeric(4, 1) NOT NULL CHECK (hours > 0),
    PRIMARY KEY (tail, flown_on, departed_at)
);

CREATE INDEX ON ops.work_order (tail);
CREATE INDEX ON ops.failure (part_number);
CREATE INDEX ON ops.inspection (tail);

CREATE VIEW ops.aircraft_hours AS
SELECT aircraft.tail, aircraft.baseline_hours + coalesce(sum(flight.hours), 0) AS total_hours
FROM ops.aircraft
LEFT JOIN ops.flight ON flight.tail = aircraft.tail AND flight.flown_on >= aircraft.baseline_on
GROUP BY aircraft.tail;
