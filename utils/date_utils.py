"""
Date and time helper functions used by sync and validation jobs.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from utils.exceptions import ValidationError

DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def parse_date_string(date_str: str) -> datetime:
    """Parse a 'YYYY-MM-DD' string, raising ValidationError on bad input."""
    try:
        return datetime.strptime(date_str, DATE_FORMAT)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid date '{date_str}'. Expected format: {DATE_FORMAT} (e.g. 2026-07-31)."
        ) from exc


def get_day_boundaries(date_str: str) -> tuple[str, str]:
    """Return (start_datetime_str, end_datetime_str) covering a full day.

    end_datetime_str is exclusive (start of the next day), so callers
    should filter with `>= start AND < end`.
    """
    day_start = parse_date_string(date_str)
    day_end = day_start + timedelta(days=1)
    return day_start.strftime(DATETIME_FORMAT), day_end.strftime(DATETIME_FORMAT)


def get_hour_boundaries(date_str: str, hour: int) -> tuple[str, str]:
    """Return (start_datetime_str, end_datetime_str) covering one hour bucket."""
    if not 0 <= hour <= 23:
        raise ValidationError(f"Invalid hour bucket '{hour}'. Must be between 0 and 23.")

    day_start = parse_date_string(date_str)
    hour_start = day_start + timedelta(hours=hour)
    hour_end = hour_start + timedelta(hours=1)
    return hour_start.strftime(DATETIME_FORMAT), hour_end.strftime(DATETIME_FORMAT)


def get_sync_window_start(time_in_minutes: int) -> str:
    """Return the datetime string marking the start of a sync window.

    Callers filter source records with: modified_field >= this value.
    """
    if time_in_minutes <= 0:
        raise ValidationError("time_in_minutes must be a positive integer.")

    window_start = datetime.now() - timedelta(minutes=time_in_minutes)
    return window_start.strftime(DATETIME_FORMAT)
