# The pipeline, step by step

Each step has its own folder under `pipeline/readiness/`.

## Step 1: ingest

Folder: `ingest/`. Command: `python -m readiness ingest`.

This step copies each source file into a table in the `raw` schema. Every column is stored as text, exactly as it appears in the file, plus the row number.

**Why keep an exact copy?** When a number looks wrong in the app, you can follow it back to the line it came from. If the loader fixed values on the way in, the original would be gone.

**What it refuses.** If a source renames or drops a column the pipeline needs, the load stops with an error that names the column. Loading blanks instead would hide the problem.

**Running it twice is safe.** Each run replaces the raw rows, so nothing is counted twice. All five sources load in one transaction, so a failure leaves the database as it was.

### The FAA file

`python -m readiness download` fetches the 2025 Service Difficulty Reports from the [FAA download page](https://www.faa.gov/av-info/download_SDR). The file has 67,655 reports and 76 columns. The pipeline loads every report and keeps the 8 columns the model uses.

The code records a checksum of the file. If the FAA corrects old reports, the download still works and prints a warning that the counts may differ from the README.

The file is 33 MB, so it is not in git. Tests use `data/faa/sample-2025.csv`, which holds every 100th report.

### Migrations

Database tables are defined in numbered SQL files under `db/migrations/`. The `schema_migrations` table remembers which files have run, so each one runs once.
