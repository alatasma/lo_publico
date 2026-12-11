"""CLI for read-only IRC benchmark summaries."""
from __future__ import annotations

import argparse
from pathlib import Path

from benchmark import write_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize a curated IRC benchmark TSV without database access.")
    parser.add_argument("manifest", type=Path, help="curated TSV manifest")
    parser.add_argument("--output", type=Path, required=True, help="JSON report destination")
    args = parser.parse_args()
    report = write_report(args.manifest, args.output)
    print(f"{report['summary']['records']} records -> {args.output}")


if __name__ == "__main__":
    main()
