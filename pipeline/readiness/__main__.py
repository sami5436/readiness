"""Command line entry point: `python -m readiness <command>`."""

import argparse

import psycopg

from readiness.config import SYNTHETIC_DIR, database_url
from readiness.database import migrate
from readiness.generate.write import generate
from readiness.ingest.download_faa import FAA_FILE, download_faa
from readiness.ingest.load_raw import ingest_all
from readiness.ingest.make_sample import FAA_SAMPLE, make_sample
from readiness.load.build import build
from readiness.report.measure import measure
from readiness.report.render import render, write_report


def main() -> None:
    parser = argparse.ArgumentParser(prog="readiness")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate", help="write the synthetic source files")
    commands.add_parser("download", help="download the FAA reports")
    commands.add_parser("sample", help="cut the small FAA sample used by tests")
    run_parser = commands.add_parser("run", help="ingest, build the tables, write the report")
    run_parser.add_argument(
        "--sample", action="store_true", help="use the small FAA sample and skip the report"
    )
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
            run(use_sample=args.sample)


def run(use_sample: bool) -> None:
    faa_file = FAA_SAMPLE if use_sample else FAA_FILE
    if not faa_file.exists():
        raise SystemExit("The FAA file is missing. Run `python -m readiness download` first.")
    # One transaction: a failure leaves the database as it was.
    with psycopg.connect(database_url()) as conn:
        migrate(conn)
        ingest_all(conn, faa_file)
        build(conn)
        report = measure(conn)
    if not use_sample:  # the published numbers describe the full file
        write_report(report)
    print(render(report))


if __name__ == "__main__":
    main()
