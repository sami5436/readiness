"""Command line entry point: `python -m readiness <command>`."""

import argparse

from readiness.config import SYNTHETIC_DIR
from readiness.generate.write import generate


def main() -> None:
    parser = argparse.ArgumentParser(prog="readiness")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("generate", help="write the synthetic source files")
    args = parser.parse_args()

    if args.command == "generate":
        generate(SYNTHETIC_DIR)
        print(f"Wrote synthetic sources to {SYNTHETIC_DIR}")


if __name__ == "__main__":
    main()
