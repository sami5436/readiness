-- The login the public API uses. It can read everything, and it can write only what the app's
-- actions need. If the API had a bug, it still could not change or delete the squadron's records.
-- Run once per database, after the first pipeline run:
--   psql "$OWNER_URL" -v password="$API_PASSWORD" -f db/api_role.sql

CREATE ROLE readiness_api LOGIN PASSWORD :'password';

GRANT USAGE ON SCHEMA raw, ops, quality, app TO readiness_api;
GRANT SELECT ON ALL TABLES IN SCHEMA raw, ops, quality, app TO readiness_api;
GRANT INSERT, DELETE ON app.part_issue, app.repair_completion TO readiness_api;

-- Tables added by later migrations are readable too.
ALTER DEFAULT PRIVILEGES IN SCHEMA raw, ops, quality, app GRANT SELECT ON TABLES TO readiness_api;
