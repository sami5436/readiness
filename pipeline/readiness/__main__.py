"""Command line entry point: `python -m readiness <command>`."""

import argparse

import psycopg

from readiness.config import SYNTHETIC_DIR, database_url
from readiness.database import migrate
from readiness.generate.write import generate
from readiness.ingest.download_faa import FAA_FILE, download_faa
from readiness.ingest.load_raw import ingest_all
from readiness.ingest.make_sample import make_sample


def main() -> None:
    parser = argparse.ArgumentParser(prog="readiness")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate", help="write the synthetic source files")
    commands.add_parser("download", help="download the FAA reports")
    commands.add_parser("sample", help="cut the small FAA sample used by tests")
    commands.add_parser("ingest", help="copy every source into the raw tables")
    args = parser.parse_args()

    match args.command:
        case "generate":
            generate(SYNTHETIC_DIR)
            print(f"Wrote synthetic sources to {SYNTHETIC_DIR}")
        case "download":
            print(f"Downloaded {download_faa()}")
        case "sample":
            print(f"Wrote {make_sample(FAA_FILE)}")
        case "ingest":
            # One transaction: a failure leaves the database as it was.
            with psycopg.connect(database_url()) as conn:
                migrate(conn)
                for source, rows in ingest_all(conn, FAA_FILE).items():
                    print(f"{source}: {rows} rows")


if __name__ == "__main__":
    main()
