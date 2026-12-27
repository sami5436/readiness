"""Command line entry point: `python -m readiness <command>`."""

import argparse

import psycopg

from readiness.config import SYNTHETIC_DIR, database_url
from readiness.database import migrate
from readiness.generate.write import generate
from readiness.ingest.download_faa import FAA_FILE, download_faa
from readiness.ingest.load_raw import ingest_all
from readiness.ingest.make_sample import make_sample
from readiness.load.build import build
from readiness.report.measure import measure
from readiness.report.render import render, write_report


def main() -> None:
    parser = argparse.ArgumentParser(prog="readiness")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate", help="write the synthetic source files")
    commands.add_parser("download", help="download the FAA reports")
    commands.add_parser("sample", help="cut the small FAA sample used by tests")
    commands.add_parser("run", help="ingest every source, build the tables, write the report")
    args = parser.parse_args()

    match args.command:
        case "generate":
            generate(SYNTHETIC_DIR)
            print(f"Wrote synthetic sources to {SYNTHETIC_DIR}")
        case "download":
            print(f"Downloaded {download_faa()}")
        case "sample":
            print(f"Wrote {make_sample(FAA_FILE)}")
        case "run":
            run()


def run() -> None:
    if not FAA_FILE.exists():
        raise SystemExit("The FAA file is missing. Run `python -m readiness download` first.")
    # One transaction: a failure leaves the database as it was.
    with psycopg.connect(database_url()) as conn:
        migrate(conn)
        ingest_all(conn, FAA_FILE)
        build(conn)
        report = measure(conn)
    write_report(report)
    print(render(report))


if __name__ == "__main__":
    main()
