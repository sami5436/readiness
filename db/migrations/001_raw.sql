-- Raw layer: an exact text copy of every source row.
-- Nothing edits these tables after loading, so any later number can be traced back to a source line.

CREATE SCHEMA raw;

CREATE TABLE raw.fleet_roster (
    row_number        integer PRIMARY KEY,
    tail_no           text NOT NULL,
    serial            text NOT NULL,
    type              text NOT NULL,
    base              text NOT NULL,
    delivered         text NOT NULL,
    airframe_hrs      text NOT NULL,
    hrs_as_of         text NOT NULL,
    last_100hr_at     text NOT NULL,
    last_500hr_at     text NOT NULL
);

CREATE TABLE raw.work_orders (
    row_number        integer PRIMARY KEY,
    wo                text NOT NULL,
    acft              text NOT NULL,
    type              text NOT NULL,
    impact            text NOT NULL,
    status            text NOT NULL,
    opened            text NOT NULL,
    closed            text NOT NULL,
    ata               text NOT NULL,
    part              text NOT NULL,
    qty               text NOT NULL,
    condition         text NOT NULL,
    hours_down        text NOT NULL,
    acft_hrs          text NOT NULL
);

CREATE TABLE raw.parts_inventory (
    row_number        integer PRIMARY KEY,
    bin               text NOT NULL,
    part_number       text NOT NULL,
    description       text NOT NULL,
    on_hand           text NOT NULL,
    unit_cost         text NOT NULL,
    counted           text NOT NULL
);

CREATE TABLE raw.flight_log (
    row_number        integer PRIMARY KEY,
    date              text NOT NULL,
    dep               text NOT NULL,
    acft              text NOT NULL,
    hours             text NOT NULL
);

-- The FAA file has 76 columns. These are the ones the model uses.
CREATE TABLE raw.faa_reports (
    row_number        integer PRIMARY KEY,
    control_number    text NOT NULL,
    difficulty_date   text NOT NULL,
    jasc_code         text NOT NULL,
    aircraft_make     text NOT NULL,
    aircraft_model    text NOT NULL,
    part_name         text NOT NULL,
    part_condition    text NOT NULL,
    discrepancy       text NOT NULL
);
