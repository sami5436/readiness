-- Two FAA reports are duplicates only when all of their columns agree, including the ones
-- this table does not store. The fingerprint is a hash of the whole row.
TRUNCATE raw.faa_reports;
ALTER TABLE raw.faa_reports ADD COLUMN fingerprint text NOT NULL;
