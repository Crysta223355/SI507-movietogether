"""Command-line entry point:  python -m movietogether <command> [options]."""

from __future__ import annotations

import argparse
from pathlib import Path

from movietogether.build import DB_PATH, build_database
from movietogether.fetch import RAW_DIR, SOURCES, fetch
from movietogether.quality import run_quality_report


def main() -> None:
    """Parse the command line and run the requested subcommand."""
    parser = argparse.ArgumentParser(prog="movietogether")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch_cmd = commands.add_parser("fetch", help="Download a raw dataset into data/raw/")
    fetch_cmd.add_argument("--dataset", required=True, choices=sorted(SOURCES))
    fetch_cmd.add_argument("--force", action="store_true", help="Download again even if the file exists")

    report_cmd = commands.add_parser("quality-report", help="Print the data-quality funnel")
    report_cmd.add_argument("--out", default="reports/quality_funnel.csv", help="CSV to write")

    build_cmd = commands.add_parser("build", help="Build the SQLite database from data/raw/")
    build_cmd.add_argument("--db", default=str(DB_PATH), help="Database file to write")

    args = parser.parse_args()
    if args.command == "fetch":
        fetch(args.dataset, force=args.force)
    elif args.command == "build":
        for name, n in build_database(RAW_DIR, Path(args.db)).items():
            print(f"{name:<18}{n:>9,}")
    elif args.command == "quality-report":
        run_quality_report(RAW_DIR, Path(args.out))


if __name__ == "__main__":
    main()
