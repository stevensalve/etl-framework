"""
Integration test scaffolding: MySQL to ClickHouse.

Requires TEST_MYSQL_HOST and TEST_CLICKHOUSE_HOST to be set; otherwise
all tests in this file are skipped. Uses examples/sample_mysql_tables.sql
for the source and examples/sample_clickhouse_tables.sql (ReplacingMergeTree
with a `_dw_time` version column) for the destination.
"""

import pytest

from tests.integration.conftest import REQUIRES_CLICKHOUSE, REQUIRES_MYSQL


@REQUIRES_MYSQL
@REQUIRES_CLICKHOUSE
def test_dump_converts_types_correctly():
    """
    Expected flow:
    1. Seed a source MySQL table with rows covering Nullable, Date,
       DateTime, Decimal, Enum, UUID, and boolean-like columns.
    2. Run mysql_to_clickhouse_dump.py.
    3. Assert the ClickHouse rows match the expected converted types
       (see connectors/clickhouse_connector.py convert_value_for_clickhouse).
    """
    pytest.skip("Implement against your own disposable MySQL + ClickHouse test databases.")


@REQUIRES_MYSQL
@REQUIRES_CLICKHOUSE
def test_sync_inserts_new_version_rows():
    """
    Expected flow:
    1. Seed source and destination with identical rows (destination
       table using ReplacingMergeTree with `_dw_time`).
    2. Update a source row's modified_time and a field value.
    3. Run mysql_to_clickhouse_sync.py.
    4. Force a merge (OPTIMIZE TABLE ... FINAL) and assert only the
       latest version of the row remains, with the updated value.
    """
    pytest.skip("Implement against your own disposable MySQL + ClickHouse test databases.")


@REQUIRES_MYSQL
@REQUIRES_CLICKHOUSE
def test_validation_recovers_missing_rows_with_type_conversion():
    pytest.skip("Implement against your own disposable MySQL + ClickHouse test databases.")
