"""Settings shared by every pipeline step."""

import os
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
FAA_DIR = DATA_DIR / "faa"
MIGRATIONS_DIR = REPO_ROOT / "db" / "migrations"

# The synthetic squadron's history starts here and "today" is AS_OF.
# Both are fixed so the same question always has the same correct answer.
HISTORY_START = date(2025, 1, 1)
AS_OF = date(2026, 1, 15)

RANDOM_SEED = 20260115


def database_url() -> str:
    """Return the Postgres URL, defaulting to a local database with no password."""
    return os.environ.get("DATABASE_URL", "postgresql://localhost:5432/readiness")
