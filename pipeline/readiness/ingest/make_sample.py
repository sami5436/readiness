"""Cut a small sample from the FAA file, so tests and CI do not need the 33 MB download."""

import csv
from pathlib import Path

from readiness.config import FAA_DIR
from readiness.ingest.sources import FAA_REPORTS

FAA_SAMPLE = FAA_DIR / "sample-2025.csv"
KEEP_EVERY = 100


def make_sample(faa_file: Path) -> Path:
    with (
        faa_file.open(encoding="utf-8-sig", newline="") as source,
        FAA_SAMPLE.open("w", newline="") as sample,
    ):
        writer = csv.DictWriter(
            sample, list(FAA_REPORTS.columns), extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(row for i, row in enumerate(csv.DictReader(source)) if i % KEEP_EVERY == 0)
    return FAA_SAMPLE
