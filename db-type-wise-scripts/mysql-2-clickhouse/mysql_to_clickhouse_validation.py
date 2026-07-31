#!/usr/bin/env python3
"""
MySQL to ClickHouse: validation and missing-record recovery for one date.

Example:
--------
nohup /usr/bin/python3 mysql_to_clickhouse_validation.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --date 2026-07-31 \\
    --datetime_field created_time \\
    --insert_batch_size 1000 \\
    --source_fetch_batch_size 1000 \\
    > /dev/null 2>&1 &

Behaviour:
- Same hourly-bucket PK-set comparison as the MySQL-to-MySQL validation
  script.
- Recovered rows are converted per ClickHouse column type before
  insert, and stamped with `_dw_time` if the destination table defines
  that column, so recovered rows also carry a version for
  ReplacingMergeTree deduplication.
- Destination-only rows are reported only, never deleted.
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
from core.validation_job import run_validation_job
from utils.date_utils import parse_date_string
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mysql"
DESTINATION_TYPE = "clickhouse"
OPERATION = "validation"


def main() -> int:
    parser = argparse.ArgumentParser(description="MySQL to ClickHouse validation and recovery")
    parser.add_argument("--source_table_name", required=True)
    parser.add_argument("--destination_table_name", required=True)
    parser.add_argument("--primary_key", required=True)
    parser.add_argument("--date", required=True)
    parser.add_argument("--datetime_field", required=True)
    parser.add_argument("--insert_batch_size", type=int, default=1000)
    parser.add_argument("--source_fetch_batch_size", type=int, default=1000)
    parser.add_argument("--mysql_fetch_batch_size", type=int, default=None)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--log_level", default=None)
    args = parser.parse_args()

    validate_identifier(args.source_table_name, "source_table_name")
    validate_identifier(args.destination_table_name, "destination_table_name")
    validate_identifier(args.primary_key, "primary_key")
    validate_identifier(args.datetime_field, "datetime_field")
    validate_positive_int(args.insert_batch_size, "insert_batch_size")
    parse_date_string(args.date)

    fetch_batch_size = args.mysql_fetch_batch_size or args.source_fetch_batch_size
    validate_positive_int(fetch_batch_size, "source_fetch_batch_size/mysql_fetch_batch_size")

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

            def count_source_window(start, end):
                return source.count_records_in_window(args.source_table_name, args.datetime_field, start, end)

            def count_destination_window(start, end):
                return destination.count_records_in_window(
                    args.destination_table_name, args.datetime_field, start, end
                )

            def fetch_source_keys(start, end):
                return source.fetch_keys_in_window(
                    args.source_table_name, args.primary_key, args.datetime_field, start, end
                )

            def fetch_destination_keys(start, end):
                return destination.fetch_keys_in_window(
                    args.destination_table_name, args.primary_key, args.datetime_field, start, end
                )

            def fetch_missing_rows(missing_keys):
                return source.fetch_rows_by_keys(args.source_table_name, args.primary_key, missing_keys)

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

            run_validation_job(
                logger=logger,
                source_type=SOURCE_TYPE,
                destination_type=DESTINATION_TYPE,
                source_table=args.source_table_name,
                destination_table=args.destination_table_name,
                date_str=args.date,
                count_source_window=count_source_window,
                count_destination_window=count_destination_window,
                fetch_source_keys_window=fetch_source_keys,
                fetch_destination_keys_window=fetch_destination_keys,
                fetch_missing_rows=fetch_missing_rows,
                map_row=mapping.apply,
                insert_batch=insert_batch,
                insert_batch_size=args.insert_batch_size,
                use_hour_buckets=True,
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
