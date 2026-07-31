"""
Central configuration loader.

This module is the ONLY place in the framework that is allowed to call
os.getenv(). Every other module (connectors, core, db-type-wise-scripts)
must obtain configuration values through the `settings` object exported
from this file.

Design goals:
- Fail fast with a clear error message when a required variable is missing.
- Never print or log secret values (passwords, connection strings).
- Convert numeric / boolean environment variables safely.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from utils.exceptions import ConfigurationError

# Load .env once, as early as possible. Real environment variables (e.g. set
# by the shell or a process manager) always take precedence over .env values.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(dotenv_path=_PROJECT_ROOT / ".env", override=False)

# Fields that must never be logged or printed, even in debug output.
SECRET_FIELD_NAMES = {
    "source_mysql_password",
    "destination_mysql_password",
    "source_mongodb_uri",
    "destination_clickhouse_password",
}


def _get_env(name: str, default: Optional[str] = None, required: bool = False) -> Optional[str]:
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise ConfigurationError(
            f"Missing required environment variable: {name}. "
            f"Set it in your .env file or shell environment."
        )
    return value


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"Environment variable {name}='{raw}' is not a valid integer.") from exc


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Typed, validated application configuration.

    Instantiated once as the module-level `settings` object below.
    """

    app_env: str
    log_base_path: str
    lock_base_path: str
    log_level: str

    source_mysql_host: str
    source_mysql_port: int
    source_mysql_user: str
    source_mysql_password: str
    source_mysql_database: str
    source_mysql_charset: str
    source_mysql_connect_timeout: int

    destination_mysql_host: str
    destination_mysql_port: int
    destination_mysql_user: str
    destination_mysql_password: str
    destination_mysql_database: str
    destination_mysql_charset: str
    destination_mysql_connect_timeout: int

    source_mongodb_uri: str
    source_mongodb_database: str
    source_mongodb_connect_timeout_ms: int

    destination_clickhouse_host: str
    destination_clickhouse_port: int
    destination_clickhouse_username: str
    destination_clickhouse_password: str
    destination_clickhouse_database: str
    destination_clickhouse_secure: bool
    destination_clickhouse_connect_timeout: int

    default_select_batch_size: int
    default_insert_batch_size: int
    default_sync_minutes: int
    default_max_retries: int
    default_retry_delay_seconds: int
    default_job_timeout_seconds: int

    def masked_summary(self) -> dict:
        """Return a dict safe to log: secrets replaced with a fixed mask."""
        result = {}
        for key, value in self.__dict__.items():
            if key in SECRET_FIELD_NAMES:
                result[key] = "***MASKED***"
            else:
                result[key] = value
        return result


def load_settings() -> Settings:
    """Build a Settings instance from environment variables.

    Only the variables actually required for the operation being run need
    to be valid in a given environment; connectors validate their own
    required subset when they connect. This loader is intentionally
    permissive at import time, using empty-string defaults for values
    that may not be relevant to every job (e.g. a MySQL-only job does not
    need MongoDB configured). Connectors raise ConfigurationError if a
    value they actually need is missing.
    """

    return Settings(
        app_env=_get_env("APP_ENV", default="development"),
        log_base_path=_get_env("LOG_BASE_PATH", default=str(_PROJECT_ROOT / "logs")),
        lock_base_path=_get_env("LOCK_BASE_PATH", default="/tmp"),
        log_level=_get_env("LOG_LEVEL", default="INFO"),
        source_mysql_host=_get_env("SOURCE_MYSQL_HOST", default=""),
        source_mysql_port=_get_int("SOURCE_MYSQL_PORT", default=3306),
        source_mysql_user=_get_env("SOURCE_MYSQL_USER", default=""),
        source_mysql_password=_get_env("SOURCE_MYSQL_PASSWORD", default=""),
        source_mysql_database=_get_env("SOURCE_MYSQL_DATABASE", default=""),
        source_mysql_charset=_get_env("SOURCE_MYSQL_CHARSET", default="utf8mb4"),
        source_mysql_connect_timeout=_get_int("SOURCE_MYSQL_CONNECT_TIMEOUT", default=10),
        destination_mysql_host=_get_env("DESTINATION_MYSQL_HOST", default=""),
        destination_mysql_port=_get_int("DESTINATION_MYSQL_PORT", default=3306),
        destination_mysql_user=_get_env("DESTINATION_MYSQL_USER", default=""),
        destination_mysql_password=_get_env("DESTINATION_MYSQL_PASSWORD", default=""),
        destination_mysql_database=_get_env("DESTINATION_MYSQL_DATABASE", default=""),
        destination_mysql_charset=_get_env("DESTINATION_MYSQL_CHARSET", default="utf8mb4"),
        destination_mysql_connect_timeout=_get_int("DESTINATION_MYSQL_CONNECT_TIMEOUT", default=10),
        source_mongodb_uri=_get_env("SOURCE_MONGODB_URI", default=""),
        source_mongodb_database=_get_env("SOURCE_MONGODB_DATABASE", default=""),
        source_mongodb_connect_timeout_ms=_get_int("SOURCE_MONGODB_CONNECT_TIMEOUT_MS", default=10000),
        destination_clickhouse_host=_get_env("DESTINATION_CLICKHOUSE_HOST", default=""),
        destination_clickhouse_port=_get_int("DESTINATION_CLICKHOUSE_PORT", default=8123),
        destination_clickhouse_username=_get_env("DESTINATION_CLICKHOUSE_USERNAME", default="default"),
        destination_clickhouse_password=_get_env("DESTINATION_CLICKHOUSE_PASSWORD", default=""),
        destination_clickhouse_database=_get_env("DESTINATION_CLICKHOUSE_DATABASE", default=""),
        destination_clickhouse_secure=_get_bool("DESTINATION_CLICKHOUSE_SECURE", default=False),
        destination_clickhouse_connect_timeout=_get_int("DESTINATION_CLICKHOUSE_CONNECT_TIMEOUT", default=10),
        default_select_batch_size=_get_int("DEFAULT_SELECT_BATCH_SIZE", default=10000),
        default_insert_batch_size=_get_int("DEFAULT_INSERT_BATCH_SIZE", default=1000),
        default_sync_minutes=_get_int("DEFAULT_SYNC_MINUTES", default=60),
        default_max_retries=_get_int("DEFAULT_MAX_RETRIES", default=3),
        default_retry_delay_seconds=_get_int("DEFAULT_RETRY_DELAY_SECONDS", default=5),
        default_job_timeout_seconds=_get_int("DEFAULT_JOB_TIMEOUT_SECONDS", default=3600),
    )


# Singleton used across the whole framework.
settings = load_settings()
