#!/usr/bin/env python3
"""
MySQL to MySQL: primary-key based incremental dump.

Example:
--------
nohup /usr/bin/python3 mysql_to_mysql_dump.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --primary_key_value 0 \\
    --limit 100000 \\
    --select_batch_size 10000 \\
    --insert_batch_size 1000 \\
    > /dev/null 2>&1 &

Behaviour:
- --primary_key_value is the key to resume AFTER (exclusive). Use 0 to
  start from the very beginning of an integer-keyed table.
- --limit is the TOTAL number of records to fetch and insert for this
  run, not a per-query cap. The job loops internally in
  --select_batch_size chunks until --limit is reached or the source is
  exhausted.
- If --primary_key_value is omitted, the job resumes from the last saved
  checkpoint, and falls back to the destination's MAX(primary_key) if no
  checkpoint exists yet.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config.db_config import get_destination_mysql_config, get_source_mysql_config
from connectors.mysql_connector import MySQLConnector
from core.base_job import run_job_with_lock
from core.checkpoint_manager import resolve_starting_key
from core.dump_job import run_dump_job
from core.schema_mapper import identity_mapping
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mysql"
DESTINATION_TYPE = "mysql"
OPERATION = "dump"


def main() -> int:
    parser = argparse.ArgumentParser(description="MySQL to MySQL primary-key based dump")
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
    destination = MySQLConnector(get_destination_mysql_config(), logger)

    def job_body() -> bool:
        source.connect()
        destination.connect()
        try:
            columns = source.get_columns(args.source_table_name)
            mapping = identity_mapping(columns)

            cli_key_value = args.primary_key_value
            if cli_key_value is not None:
                try:
                    cli_key_value = int(cli_key_value)
                except ValueError:
                    pass  # keep as string for non-numeric primary keys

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
                row_tuples = [tuple(row[c] for c in dest_columns) for row in mapped_rows]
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
