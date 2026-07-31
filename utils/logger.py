"""
Logging setup.

Creates one log file per job execution inside a date-wise folder:

    logs/
    └── 31-Jul-2026/
        └── <job_name>_<timestamp>.log

Logs go to both the file and the console. `nohup ... > /dev/null 2>&1 &`
in the shell examples only redirects console output -- the file handler
keeps writing regardless.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

from config.settings import settings

# Keep up to 5 rotated files of 20MB each per job-name/date combination.
# This is a simple, documented retention approach rather than a fully
# automated log-shipping / cleanup pipeline, which is out of scope for
# the MVP (see docs/03_Operations_Runbook.md for manual cleanup guidance).
_MAX_BYTES = 20 * 1024 * 1024
_BACKUP_COUNT = 5


def _date_folder() -> str:
    return datetime.now().strftime("%d-%b-%Y")


def setup_logger(job_name: str, log_level: str | None = None) -> logging.Logger:
    """Create (or return) a logger that writes to a date-wise log file.

    Parameters
    ----------
    job_name:
        A descriptive, unique-enough name for this run, typically built as
        ``<source_type>_to_<destination_type>_<operation>_<source_table>_to_<destination_table>``.
        The timestamp is appended automatically so re-runs don't overwrite
        each other's logs.
    log_level:
        Overrides the configured LOG_LEVEL for this logger only.

    Returns
    -------
    logging.Logger
        A logger already configured with a file handler and a console
        handler. Safe to call more than once with the same job_name in a
        single process -- handlers are not duplicated.
    """

    level_name = (log_level or settings.log_level or "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    date_folder = os.path.join(settings.log_base_path, _date_folder())
    os.makedirs(date_folder, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file_path = os.path.join(date_folder, f"{job_name}_{timestamp}.log")

    logger = logging.getLogger(f"{job_name}_{timestamp}")
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        # Already configured (e.g. called twice in the same process).
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(log_file_path, maxBytes=_MAX_BYTES, backupCount=_BACKUP_COUNT)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    logger.info(f"Log file initialised at: {log_file_path}")

    return logger


def build_job_log_name(
    source_type: str,
    destination_type: str,
    operation: str,
    source_table: str,
    destination_table: str,
) -> str:
    """Build a consistent, self-describing log/lock name fragment.

    Example: mysql_to_clickhouse_sync_student_master_to_student_master
    """
    return f"{source_type}_to_{destination_type}_{operation}_" f"{source_table}_to_{destination_table}"
