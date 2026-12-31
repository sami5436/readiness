-- The login the public API uses. It can read everything, and it can write only what the app
-- needs to store. If the API had a bug, it still could not change or delete the squadron's records.
-- Safe to run again, and needed again after a migration adds something the API writes.
-- Run it after the pipeline:
--   psql "$OWNER_URL" -v password="$API_PASSWORD" -f db/api_role.sql
-- The password is used only the first time, when the login does not exist yet.

SELECT NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'readiness_api') AS is_new \gset
\if :is_new
CREATE ROLE readiness_api LOGIN PASSWORD :'password';
\endif

GRANT USAGE ON SCHEMA raw, ops, quality, app, ask TO readiness_api;
GRANT SELECT ON ALL TABLES IN SCHEMA raw, ops, quality, app, ask TO readiness_api;
GRANT INSERT, DELETE ON app.part_issue, app.repair_completion TO readiness_api;
GRANT INSERT ON app.saved_question TO readiness_api;

-- Lets the API step down to the role that runs the model's SQL.
GRANT readiness_question TO readiness_api;

-- Tables added by later migrations are readable too.
ALTER DEFAULT PRIVILEGES IN SCHEMA raw, ops, quality, app, ask
    GRANT SELECT ON TABLES TO readiness_api;
