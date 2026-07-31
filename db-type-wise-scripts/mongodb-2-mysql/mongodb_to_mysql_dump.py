#!/usr/bin/env python3
"""
MongoDB to MySQL: range-based incremental dump.

Example:
--------
nohup /usr/bin/python3 mongodb_to_mysql_dump.py \\
    --source_table_name student_master \\
    --destination_table_name student_master \\
    --primary_key id \\
    --primary_key_value "" \\
    --limit 100000 \\
    --select_batch_size 10000 \\
    --insert_batch_size 1000 \\
    > /dev/null 2>&1 &

Behaviour:
- --source_table_name is the MongoDB collection name.
- --primary_key is the destination MySQL column that stores the
  document's `_id` (stringified). --primary_key_value, if given, is the
  string _id to resume AFTER; leave empty ("") or omit to start from the
  very beginning of the collection.
- Pagination is range-based on `_id`, never `skip()` -- see
  connectors/mongodb_connector.py.
- The default field mapping is a simple 1:1 match between document
  fields and destination columns of the same name (see
  core/mongo_mapping.py). Nested fields, renames, or arrays require a
  custom mapping -- see docs/examples/mongodb_to_mysql_examples.md.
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
from core.checkpoint_manager import resolve_starting_key
from core.dump_job import run_dump_job
from core.mongo_mapping import build_simple_mongo_to_mysql_mapping
from utils.logger import build_job_log_name, setup_logger
from utils.validators import validate_identifier, validate_positive_int

SOURCE_TYPE = "mongodb"
DESTINATION_TYPE = "mysql"
OPERATION = "dump"


def main() -> int:
    parser = argparse.ArgumentParser(description="MongoDB to MySQL range-based dump")
    parser.add_argument("--source_table_name", required=True, help="MongoDB collection name")
    parser.add_argument("--destination_table_name", required=True)
    parser.add_argument("--primary_key", required=True, help="Destination column storing the stringified _id")
    parser.add_argument("--primary_key_value", required=False, default=None, help="_id to resume after")
    parser.add_argument("--limit", type=int, required=True)
    parser.add_argument("--select_batch_size", type=int, default=10000)
    parser.add_argument("--insert_batch_size", type=int, default=1000)
    parser.add_argument("--dry_run", action="store_true")
    parser.add_argument("--log_level", default=None)
    args = parser.parse_args()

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

    source = MongoDBConnector(get_source_mongodb_config(), args.source_table_name, logger)
    destination = MySQLConnector(get_destination_mysql_config(), logger)

    def job_body() -> bool:
        source.connect()
        destination.connect()
        try:
            destination_columns = destination.get_columns(args.destination_table_name)
            mapping = build_simple_mongo_to_mysql_mapping(destination_columns, args.primary_key)

            cli_key_value = args.primary_key_value or None
            starting_key = resolve_starting_key(job_key, cli_key_value, logger)
            # No destination-MAX fallback for Mongo: ObjectId string order
            # does not correspond to a meaningful MySQL MAX() on a string
            # primary key column, so an unset checkpoint simply means
            # "start from the beginning of the collection".

            def fetch_batch(after_key, limit):
                return source.fetch_batch(after_id=after_key, limit=limit)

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
                get_key_from_row=lambda doc: str(doc["_id"]),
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
