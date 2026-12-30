"""CLI entry point for May AI."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .doctor import format_doctor_report, run_doctor


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(prog="may-ai", description="May AI command-line tools.")
    parser.add_argument("--version", action="version", version=f"may-ai {__version__}")

    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("doctor", help="Check local environment and key configuration safely.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute the May AI CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "doctor":
        print(format_doctor_report(run_doctor()))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
