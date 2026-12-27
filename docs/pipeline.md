# The pipeline, step by step

`python -m readiness run` runs all three steps. Each step has its own folder under `pipeline/readiness/`.

## Step 1: ingest

Folder: `ingest/`.

This step copies each source file into a table in the `raw` schema. Every column is stored as text, exactly as it appears in the file, plus the row number.

**Why keep an exact copy?** When a number looks wrong in the app, you can follow it back to the line it came from. If the loader fixed values on the way in, the original would be gone.

**What it refuses.** If a source renames or drops a column the pipeline needs, the load stops with an error that names the column. Loading blanks instead would hide the problem.

**Running it twice is safe.** Each run replaces the raw rows, so nothing is counted twice. All five sources load in one transaction, so a failure leaves the database as it was.

### The FAA file

`python -m readiness download` fetches the 2025 Service Difficulty Reports from the [FAA download page](https://www.faa.gov/av-info/download_SDR). The file has 67,655 reports and 76 columns. The pipeline loads every report and keeps the 8 columns the model uses, plus a fingerprint (a hash) of the whole row for finding duplicates.

The code records a checksum of the file. If the FAA corrects old reports, the download still works and prints a warning that the counts may differ from the README.

The file is 33 MB, so it is not in git. Tests use `data/faa/sample-2025.csv`, which holds every 100th report.

### Migrations

Database tables are defined in numbered SQL files under `db/migrations/`. The `schema_migrations` table remembers which files have run, so each one runs once.

## Step 2: build

Folder: `load/`. This step rebuilds every final table from the raw ones. `build.py` lists the order, and each source has its own path through the same four stages:

1. Clean every row. See [cleaning.md](cleaning.md).
2. Remove duplicates.
3. Match names to real aircraft and parts. See [matching.md](matching.md).
4. Load the row, or quarantine it with a reason.

Aircraft and parts load first, because every other record points at one of them. See [data-model.md](data-model.md) for the tables.

**A limit for M2.** This step empties the final tables and fills them again. Once the web app lets people change data, those changes will need a home that a rebuild does not erase.

## Step 3: report

Folder: `report/`. This step counts what happened to every row, scores the matches against the answer key, and writes the results to `docs/data-quality.json` and the README.

It is the only step that reads the answer key. It runs after the build, so the key cannot influence the results it scores.

The report ends with two gaps. An open repair on an unknown aircraft, or flight hours that belong to nobody, could make an aircraft look healthier than it is. The app must show these to the officer, not only the engineer.
