-- Open jobs that no aircraft could be found for. Someone must read the original and fix the ID.
CREATE VIEW app.unplaced_open_work_order AS
SELECT raw.wo AS work_order, raw.acft AS aircraft_text, raw.part AS part_text,
       raw.impact, raw.opened
FROM raw.work_orders AS raw
JOIN quality.row_outcome AS outcome
    ON outcome.source = 'work_orders' AND outcome.row_number = raw.row_number
WHERE outcome.outcome = 'quarantined' AND upper(raw.status) IN ('OPEN', 'O');
