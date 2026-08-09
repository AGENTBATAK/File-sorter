"""Command line entry point: python3 -m breakdown.cli SCRIPT [--format ...]"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from .pipeline import run_file
from .reports import (
    render_call_sheet,
    render_csv,
    render_dood,
    render_stripboard,
    render_summary,
)
from .schedule import DEFAULT_EIGHTHS_PER_DAY, build_schedule


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="breakdown",
        description="Parse a screenplay into a production breakdown, stripboard and reports.",
    )
    parser.add_argument("script", help="Path to a screenplay (.fountain, .txt)")
    parser.add_argument(
        "--format",
        default="summary",
        choices=["summary", "json", "csv", "stripboard", "dood", "callsheet"],
    )
    parser.add_argument("--title", default=None)
    parser.add_argument("--revision", default="Draft")
    parser.add_argument("--day", type=int, default=1, help="Shoot day for --format callsheet")
    parser.add_argument("--eighths-per-day", type=int, default=DEFAULT_EIGHTHS_PER_DAY)
    parser.add_argument("--start-date", default=None, help="First shoot day, YYYY-MM-DD")
    args = parser.parse_args(argv)

    breakdown = run_file(args.script, title=args.title, revision=args.revision)

    if args.format == "summary":
        print(render_summary(breakdown))
        return 0
    if args.format == "json":
        print(json.dumps(breakdown.to_dict(), indent=2))
        return 0
    if args.format == "csv":
        sys.stdout.write(render_csv(breakdown))
        return 0

    start = date.fromisoformat(args.start_date) if args.start_date else None
    schedule = build_schedule(breakdown, eighths_per_day=args.eighths_per_day, start_date=start)

    if args.format == "stripboard":
        print(render_stripboard(breakdown, schedule))
    elif args.format == "dood":
        print(render_dood(breakdown, schedule))
    else:
        print(render_call_sheet(breakdown, schedule, args.day))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
