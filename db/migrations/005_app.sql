-- What people do in the app, and the current picture that results.
--
-- A pipeline run empties and refills the ops tables. The app tables are separate so that a run
-- never erases a person's action. They have no foreign keys to ops for the same reason:
-- Postgres refuses to empty a table that another table points at.

-- The day the data describes. The app uses this as "today".
CREATE TABLE ops.snapshot (
    as_of             date NOT NULL
);

CREATE SCHEMA app;

CREATE TABLE app.part_issue (
    request_id        uuid PRIMARY KEY,  -- chosen by the client, so a repeated click counts once
    work_order_number integer NOT NULL,
    bin               text NOT NULL,
    part_number       text NOT NULL,
    quantity          integer NOT NULL CHECK (quantity > 0),
    issued_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.repair_completion (
    work_order_number integer PRIMARY KEY,
    completed_at      timestamptz NOT NULL DEFAULT now()
);

-- Stock left in each bin after the parts issued in the app.
CREATE VIEW app.stock AS
SELECT stock.bin, stock.part_number, stock.counted_on,
       stock.on_hand - coalesce(sum(issue.quantity), 0)::integer AS available
FROM ops.stock
LEFT JOIN app.part_issue AS issue USING (bin, part_number)
GROUP BY stock.bin;

-- Work orders still open, and what each one is waiting for.
CREATE VIEW app.open_work_order AS
WITH issued AS (
    SELECT work_order_number, sum(quantity)::integer AS quantity
    FROM app.part_issue
    GROUP BY work_order_number
), available AS (
    SELECT part_number, sum(available)::integer AS quantity
    FROM app.stock
    GROUP BY part_number
), orders AS (
    SELECT work_order.number, work_order.tail, work_order.work_type, work_order.impact,
           work_order.opened_on,
           snapshot.as_of - work_order.opened_on AS days_open,
           failure.part_text, failure.condition, part.part_number, part.name AS part_name,
           coalesce(request.quantity_needed, 0) AS quantity_needed,
           coalesce(issued.quantity, 0) AS quantity_issued,
           coalesce(available.quantity, 0) AS quantity_available
    FROM ops.work_order
    CROSS JOIN ops.snapshot
    LEFT JOIN ops.failure ON failure.work_order_number = work_order.number
    LEFT JOIN ops.part USING (part_number)
    LEFT JOIN ops.work_order_part AS request ON request.work_order_number = work_order.number
    LEFT JOIN issued ON issued.work_order_number = work_order.number
    LEFT JOIN available ON available.part_number = part.part_number
    WHERE work_order.is_open
      AND NOT EXISTS (
          SELECT 1 FROM app.repair_completion AS completion
          WHERE completion.work_order_number = work_order.number
      )
)
SELECT *,
       CASE
           WHEN work_type <> 'REPAIR' THEN 'in inspection'
           WHEN part_number IS NULL THEN 'part not identified'
           WHEN quantity_issued >= quantity_needed THEN 'ready to install'
           WHEN quantity_available >= quantity_needed - quantity_issued THEN 'part in stock'
           ELSE 'out of stock'
       END AS stage
FROM orders;

-- Hours left before each inspection comes due.
CREATE VIEW app.inspection_due AS
SELECT aircraft_hours.tail, inspection_type.code AS type,
       max(inspection.aircraft_hours) + inspection_type.interval_hours
           - aircraft_hours.total_hours AS hours_left
FROM ops.aircraft_hours
JOIN ops.inspection USING (tail)
JOIN ops.inspection_type ON inspection_type.code = inspection.type
GROUP BY aircraft_hours.tail, aircraft_hours.total_hours, inspection_type.code;

-- One status per aircraft. The worst problem decides it.
CREATE VIEW app.aircraft_status AS
SELECT aircraft.tail,
       CASE
           WHEN EXISTS (SELECT 1 FROM app.open_work_order AS open_order
                        WHERE open_order.tail = aircraft.tail AND open_order.impact = 'NMC')
             OR EXISTS (SELECT 1 FROM app.inspection_due AS due
                        WHERE due.tail = aircraft.tail AND due.hours_left <= 0)
               THEN 'down'
           WHEN EXISTS (SELECT 1 FROM app.open_work_order AS open_order
                        WHERE open_order.tail = aircraft.tail)
               THEN 'degraded'
           ELSE 'mission capable'
       END AS status
FROM ops.aircraft;
