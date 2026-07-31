"""
Small, generic helper functions with no database-specific knowledge.

Database-specific value conversion (e.g. MySQL value -> ClickHouse type)
lives in connectors/clickhouse_connector.py, not here, so this module
stays reusable across every connector.
"""

from __future__ import annotations

from typing import Iterator, List, TypeVar

T = TypeVar("T")


def chunked(items: List[T], chunk_size: int) -> Iterator[List[T]]:
    """Yield successive chunk_size-sized slices of a list.

    Used everywhere a batch needs to be split into smaller insert-sized
    pieces without loading a second full copy of the data into memory.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")

    for i in range(0, len(items), chunk_size):
        yield items[i : i + chunk_size]


def mask_value(value: str, visible_chars: int = 0) -> str:
    """Return a masked representation of a sensitive string, for logging."""
    if not value:
        return "***"
    if visible_chars <= 0:
        return "***MASKED***"
    return value[:visible_chars] + "***MASKED***"


def safe_repr(value) -> str:
    """Repr a value for error messages without risking huge log lines."""
    text = repr(value)
    if len(text) > 200:
        return text[:200] + "...(truncated)"
    return text
