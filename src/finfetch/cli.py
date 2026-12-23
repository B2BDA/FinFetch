"""Command-line interface for FinFetch."""
import argparse
import json
import logging

from .core.pipeline import run
from .storage.writers import FORMATS
from .utils.logging import configure_logging


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser and document its available options."""
    parser = argparse.ArgumentParser(
        prog="finfetch",
        description="Discover, download and structure public financial datasets.",
    )
    parser.add_argument("--source", default="hkma", choices=["hkma"], help="Provider (currently hkma).")
    parser.add_argument("--dataset", default="payment_cards", choices=["payment_cards"], help="Dataset to collect.")
    parser.add_argument("--format", dest="output_format", choices=FORMATS, default="parquet", help="Output format (default: parquet).")
    parser.add_argument("--workdir", default=".", help="Root folder for data/ and pdfs/.")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent release workers (default: 4).")
    parser.add_argument("--max-pages", type=int, default=8, help="Maximum API pages for discovery (default: 8).")
    parser.add_argument("--force", action="store_true", help="Reprocess releases and bypass PDF cache.")
    parser.add_argument("--no-progress", action="store_true", help="Disable the progress bar.")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging.")
    return parser


def main(argv=None) -> int:
    """Run the CLI workflow and return a nonzero code if any release failed."""
    args = build_parser().parse_args(argv)
    configure_logging(logging.DEBUG if args.verbose else logging.INFO)
    summary = run(
        source=args.source, dataset=args.dataset, format=args.output_format,
        workdir=args.workdir, workers=args.workers, max_pages=args.max_pages,
        force=args.force, progress=not args.no_progress,
    )
    print(json.dumps(summary, indent=2))
    return int(bool(summary["errors"]))
