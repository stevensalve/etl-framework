#!/usr/bin/env python3
"""
MySQL to ClickHouse: sync of modified records using versioned INSERT.

ClickHouse has no ALTER-based row UPDATE suitable for high-frequency
sync. Instead this script re-inserts a new version of each changed row,
stamped with a `_dw_time` column. The destination table must use
`ReplacingMergeTree` (or an equivalent versioned engine) so that the
newest `_dw_time` value wins once background merges run; readers who
need the guaranteed-latest row before merges complete should query with
`FINAL` or an argMax(...)-based query -- see
docs/03_Operations_Runbook.md.

Example:
--------
nohup /usr/bin/python3 mysql_to_clickhouse_sync.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --modified_field_name modified_time \\
    --time_in_minutes 240 \\
    --select_batch_size 10000 \\
    --insert_batch_size 1000 \\
    > /dev/null 2>&1 &

Behaviour:
- Processes ALL source records modified within --time_in_minutes.
  There is no --limit for sync.
- If the destination table does not define a `_dw_time` column, rows
  are inserted without a version column -- deduplication then depends
  entirely on whatever engine/ordering key the table already uses.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config.db_config import get_destination_clickhouse_config, get_source_mysql_config
from connectors.clickhouse_connector import (
    VERSION_COLUMN_NAME,
    ClickHouseConnector,
    convert_value_for_clickhouse,
)
from connectors.mysql_connector import MySQLConnector
from core.base_job import run_job_with_lock
from core.schema_mapper import identity_mapping
from core.sync_job import run_sync_job
from utils.date_utils import get_sync_window_start
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mysql"
DESTINATION_TYPE = "clickhouse"
OPERATION = "sync"


def main() -> int:
    parser = argparse.ArgumentParser(description="MySQL to ClickHouse versioned-insert sync")
    parser.add_argument("--source_table_name", required=True)
    parser.add_argument("--destination_table_name", required=True)
    parser.add_argument("--primary_key", required=True)
    parser.add_argument("--modified_field_name", required=True)
    parser.add_argument("--time_in_minutes", type=int, required=True)
    parser.add_argument("--select_batch_size", type=int, default=10000)
    parser.add_argument("--insert_batch_size", type=int, default=1000)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--log_level", default=None)
    args = parser.parse_args()

    validate_identifier(args.source_table_name, "source_table_name")
    validate_identifier(args.destination_table_name, "destination_table_name")
    validate_identifier(args.primary_key, "primary_key")
    validate_identifier(args.modified_field_name, "modified_field_name")
    validate_positive_int(args.time_in_minutes, "time_in_minutes")
    validate_positive_int(args.select_batch_size, "select_batch_size")
    validate_positive_int(args.insert_batch_size, "insert_batch_size")

    job_key = build_job_log_name(
        SOURCE_TYPE,
        DESTINATION_TYPE,
        OPERATION,
        args.source_table_name,
        args.destination_table_name,
    )
    logger = setup_logger(job_key, log_level=args.log_level)
    logger.info("========================================================================")
    logger.info(
        f"[{SOURCE_TYPE}->{DESTINATION_TYPE}] [{OPERATION}] "
        f"[{args.source_table_name}->{args.destination_table_name}] Job started."
    )
    logger.info(f"CLI parameters: {vars(args)}")

    source = MySQLConnector(get_source_mysql_config(), logger)
    destination = ClickHouseConnector(get_destination_clickhouse_config(), logger)

    def job_body() -> bool:
        source.connect()
        destination.connect()
        try:
            columns = source.get_columns(args.source_table_name)
            mapping = identity_mapping(columns)
            clickhouse_types = destination.get_column_type_map(args.destination_table_name)
            has_version_column = VERSION_COLUMN_NAME in clickhouse_types

            if has_version_column:
                logger.info(
                    f"Destination table defines '{VERSION_COLUMN_NAME}'. "
                    f"Each synced row will be stamped with the current time "
                    f"as its version."
                )
            else:
                logger.warning(
                    f"Destination table has no '{VERSION_COLUMN_NAME}' column. "
                    f"Rows will be re-inserted without an explicit version "
                    f"marker -- confirm the table's engine/ordering key "
                    f"handles deduplication as expected."
                )

            window_start = get_sync_window_start(args.time_in_minutes)
            logger.info(f"Sync window start: {window_start}")

            def count_modified():
                return source.count_rows_modified_since(
                    args.source_table_name, args.modified_field_name, window_start
                )

            def fetch_page(offset, limit):
                return source.fetch_rows_modified_since(
                    args.source_table_name,
                    args.modified_field_name,
                    window_start,
                    offset,
                    limit,
                    args.primary_key,
                    columns,
                )

            def insert_batch(mapped_rows):
                dest_columns = list(mapping.destination_columns())
                if has_version_column:
                    dest_columns.append(VERSION_COLUMN_NAME)

                row_tuples = []
                for row in mapped_rows:
                    values = [
                        convert_value_for_clickhouse(row[c], clickhouse_types[c])
                        for c in mapping.destination_columns()
                    ]
                    if has_version_column:
                        values.append(datetime.now())
                    row_tuples.append(tuple(values))

                return destination.insert_batch(args.destination_table_name, dest_columns, row_tuples)

            run_sync_job(
                logger=logger,
                source_type=SOURCE_TYPE,
                destination_type=DESTINATION_TYPE,
                source_table=args.source_table_name,
                destination_table=args.destination_table_name,
                count_modified=count_modified,
                fetch_page=fetch_page,
                map_row=mapping.apply,
                insert_batch=insert_batch,
                select_batch_size=args.select_batch_size,
                insert_batch_size=args.insert_batch_size,
                dry_run=args.dry_run,
            )
            return True
        finally:
            source.close()
            destination.close()

    exit_code = run_job_with_lock(job_key, logger, job_body)
    logger.info("========================================================================")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
