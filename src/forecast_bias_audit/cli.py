"""Command line interface for forecast-bias-audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .audit import audit_csv, render_json, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forecast-bias-audit",
        description=(
            "Audit forecast accuracy from a CSV with sku, period, "
            "forecast and actual columns."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    audit = subparsers.add_parser(
        "audit", help="Audit a forecast CSV and print a report."
    )
    audit.add_argument("csv_file", help="Path to the CSV file to audit.")
    audit.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Report format. Default is markdown.",
    )
    audit.add_argument(
        "--output",
        help="Write the report to this file instead of printing it.",
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "audit":
        try:
            report = audit_csv(args.csv_file)
        except (OSError, ValueError) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        text = (
            render_json(report)
            if args.format == "json"
            else render_markdown(report)
        )
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
