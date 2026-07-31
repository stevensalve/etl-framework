#!/usr/bin/env python3
"""
Scan date-wise log folders for ERROR-level entries.

Usage:
    python3 scripts/scan_logs_for_errors.py --date 31-Jul-2026
    python3 scripts/scan_logs_for_errors.py --last-days 3
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import settings


def scan_folder(folder: Path) -> list[str]:
    error_lines = []
    if not folder.exists():
        return error_lines

    for log_file in sorted(folder.glob("*.log")):
        with open(log_file, "r", errors="replace") as file_handle:
            for line_number, line in enumerate(file_handle, start=1):
                if "| ERROR" in line or "| CRITICAL" in line:
                    error_lines.append(f"{log_file.name}:{line_number}: {line.rstrip()}")
    return error_lines


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan log folders for ERROR-level entries")
    parser.add_argument("--date", help="Folder name in DD-MMM-YYYY format, e.g. 31-Jul-2026")
    parser.add_argument(
        "--last-days", type=int, default=1, help="Scan the last N days if --date is not given"
    )
    args = parser.parse_args()

    log_base = Path(settings.log_base_path)

    if args.date:
        dates_to_scan = [args.date]
    else:
        dates_to_scan = [
            (datetime.now() - timedelta(days=offset)).strftime("%d-%b-%Y") for offset in range(args.last_days)
        ]

    total_errors = 0
    for date_folder_name in dates_to_scan:
        folder = log_base / date_folder_name
        errors = scan_folder(folder)
        if errors:
            print(f"\n=== {date_folder_name}: {len(errors)} error line(s) ===")
            for line in errors:
                print(line)
        total_errors += len(errors)

    print(f"\nTotal error lines found: {total_errors}")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
