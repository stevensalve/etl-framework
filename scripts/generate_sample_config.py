#!/usr/bin/env python3
"""
Copy .env.example to a new environment-specific file, as a starting point.

Usage:
    python3 scripts/generate_sample_config.py --output .env
    python3 scripts/generate_sample_config.py --output .env.staging
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a starter environment config file")
    parser.add_argument("--output", default=".env", help="Destination file path (relative to repo root)")
    parser.add_argument("--force", action="store_true", help="Overwrite the destination if it already exists")
    args = parser.parse_args()

    source = PROJECT_ROOT / ".env.example"
    destination = PROJECT_ROOT / args.output

    if not source.exists():
        print(f"ERROR: {source} not found.", file=sys.stderr)
        return 1

    if destination.exists() and not args.force:
        print(f"ERROR: {destination} already exists. Use --force to overwrite.", file=sys.stderr)
        return 1

    shutil.copy(source, destination)
    print(f"Created {destination} from {source}. Edit it with real values before running any job.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
