"""
Database connection configuration builders.

Connectors ask this module for a plain dict of connection parameters.
This is the only layer between config.settings and the connectors package,
so adding a new environment (staging, prod) never requires touching
connector code -- only .env values change.
"""

from __future__ import annotations

from config.settings import settings


def get_source_mysql_config() -> dict:
    """Connection kwargs for the source MySQL database."""
    return {
        "host": settings.source_mysql_host,
        "port": settings.source_mysql_port,
        "user": settings.source_mysql_user,
        "password": settings.source_mysql_password,
        "database": settings.source_mysql_database,
        "charset": settings.source_mysql_charset,
        "connection_timeout": settings.source_mysql_connect_timeout,
    }


def get_destination_mysql_config() -> dict:
    """Connection kwargs for the destination MySQL database."""
    return {
        "host": settings.destination_mysql_host,
        "port": settings.destination_mysql_port,
        "user": settings.destination_mysql_user,
        "password": settings.destination_mysql_password,
        "database": settings.destination_mysql_database,
        "charset": settings.destination_mysql_charset,
        "connection_timeout": settings.destination_mysql_connect_timeout,
    }


def get_source_mongodb_config() -> dict:
    """Connection kwargs for the source MongoDB database."""
    return {
        "uri": settings.source_mongodb_uri,
        "database": settings.source_mongodb_database,
        "connect_timeout_ms": settings.source_mongodb_connect_timeout_ms,
    }


def get_destination_clickhouse_config() -> dict:
    """Connection kwargs for the destination ClickHouse database."""
    return {
        "host": settings.destination_clickhouse_host,
        "port": settings.destination_clickhouse_port,
        "username": settings.destination_clickhouse_username,
        "password": settings.destination_clickhouse_password,
        "database": settings.destination_clickhouse_database,
        "secure": settings.destination_clickhouse_secure,
        "connect_timeout": settings.destination_clickhouse_connect_timeout,
    }
