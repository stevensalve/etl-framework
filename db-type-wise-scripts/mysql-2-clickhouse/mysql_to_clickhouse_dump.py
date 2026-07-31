#!/usr/bin/env python3
"""
MySQL to ClickHouse: primary-key based incremental dump.

Example:
--------
nohup /usr/bin/python3 mysql_to_clickhouse_dump.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --primary_key_value 0 \\
    --limit 100000 \\
    --select_batch_size 10000 \\
    --insert_batch_size 1000 \\
    > /dev/null 2>&1 &

Behaviour:
- Same PK-resume and total-limit semantics as the MySQL-to-MySQL dump.
- Values are converted per-column to match the ClickHouse destination's
  actual column types (Nullable handling, Date/DateTime/Decimal/Enum/
  UUID/Bool included) before insert -- see
  connectors/clickhouse_connector.py.
- This does not assume the destination table is distributed or
  replicated; ON CLUSTER table creation is documented only, never
  assumed here.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config.db_config import get_destination_clickhouse_config, get_source_mysql_config
from connectors.clickhouse_connector import ClickHouseConnector, convert_value_for_clickhouse
from connectors.mysql_connector import MySQLConnector
from core.base_job import run_job_with_lock
from core.checkpoint_manager import resolve_starting_key
from core.dump_job import run_dump_job
from core.schema_mapper import identity_mapping
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mysql"
DESTINATION_TYPE = "clickhouse"
OPERATION = "dump"


def main() -> int:
    parser = argparse.ArgumentParser(description="MySQL to ClickHouse primary-key based dump")
    parser.add_argument("--source_table_name", required=True)
    parser.add_argument("--destination_table_name", required=True)
    parser.add_argument("--primary_key", required=True)
    parser.add_argument("--primary_key_value", required=False, default=None)
    parser.add_argument("--limit", type=int, required=True)
    parser.add_argument("--select_batch_size", type=int, default=10000)
    parser.add_argument("--insert_batch_size", type=int, default=1000)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--log_level", default=None)
    args = parser.parse_args()

    validate_identifier(args.source_table_name, "source_table_name")
    validate_identifier(args.destination_table_name, "destination_table_name")
    validate_identifier(args.primary_key, "primary_key")
    validate_positive_int(args.limit, "limit")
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

            cli_key_value = args.primary_key_value
            if cli_key_value is not None:
                try:
                    cli_key_value = int(cli_key_value)
                except ValueError:
                    pass

            starting_key = resolve_starting_key(job_key, cli_key_value, logger)
            if starting_key is None:
                starting_key = destination.get_last_checkpoint_key(
                    args.destination_table_name, args.primary_key
                )
                logger.info(f"No checkpoint found. Using destination MAX(key): {starting_key}")

            def fetch_batch(after_key, limit):
                return source.fetch_batch(args.source_table_name, args.primary_key, after_key, limit, columns)

            def insert_batch(mapped_rows):
                dest_columns = mapping.destination_columns()
                row_tuples = []
                for row in mapped_rows:
                    row_tuples.append(
                        tuple(convert_value_for_clickhouse(row[c], clickhouse_types[c]) for c in dest_columns)
                    )
                return destination.insert_batch(args.destination_table_name, dest_columns, row_tuples)

            run_dump_job(
                logger=logger,
                source_type=SOURCE_TYPE,
                destination_type=DESTINATION_TYPE,
                source_table=args.source_table_name,
                destination_table=args.destination_table_name,
                fetch_batch=fetch_batch,
                get_key_from_row=lambda row: row[args.primary_key],
                map_row=mapping.apply,
                insert_batch=insert_batch,
                starting_key=starting_key,
                total_limit=args.limit,
                select_batch_size=args.select_batch_size,
                insert_batch_size=args.insert_batch_size,
                checkpoint_job_key=job_key,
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
