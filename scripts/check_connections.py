#!/usr/bin/env python3
"""
Attempt to connect to each configured database and report success/failure.

Usage:
    python3 scripts/check_connections.py --target mysql_source
    python3 scripts/check_connections.py --target all
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config.db_config import (
    get_destination_clickhouse_config,
    get_destination_mysql_config,
    get_source_mongodb_config,
    get_source_mysql_config,
)
from connectors.clickhouse_connector import ClickHouseConnector
from connectors.mongodb_connector import MongoDBConnector
from connectors.mysql_connector import MySQLConnector

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("check_connections")


def check_mysql_source() -> bool:
    connector = MySQLConnector(get_source_mysql_config(), logger)
    try:
        connector.connect()
        return True
    except Exception as error:
        logger.error(f"MySQL source connection failed: {error}")
        return False
    finally:
        connector.close()


def check_mysql_destination() -> bool:
    connector = MySQLConnector(get_destination_mysql_config(), logger)
    try:
        connector.connect()
        return True
    except Exception as error:
        logger.error(f"MySQL destination connection failed: {error}")
        return False
    finally:
        connector.close()


def check_mongodb_source() -> bool:
    config = get_source_mongodb_config()
    connector = MongoDBConnector(config, collection_name="_connection_check", logger=logger)
    try:
        connector.connect()
        return True
    except Exception as error:
        logger.error(f"MongoDB source connection failed: {error}")
        return False
    finally:
        connector.close()


def check_clickhouse_destination() -> bool:
    connector = ClickHouseConnector(get_destination_clickhouse_config(), logger)
    try:
        connector.connect()
        return True
    except Exception as error:
        logger.error(f"ClickHouse destination connection failed: {error}")
        return False
    finally:
        connector.close()


CHECKS = {
    "mysql_source": check_mysql_source,
    "mysql_destination": check_mysql_destination,
    "mongodb_source": check_mongodb_source,
    "clickhouse_destination": check_clickhouse_destination,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check connectivity to configured databases")
    parser.add_argument("--target", choices=list(CHECKS.keys()) + ["all"], default="all")
    args = parser.parse_args()

    targets = CHECKS.keys() if args.target == "all" else [args.target]

    all_ok = True
    for name in targets:
        logger.info(f"Checking {name}...")
        ok = CHECKS[name]()
        all_ok = all_ok and ok
        logger.info(f"{name}: {'OK' if ok else 'FAILED'}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
