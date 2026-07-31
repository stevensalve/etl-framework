"""
Abstract connector interfaces.

Source connectors must support fetching data in bounded batches without
loading a full table/collection into memory. Destination connectors must
support batch writes and, where the underlying database supports it,
transactional commit/rollback.

New database support = implement SourceConnector and/or
DestinationConnector below. Nothing in core/ needs to change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class SourceConnector(ABC):
    """Common interface for all source database connectors."""

    @abstractmethod
    def connect(self) -> None:
        """Open the underlying connection. Raise ConnectionError on failure."""

    @abstractmethod
    def close(self) -> None:
        """Close the underlying connection. Must never raise."""

    @abstractmethod
    def fetch_batch(self, **kwargs) -> List[Dict[str, Any]]:
        """Fetch one bounded batch of records as a list of dicts."""


class DestinationConnector(ABC):
    """Common interface for all destination database connectors."""

    @abstractmethod
    def connect(self) -> None:
        """Open the underlying connection. Raise ConnectionError on failure."""

    @abstractmethod
    def close(self) -> None:
        """Close the underlying connection. Must never raise."""

    @abstractmethod
    def get_last_checkpoint_key(self, table_name: str, key_field: str) -> Optional[Any]:
        """Return MAX(key_field) currently stored in the destination table,
        or None if the table is empty. Used to resume incremental dumps.
        """

    @abstractmethod
    def insert_batch(self, table_name: str, columns: List[str], rows: List[tuple]) -> int:
        """Insert or upsert a batch of rows. Returns the number of rows written.

        Raises BatchInsertError on failure. Implementations that support
        transactions must roll back the failed batch before raising.
        """

    @abstractmethod
    def count_records_in_window(self, table_name: str, datetime_field: str, start: str, end: str) -> int:
        """Count destination records where datetime_field is in [start, end)."""

    @abstractmethod
    def fetch_keys_in_window(
        self, table_name: str, key_field: str, datetime_field: str, start: str, end: str
    ) -> set:
        """Return the set of primary key values present in the destination
        for the given time window. Used by the validation job to diff
        against the source key set.
        """
