"""
Structured result-summary object.

Every job (dump, sync, validation) builds one of these and logs it at the
end of the run, so operators always see the same shape of final report
regardless of which migration pair or operation ran.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional


@dataclass
class ResultSummary:
    operation: str
    source_type: str
    destination_type: str
    source_table: str
    destination_table: str
    started_at: str
    finished_at: str = ""
    elapsed_seconds: float = 0.0
    status: str = "unknown"

    total_fetched: int = 0
    total_inserted: int = 0
    total_updated: int = 0
    total_skipped: int = 0
    total_failed: int = 0

    source_count: Optional[int] = None
    destination_count: Optional[int] = None
    missing_in_destination: Optional[int] = None
    destination_only: Optional[int] = None
    recovered_count: Optional[int] = None

    error_message: Optional[str] = None

    def log(self, logger: logging.Logger) -> None:
        logger.info("---------------- FINAL EXECUTION SUMMARY ----------------")
        logger.info(f"Operation           : {self.operation}")
        logger.info(f"Source -> Destination: {self.source_type} -> {self.destination_type}")
        logger.info(f"Table               : {self.source_table} -> {self.destination_table}")
        logger.info(f"Started             : {self.started_at}")
        logger.info(f"Finished            : {self.finished_at}")
        logger.info(f"Elapsed seconds     : {self.elapsed_seconds:.2f}")
        logger.info(f"Status              : {self.status}")
        logger.info(f"Total fetched       : {self.total_fetched}")
        logger.info(f"Total inserted      : {self.total_inserted}")
        logger.info(f"Total updated       : {self.total_updated}")
        logger.info(f"Total skipped       : {self.total_skipped}")
        logger.info(f"Total failed        : {self.total_failed}")
        if self.source_count is not None:
            logger.info(f"Source count        : {self.source_count}")
        if self.destination_count is not None:
            logger.info(f"Destination count   : {self.destination_count}")
        if self.missing_in_destination is not None:
            logger.info(f"Missing in destination: {self.missing_in_destination}")
        if self.destination_only is not None:
            logger.info(f"Destination-only records: {self.destination_only}")
        if self.recovered_count is not None:
            logger.info(f"Recovered records   : {self.recovered_count}")
        if self.error_message:
            logger.info(f"Error               : {self.error_message}")
        logger.info("-----------------------------------------------------------")
