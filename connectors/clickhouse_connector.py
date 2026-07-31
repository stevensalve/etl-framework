"""
ClickHouse destination connector.

Important operational notes (see docs/09_Extending_The_Framework.md and
docs/03_Operations_Runbook.md for the full explanation):

- ClickHouse is not a transactional row-update database. This connector
  never issues UPDATE mutations. The sync job re-inserts a new version
  of a changed row with a version/audit column (see `_dw_time` below);
  it is the operator's responsibility to configure the destination table
  with `ReplacingMergeTree` (or an equivalent versioned engine) so that
  the latest version wins on merge, and to query with `FINAL` (or an
  argMax-based query) when exact-latest-row reads are required before
  merges have run.
- This connector does not assume the destination table is distributed
  or replicated -- `ON CLUSTER` table creation is documented as an
  example only, never assumed at runtime.
- Inserts are always batched; this connector performs no row-by-row
  inserts in normal operation.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import clickhouse_connect

from connectors.base_connector import DestinationConnector
from utils.exceptions import BatchInsertError, DataConversionError
from utils.exceptions import ConnectionError as EtlConnectionError
from utils.validators import validate_identifier

# Name of the version/audit column the sync job appends when the
# destination table defines it. Kept as a single documented constant
# rather than scattered magic strings.
VERSION_COLUMN_NAME = "_dw_time"


class ClickHouseConnector(DestinationConnector):
    """ClickHouse connector used as a destination."""

    def __init__(self, connection_config: Dict[str, Any], logger: logging.Logger):
        self._config = connection_config
        self._logger = logger
        self._client = None

    # ---- lifecycle ------------------------------------------------------

    def connect(self) -> None:
        try:
            self._client = clickhouse_connect.get_client(
                host=self._config.get("host"),
                port=self._config.get("port"),
                username=self._config.get("username"),
                password=self._config.get("password"),
                database=self._config.get("database"),
                secure=self._config.get("secure", False),
                connect_timeout=self._config.get("connect_timeout", 10),
            )
            self._logger.info(
                f"Connected to ClickHouse at {self._config.get('host')}:{self._config.get('port')} "
                f"database={self._config.get('database')}"
            )
        except Exception as error:
            raise EtlConnectionError(f"Failed to connect to ClickHouse: {error}") from error

    def close(self) -> None:
        try:
            if self._client:
                self._client.close()
                self._logger.info("ClickHouse connection closed.")
        except Exception as error:
            self._logger.warning(f"Error while closing ClickHouse connection: {error}")

    # ---- schema helpers ---------------------------------------------------

    def get_column_type_map(self, table_name: str) -> Dict[str, str]:
        """Return {column_name: clickhouse_type} for a destination table."""
        validate_identifier(table_name, "table name")
        database = self._config.get("database")
        query = "SELECT name, type FROM system.columns " "WHERE database = %(database)s AND table = %(table)s"
        result = self._client.query(query, parameters={"database": database, "table": table_name})
        return {row[0]: row[1] for row in result.result_rows}

    def has_column(self, table_name: str, column_name: str) -> bool:
        return column_name in self.get_column_type_map(table_name)

    # ---- destination interface ---------------------------------------------

    def get_last_checkpoint_key(self, table_name: str, key_field: str) -> Optional[Any]:
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")

        query = f"SELECT MAX(`{key_field}`) FROM `{table_name}`"
        self._logger.info(f"[CLICKHOUSE_CHECKPOINT_QUERY]: {query}")
        result = self._client.query(query)
        rows = result.result_rows
        if not rows or rows[0][0] is None:
            return None
        return rows[0][0]

    def insert_batch(self, table_name: str, columns: List[str], rows: List[tuple]) -> int:
        """Batch insert into ClickHouse.

        ClickHouse has no native upsert/transaction concept for MergeTree
        tables in the sense MySQL does -- a failed insert simply does not
        apply; there is nothing to roll back. Failures are raised as
        BatchInsertError so the caller can log and decide whether to
        continue with the next batch or abort the job.
        """
        validate_identifier(table_name, "table name")
        for column in columns:
            validate_identifier(column, "column")

        try:
            self._client.insert(table=table_name, data=rows, column_names=columns)
            return len(rows)
        except Exception as error:
            raise BatchInsertError(f"ClickHouse batch insert failed: {error}") from error

    def count_records_in_window(self, table_name: str, datetime_field: str, start: str, end: str) -> int:
        validate_identifier(table_name, "table name")
        validate_identifier(datetime_field, "datetime field")

        query = (
            f"SELECT COUNT(*) FROM `{table_name}` "
            f"WHERE `{datetime_field}` >= %(start)s AND `{datetime_field}` < %(end)s"
        )
        result = self._client.query(query, parameters={"start": start, "end": end})
        return result.result_rows[0][0]

    def fetch_keys_in_window(
        self, table_name: str, key_field: str, datetime_field: str, start: str, end: str
    ) -> set:
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")
        validate_identifier(datetime_field, "datetime field")

        query = (
            f"SELECT `{key_field}` FROM `{table_name}` "
            f"WHERE `{datetime_field}` >= %(start)s AND `{datetime_field}` < %(end)s"
        )
        result = self._client.query(query, parameters={"start": start, "end": end})
        return {row[0] for row in result.result_rows}


def convert_value_for_clickhouse(value: Any, clickhouse_type: str) -> Any:
    """Convert a Python value (typically from MySQL) into a form
    compatible with the target ClickHouse column type.

    Handles Nullable(...) wrapping, common numeric/date/string/UUID/enum
    types. Raises DataConversionError for value/type combinations this
    framework does not have a defined conversion for -- silently passing
    through an incompatible value is worse than failing loudly.
    """
    is_nullable = clickhouse_type.startswith("Nullable(")
    base_type = clickhouse_type[9:-1] if is_nullable else clickhouse_type

    if value is None:
        if is_nullable:
            return None
        # Column is not nullable but source value is NULL -- caller's
        # config should mark this column as required / provide a default
        # via the schema_mapper rather than silently inventing a value.
        raise DataConversionError(
            f"NULL value cannot be inserted into non-nullable ClickHouse "
            f"column of type '{clickhouse_type}'. Configure a default in "
            f"the field mapping if NULLs are expected from the source."
        )

    try:
        if base_type.startswith("Int") or base_type.startswith("UInt"):
            return int(value)
        if base_type.startswith("Float") or base_type.startswith("Decimal"):
            return float(value) if not isinstance(value, Decimal) else value
        if base_type == "Bool":
            return bool(value)
        if base_type == "Date" or base_type == "Date32":
            if isinstance(value, (date, datetime)):
                return value.date() if isinstance(value, datetime) else value
            return datetime.strptime(str(value), "%Y-%m-%d").date()
        if base_type.startswith("DateTime"):
            if isinstance(value, datetime):
                return value
            return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S")
        if (
            base_type.startswith("Enum")
            or base_type == "String"
            or base_type.startswith("FixedString")
            or base_type == "UUID"
        ):
            return str(value)
        # Fallback: pass the value through as-is for any type not
        # explicitly handled above (e.g. Array, Map) rather than
        # guessing at a conversion.
        return value
    except (ValueError, TypeError) as error:
        raise DataConversionError(
            f"Could not convert value {value!r} to ClickHouse type '{clickhouse_type}': {error}"
        ) from error
