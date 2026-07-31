"""
MySQL connector.

MySQL can act as either a source or a destination, so this single class
implements both SourceConnector and DestinationConnector. Uses
mysql-connector-python and parameterised queries throughout -- table and
column identifiers are validated by callers via
utils.validators.validate_identifier before being interpolated into SQL;
values are always passed as query parameters, never string-formatted.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import mysql.connector
from mysql.connector import Error as MySQLError

from connectors.base_connector import DestinationConnector, SourceConnector
from utils.exceptions import BatchInsertError
from utils.exceptions import ConnectionError as EtlConnectionError
from utils.validators import validate_identifier


class MySQLConnector(SourceConnector, DestinationConnector):
    """MySQL connector usable as a source and/or a destination."""

    def __init__(self, connection_config: Dict[str, Any], logger: logging.Logger):
        self._config = connection_config
        self._logger = logger
        self._connection = None

    # ---- lifecycle ------------------------------------------------------

    def connect(self) -> None:
        try:
            self._connection = mysql.connector.connect(**self._config)
            self._logger.info(
                f"Connected to MySQL at {self._config.get('host')}:{self._config.get('port')} "
                f"database={self._config.get('database')}"
            )
        except MySQLError as error:
            raise EtlConnectionError(f"Failed to connect to MySQL: {error}") from error

    def close(self) -> None:
        try:
            if self._connection and self._connection.is_connected():
                self._connection.close()
                self._logger.info("MySQL connection closed.")
        except Exception as error:
            self._logger.warning(f"Error while closing MySQL connection: {error}")

    # ---- source side ------------------------------------------------------

    def get_columns(self, table_name: str) -> List[str]:
        """Return the ordered column list for a table."""
        validate_identifier(table_name, "table name")
        cursor = self._connection.cursor()
        try:
            cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")
            return [row[0] for row in cursor.fetchall()]
        finally:
            cursor.close()

    def fetch_batch(
        self,
        table_name: str,
        key_field: str,
        after_key: Optional[Any] = None,
        limit: int = 10000,
        columns: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch up to `limit` rows ordered by key_field ascending.

        If after_key is None, starts from the very first row. Otherwise
        fetches rows with key_field > after_key. Used by the dump job for
        deterministic, resumable pagination.
        """
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")

        column_list = (
            ", ".join(f"`{validate_identifier(c, 'column')}`" for c in (columns or ["*"])) if columns else "*"
        )

        cursor = self._connection.cursor(dictionary=True)
        try:
            if after_key is None:
                query = f"SELECT {column_list} FROM `{table_name}` " f"ORDER BY `{key_field}` ASC LIMIT %s"
                params = (limit,)
            else:
                query = (
                    f"SELECT {column_list} FROM `{table_name}` "
                    f"WHERE `{key_field}` > %s ORDER BY `{key_field}` ASC LIMIT %s"
                )
                params = (after_key, limit)

            self._logger.info(f"[MYSQL_SELECT_QUERY]: {query.strip()}")
            self._logger.info(f"[MYSQL_SELECT_PARAMS]: {params}")

            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()

    def fetch_rows_modified_since(
        self,
        table_name: str,
        modified_field: str,
        since: str,
        offset: int,
        limit: int,
        key_field: str,
        columns: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch a page of rows modified since `since`, ordered by key_field."""
        validate_identifier(table_name, "table name")
        validate_identifier(modified_field, "modified field")
        validate_identifier(key_field, "primary key")

        column_list = (
            ", ".join(f"`{validate_identifier(c, 'column')}`" for c in (columns or ["*"])) if columns else "*"
        )

        cursor = self._connection.cursor(dictionary=True)
        try:
            query = (
                f"SELECT {column_list} FROM `{table_name}` "
                f"WHERE `{modified_field}` >= %s "
                f"ORDER BY `{key_field}` ASC LIMIT %s, %s"
            )
            params = (since, offset, limit)
            self._logger.info(f"[MYSQL_SELECT_QUERY]: {query.strip()}")
            self._logger.info(f"[MYSQL_SELECT_PARAMS]: {params}")
            cursor.execute(query, params)
            return cursor.fetchall()
        finally:
            cursor.close()

    def count_rows_modified_since(self, table_name: str, modified_field: str, since: str) -> int:
        validate_identifier(table_name, "table name")
        validate_identifier(modified_field, "modified field")

        cursor = self._connection.cursor()
        try:
            query = f"SELECT COUNT(*) FROM `{table_name}` WHERE `{modified_field}` >= %s"
            cursor.execute(query, (since,))
            return cursor.fetchone()[0]
        finally:
            cursor.close()

    def fetch_rows_by_keys(
        self, table_name: str, key_field: str, key_values: List[Any]
    ) -> List[Dict[str, Any]]:
        """Fetch specific rows by primary key value -- used by the
        validation job's recovery step to pull only the missing rows.
        """
        if not key_values:
            return []
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")

        cursor = self._connection.cursor(dictionary=True)
        try:
            placeholders = ", ".join(["%s"] * len(key_values))
            query = f"SELECT * FROM `{table_name}` WHERE `{key_field}` IN ({placeholders})"
            cursor.execute(query, tuple(key_values))
            return cursor.fetchall()
        finally:
            cursor.close()

    # ---- destination side ------------------------------------------------

    def get_last_checkpoint_key(self, table_name: str, key_field: str) -> Optional[Any]:
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")

        cursor = self._connection.cursor()
        try:
            query = f"SELECT MAX(`{key_field}`) FROM `{table_name}`"
            self._logger.info(f"[LAST_CHECKPOINT_QUERY]: {query}")
            cursor.execute(query)
            result = cursor.fetchone()
            return result[0] if result and result[0] is not None else None
        finally:
            cursor.close()

    def insert_batch(self, table_name: str, columns: List[str], rows: List[tuple]) -> int:
        """Upsert a batch using ON DUPLICATE KEY UPDATE.

        Requires the destination table to have a PRIMARY KEY or UNIQUE
        KEY matching the source's logical identity -- see docs for the
        assumption this relies on. The whole batch is committed together;
        on failure the transaction is rolled back and the error is
        raised so the caller can decide whether to abort the job.
        """
        validate_identifier(table_name, "table name")
        for column in columns:
            validate_identifier(column, "column")

        column_list = ", ".join(f"`{c}`" for c in columns)
        placeholders = ", ".join(["%s"] * len(columns))
        update_clause = ", ".join(f"`{c}` = VALUES(`{c}`)" for c in columns)

        query = (
            f"INSERT INTO `{table_name}` ({column_list}) VALUES ({placeholders}) "
            f"ON DUPLICATE KEY UPDATE {update_clause}"
        )

        cursor = self._connection.cursor()
        try:
            cursor.executemany(query, rows)
            self._connection.commit()
            return len(rows)
        except MySQLError as error:
            self._connection.rollback()
            raise BatchInsertError(f"MySQL batch insert failed, transaction rolled back: {error}") from error
        finally:
            cursor.close()

    def count_records_in_window(self, table_name: str, datetime_field: str, start: str, end: str) -> int:
        validate_identifier(table_name, "table name")
        validate_identifier(datetime_field, "datetime field")

        cursor = self._connection.cursor()
        try:
            query = (
                f"SELECT COUNT(*) FROM `{table_name}` "
                f"WHERE `{datetime_field}` >= %s AND `{datetime_field}` < %s"
            )
            cursor.execute(query, (start, end))
            return cursor.fetchone()[0]
        finally:
            cursor.close()

    def fetch_keys_in_window(
        self, table_name: str, key_field: str, datetime_field: str, start: str, end: str
    ) -> set:
        validate_identifier(table_name, "table name")
        validate_identifier(key_field, "primary key")
        validate_identifier(datetime_field, "datetime field")

        cursor = self._connection.cursor()
        try:
            query = (
                f"SELECT `{key_field}` FROM `{table_name}` "
                f"WHERE `{datetime_field}` >= %s AND `{datetime_field}` < %s"
            )
            cursor.execute(query, (start, end))
            return {row[0] for row in cursor.fetchall()}
        finally:
            cursor.close()
