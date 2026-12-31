-- What the question box can see. A language model writes queries against these views, so names
-- are plain words and each comment is written for the model. The API sends the comments to it.

CREATE SCHEMA ask;

CREATE VIEW ask.aircraft AS
SELECT aircraft.tail, variant, base, status, total_hours, delivered_on,
       (SELECT hours_left FROM app.inspection_due AS due
        WHERE due.tail = aircraft.tail AND due.type = '100HR') AS hours_to_100hr_inspection,
       (SELECT hours_left FROM app.inspection_due AS due
        WHERE due.tail = aircraft.tail AND due.type = '500HR') AS hours_to_500hr_inspection
FROM ops.aircraft
JOIN app.aircraft_status USING (tail)
JOIN ops.aircraft_hours USING (tail);

COMMENT ON VIEW ask.aircraft IS 'One row per squadron aircraft, as it stands today.';
COMMENT ON COLUMN ask.aircraft.tail IS 'Aircraft ID, such as RD-117.';
COMMENT ON COLUMN ask.aircraft.variant IS '''737-700C'', ''737-800'' or ''737-800ER''.';
COMMENT ON COLUMN ask.aircraft.base IS '''NAS CEDAR BAY'' or ''NAS NORTH POINT'', in every view.';
COMMENT ON COLUMN ask.aircraft.status IS
    '''mission capable'', ''degraded'' (flies with a defect) or ''down'' (grounded).';
COMMENT ON COLUMN ask.aircraft.total_hours IS 'Flight hours since the aircraft was built.';
COMMENT ON COLUMN ask.aircraft.hours_to_100hr_inspection IS
    'Flight hours left before the 100 hour inspection is due. Zero or less means overdue.';
COMMENT ON COLUMN ask.aircraft.hours_to_500hr_inspection IS
    'Flight hours left before the 500 hour inspection is due. Zero or less means overdue.';

CREATE VIEW ask.open_work_order AS
SELECT number, tail, base,
       CASE WHEN work_type = 'REPAIR' THEN 'repair' ELSE 'inspection' END AS kind,
       impact = 'NMC' AS grounds_aircraft,
       opened_on, days_open, part_number, part_name, part_text AS part_as_written, condition,
       quantity_needed, quantity_issued, quantity_available AS quantity_in_stock, stage
FROM app.open_work_order
JOIN ops.aircraft USING (tail);

COMMENT ON VIEW ask.open_work_order IS
    'Unfinished repairs and inspections, and what each one is waiting for.';
COMMENT ON COLUMN ask.open_work_order.number IS 'Work order number. Name it work_order_number.';
COMMENT ON COLUMN ask.open_work_order.kind IS '''repair'' or ''inspection''.';
COMMENT ON COLUMN ask.open_work_order.grounds_aircraft IS
    'True if the aircraft may not fly until this is finished.';
COMMENT ON COLUMN ask.open_work_order.part_name IS
    'Catalog name in capitals. Null if nobody could identify the part.';
COMMENT ON COLUMN ask.open_work_order.stage IS
    '''in inspection'', ''part not identified'', ''ready to install'', ''part in stock'' or ''out of stock''.';

CREATE VIEW ask.repair AS
SELECT work_order.number, work_order.tail, aircraft.base, aircraft.variant,
       failure.part_number, part.name AS part_name, failure.part_text AS part_as_written,
       failure.condition, work_order.impact = 'NMC' AS grounded_aircraft, work_order.opened_on,
       work_order.is_open AND completion.work_order_number IS NULL AS is_open,
       CASE WHEN completion.work_order_number IS NULL THEN work_order.closed_on
            ELSE snapshot.as_of END AS closed_on,
       work_order.hours_down, work_order.hours_down_is_estimate
FROM ops.work_order
CROSS JOIN ops.snapshot
JOIN ops.aircraft USING (tail)
JOIN ops.failure ON failure.work_order_number = work_order.number
LEFT JOIN ops.part USING (part_number)
LEFT JOIN app.repair_completion AS completion ON completion.work_order_number = work_order.number;

COMMENT ON VIEW ask.repair IS
    'Every part failure on squadron aircraft and its repair, open or finished, since 2025-01-01. Use this for downtime and for how often parts fail.';
COMMENT ON COLUMN ask.repair.number IS 'Work order number. Name it work_order_number.';
COMMENT ON COLUMN ask.repair.part_name IS
    'Catalog name in capitals. Null if nobody could identify the part.';
COMMENT ON COLUMN ask.repair.condition IS
    'DAMAGED, FAULT, INOPERATIVE, WORN, CORRODED, CRACKED or LEAKING. Null if not recorded.';
COMMENT ON COLUMN ask.repair.opened_on IS 'The day the part failed.';
COMMENT ON COLUMN ask.repair.closed_on IS 'Can be null on a finished repair.';
COMMENT ON COLUMN ask.repair.hours_down IS
    'Downtime: hours the aircraft could not fly. Null while open or unknown.';

CREATE VIEW ask.inspection AS
SELECT tail, base, type, completed_on, inspection.aircraft_hours
FROM ops.inspection
JOIN ops.aircraft USING (tail);

COMMENT ON VIEW ask.inspection IS 'Finished inspections.';
COMMENT ON COLUMN ask.inspection.type IS '''100HR'' or ''500HR''.';
COMMENT ON COLUMN ask.inspection.completed_on IS 'Null if it was done before 2025.';
COMMENT ON COLUMN ask.inspection.aircraft_hours IS 'Total flight hours at the inspection.';

CREATE VIEW ask.flight AS
SELECT tail, base, flown_on, departed_at, hours
FROM ops.flight
JOIN ops.aircraft USING (tail);

COMMENT ON VIEW ask.flight IS 'One row per flight by a squadron aircraft.';

CREATE VIEW ask.stock AS
SELECT stock.bin, stock.part_number, part.name AS part_name, stock.available, counted.unit_cost,
       stock.counted_on
FROM app.stock
JOIN ops.stock AS counted USING (bin)
JOIN ops.part ON part.part_number = stock.part_number;

COMMENT ON VIEW ask.stock IS
    'Parts on the shelf, one row per bin. One part can be in several bins, so sum them.';
COMMENT ON COLUMN ask.stock.available IS 'Parts left in the bin.';
COMMENT ON COLUMN ask.stock.unit_cost IS 'US dollars for one. Can be null.';

CREATE VIEW ask.part AS
SELECT part_number, name AS part_name, ata_chapter
FROM ops.part;

COMMENT ON VIEW ask.part IS 'The parts catalog, including parts with no stock.';
COMMENT ON COLUMN ask.part.ata_chapter IS
    'Aircraft system as a two digit code, such as 29 for hydraulics and 32 for landing gear.';

CREATE VIEW ask.airline_report AS
SELECT failure.occurred_on, failure.part_number, part.name AS part_name,
       failure.part_text AS part_as_written, failure.ata_chapter, failure.condition,
       failure.description
FROM ops.failure
LEFT JOIN ops.part USING (part_number)
WHERE failure.source = 'faa';

COMMENT ON VIEW ask.airline_report IS
    'Failures that US airlines reported to the FAA in 2025 on similar aircraft. These are never squadron aircraft. Use only when the question mentions airlines, the FAA or the industry.';

-- The model's SQL runs as this role. It can read these views and nothing else of ours.
-- A role belongs to the whole server, so another database may have created it already.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'readiness_question') THEN
        CREATE ROLE readiness_question NOLOGIN;
    END IF;
END
$$;

GRANT USAGE ON SCHEMA ask TO readiness_question;
GRANT SELECT ON ALL TABLES IN SCHEMA ask TO readiness_question;
