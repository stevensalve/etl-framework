#!/usr/bin/env python3
"""
MongoDB to MySQL: modified-record synchronisation.

Example:
--------
nohup /usr/bin/python3 mongodb_to_mysql_sync.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --modified_field_name modified_time \\
    --time_in_minutes 6 \\
    --select_batch_size 10000 \\
    --insert_batch_size 100 \\
    > /dev/null 2>&1 &

Behaviour:
- --modified_field_name is the MongoDB document field (top-level or
  dotted path) holding the last-modified timestamp.
- Processes ALL documents modified within --time_in_minutes; no --limit.
- Pagination within the window is range-based on `_id` (never skip()):
  each page continues strictly after the last `_id` seen in the
  previous page.
- Writes to MySQL via ON DUPLICATE KEY UPDATE, so overlapping windows
  are safe to re-run.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from config.db_config import get_destination_mysql_config, get_source_mongodb_config
from connectors.mongodb_connector import MongoDBConnector
from connectors.mysql_connector import MySQLConnector
from core.base_job import run_job_with_lock
from core.mongo_mapping import build_simple_mongo_to_mysql_mapping
from core.sync_job import run_sync_job
from utils.date_utils import get_sync_window_start
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mongodb"
DESTINATION_TYPE = "mysql"
OPERATION = "sync"


def main() -> int:
    parser = argparse.ArgumentParser(description="MongoDB to MySQL modified-record sync")
    parser.add_argument("--source_table_name", required=True, help="MongoDB collection name")
    parser.add_argument("--destination_table_name", required=True)
    parser.add_argument("--primary_key", required=True, help="Destination column storing the stringified _id")
    parser.add_argument("--modified_field_name", required=True)
    parser.add_argument("--time_in_minutes", type=int, required=True)
    parser.add_argument("--select_batch_size", type=int, default=10000)
    parser.add_argument("--insert_batch_size", type=int, default=1000)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--log_level", default=None)
    args = parser.parse_args()

    validate_identifier(args.destination_table_name, "destination_table_name")
    validate_identifier(args.primary_key, "primary_key")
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

    source = MongoDBConnector(get_source_mongodb_config(), args.source_table_name, logger)
    destination = MySQLConnector(get_destination_mysql_config(), logger)

    def job_body() -> bool:
        source.connect()
        destination.connect()
        try:
            destination_columns = destination.get_columns(args.destination_table_name)
            mapping = build_simple_mongo_to_mysql_mapping(destination_columns, args.primary_key)

            window_start = get_sync_window_start(args.time_in_minutes)
            logger.info(f"Sync window start: {window_start}")

            def count_modified():
                return _count_modified_since(source, args.modified_field_name, window_start)

            # `last_id_cursor` tracks range-based pagination progress across
            # calls to fetch_page. Mongo pagination never uses skip(), so
            # `offset` (required by the generic sync engine's signature) is
            # only used to drive the outer while-loop bound, not to locate
            # the next page.
            last_id_cursor = {"value": None}

            def fetch_page(offset, limit):
                page = source.fetch_modified_since(
                    args.modified_field_name,
                    window_start,
                    after_id=last_id_cursor["value"],
                    limit=limit,
                )
                if page:
                    last_id_cursor["value"] = str(page[-1]["_id"])
                return page

            def insert_batch(mapped_rows):
                dest_columns = mapping.destination_columns()
                row_tuples = [tuple(row[c] for c in dest_columns) for row in mapped_rows]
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


def _count_modified_since(source: MongoDBConnector, modified_field: str, since: str) -> int:
    # Uses a far-future upper bound since count_in_window expects [start, end).
    return source.count_in_window(modified_field, since, "9999-12-31 23:59:59")


if __name__ == "__main__":
    sys.exit(main())
