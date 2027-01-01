"""Command-line interface for the timesheet consolidator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from consolidate.config import DEFAULT_CONFIG_PATH, load_config
from consolidate.pipeline import consolidate_folder


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for ``python -m consolidate``."""
    parser = argparse.ArgumentParser(
        prog="consolidate",
        description=(
            "Scan a folder of weekly site timesheets, normalise and validate "
            "the rows, and write a master workbook with Data, Summary, and "
            "Exceptions sheets."
        ),
    )
    parser.add_argument(
        "input_dir",
        help="Folder containing one .xlsx workbook per site",
    )
    parser.add_argument(
        "--out",
        required=True,
        help="Path of the master workbook to write",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="YAML file with column-name mappings (default: config.yaml)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns 0 on success and 1 on a handled error."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        result = consolidate_folder(args.input_dir, args.out, config)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    print(f"Read {result.files_read} workbook(s) from {Path(args.input_dir)}")
    print(f"Valid rows: {result.valid_rows}")
    print(f"Exception rows: {result.exception_rows}")
    print(f"Total hours (valid rows): {result.total_hours:.2f}")
    print(f"Wrote {result.output_path}")
    return 0
