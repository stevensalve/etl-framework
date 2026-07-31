from datetime import datetime, timedelta

import pytest

from utils.date_utils import (
    get_day_boundaries,
    get_hour_boundaries,
    get_sync_window_start,
    parse_date_string,
)
from utils.exceptions import ValidationError


def test_parse_date_string_valid():
    result = parse_date_string("2026-07-31")
    assert result.year == 2026
    assert result.month == 7
    assert result.day == 31


def test_parse_date_string_invalid():
    with pytest.raises(ValidationError):
        parse_date_string("31-07-2026")
    with pytest.raises(ValidationError):
        parse_date_string("not-a-date")


def test_get_day_boundaries():
    start, end = get_day_boundaries("2026-07-31")
    assert start == "2026-07-31 00:00:00"
    assert end == "2026-08-01 00:00:00"


def test_get_hour_boundaries():
    start, end = get_hour_boundaries("2026-07-31", 5)
    assert start == "2026-07-31 05:00:00"
    assert end == "2026-07-31 06:00:00"


def test_get_hour_boundaries_invalid_hour():
    with pytest.raises(ValidationError):
        get_hour_boundaries("2026-07-31", 24)
    with pytest.raises(ValidationError):
        get_hour_boundaries("2026-07-31", -1)


def test_get_sync_window_start_positive_minutes():
    before = datetime.now() - timedelta(minutes=10, seconds=2)
    result_str = get_sync_window_start(10)
    result = datetime.strptime(result_str, "%Y-%m-%d %H:%M:%S")
    after = datetime.now() - timedelta(minutes=10, seconds=-2)
    assert before <= result <= after


def test_get_sync_window_start_rejects_non_positive():
    with pytest.raises(ValidationError):
        get_sync_window_start(0)
    with pytest.raises(ValidationError):
        get_sync_window_start(-5)
