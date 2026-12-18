"""Command-line entry point:  python -m movietogether <command> [options]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from movietogether.build import DB_PATH, build_database
from movietogether.demo import parse_person, run_demo
from movietogether.fetch import RAW_DIR, SOURCES, fetch
from movietogether.models import GroupProfile, PlanRequest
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

    plan_cmd = commands.add_parser("demo-plan", help="Plan one movie night on the built database")
    plan_cmd.add_argument("--person", action="append", default=[],
                          help='repeatable, e.g. "Alice:Comedy=4,Horror=0,!War" (! = hard exclude)')
    plan_cmd.add_argument("--k", type=int, default=2, help="exactly this many movies (1-3)")
    plan_cmd.add_argument("--budget", type=int, default=240, help="total minutes incl. breaks (30-480)")
    plan_cmd.add_argument("--break", dest="break_minutes", type=int, default=15, help="minutes between movies (0-30)")
    plan_cmd.add_argument("--lock", type=int, action="append", default=[], help="movie ID that must be included")
    plan_cmd.add_argument("--min-ratings", type=int, default=5, help="minimum number of ratings")
    plan_cmd.add_argument("--mode", choices=["mean", "min"], default="mean", help="how to combine people")
    plan_cmd.add_argument("--db", default=str(DB_PATH), help="database built by `build`")

    args = parser.parse_args()
    if args.command == "fetch":
        fetch(args.dataset, force=args.force)
    elif args.command == "build":
        for name, n in build_database(RAW_DIR, Path(args.db)).items():
            print(f"{name:<18}{n:>9,}")
    elif args.command == "quality-report":
        run_quality_report(RAW_DIR, Path(args.out))
    elif args.command == "demo-plan":
        try:
            people = tuple(parse_person(spec) for spec in (args.person or ["You:"]))
            group = GroupProfile(people, args.mode)
            request = PlanRequest(args.k, args.budget, args.break_minutes, tuple(args.lock), args.min_ratings)
            print(run_demo(Path(args.db), group, request))
        except (ValueError, FileNotFoundError) as err:   # input errors, not crashes
            print(f"error: {err}", file=sys.stderr)
            sys.exit(2)


if __name__ == "__main__":
    main()
