import pytest

from utils.utils import chunked, mask_value, safe_repr


def test_chunked_splits_evenly():
    items = list(range(10))
    chunks = list(chunked(items, 5))
    assert chunks == [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]


def test_chunked_splits_unevenly():
    items = list(range(7))
    chunks = list(chunked(items, 3))
    assert chunks == [[0, 1, 2], [3, 4, 5], [6]]


def test_chunked_empty_list():
    assert list(chunked([], 5)) == []


def test_chunked_rejects_non_positive_chunk_size():
    with pytest.raises(ValueError):
        list(chunked([1, 2, 3], 0))


def test_mask_value():
    assert mask_value("") == "***"
    assert mask_value("secretpassword") == "***MASKED***"
    assert mask_value("secretpassword", visible_chars=3) == "sec***MASKED***"


def test_safe_repr_truncates_long_values():
    long_value = "x" * 500
    result = safe_repr(long_value)
    assert len(result) < len(repr(long_value))
    assert result.endswith("...(truncated)")
