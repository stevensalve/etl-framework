#!/usr/bin/env python3
"""
Validate that the environment is configured well enough to run jobs.

Usage:
    python3 scripts/validate_environment.py --check mysql_source
    python3 scripts/validate_environment.py --check all
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import settings

REQUIRED_BY_CHECK = {
    "mysql_source": [
        "source_mysql_host",
        "source_mysql_user",
        "source_mysql_password",
        "source_mysql_database",
    ],
    "mysql_destination": [
        "destination_mysql_host",
        "destination_mysql_user",
        "destination_mysql_password",
        "destination_mysql_database",
    ],
    "mongodb_source": ["source_mongodb_uri", "source_mongodb_database"],
    "clickhouse_destination": [
        "destination_clickhouse_host",
        "destination_clickhouse_database",
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate required environment configuration")
    parser.add_argument(
        "--check",
        choices=[
            "mysql_source",
            "mysql_destination",
            "mongodb_source",
            "clickhouse_destination",
            "all",
        ],
        default="all",
    )
    args = parser.parse_args()

    checks = REQUIRED_BY_CHECK.keys() if args.check == "all" else [args.check]

    all_ok = True
    for check_name in checks:
        missing = [field for field in REQUIRED_BY_CHECK[check_name] if not getattr(settings, field)]
        if missing:
            all_ok = False
            print(f"[MISSING] {check_name}: {', '.join(missing)}")
        else:
            print(f"[OK] {check_name}: all required variables are set.")

    if not all_ok:
        print(
            "\nOne or more required environment variables are missing. "
            "Set them in your .env file (see .env.example)."
        )
        return 1

    print("\nAll checked configuration groups are complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
