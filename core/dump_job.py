"""
Generic incremental dump engine.

This module has no MySQL/MongoDB/ClickHouse-specific code in it. Entry
scripts under db-type-wise-scripts/ wire up the concrete connectors and
pass simple callables in, which keeps this engine reusable across every
source/destination combination.

--limit semantics (confirmed): total number of records to fetch AND
insert for the whole job, not a per-query cap. This function loops
internally in select_batch_size-sized fetches until either --limit is
reached or the source is exhausted, never loading more than one batch
into memory at a time.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from core.batch_processor import process_rows_in_insert_batches
from core.checkpoint_manager import Checkpoint, save_checkpoint
from core.result_summary import ResultSummary


def run_dump_job(
    logger: logging.Logger,
    source_type: str,
    destination_type: str,
    source_table: str,
    destination_table: str,
    fetch_batch: Callable[[Optional[Any], int], List[Dict[str, Any]]],
    get_key_from_row: Callable[[Dict[str, Any]], Any],
    map_row: Callable[[Dict[str, Any]], Dict[str, Any]],
    insert_batch: Callable[[List[Dict[str, Any]]], int],
    starting_key: Optional[Any],
    total_limit: int,
    select_batch_size: int,
    insert_batch_size: int,
    checkpoint_job_key: str,
    dry_run: bool = False,
) -> ResultSummary:
    """Run a full incremental dump and return a ResultSummary.

    Parameters
    ----------
    fetch_batch:
        Callable(after_key, limit) -> list of raw source row dicts,
        ordered ascending by the primary key. `after_key` is None on the
        very first call if starting_key is None.
    get_key_from_row:
        Extracts the primary-key value from one raw source row, used to
        advance the checkpoint and the pagination cursor.
    map_row:
        Applies field mapping (core.schema_mapper.FieldMapping.apply) to
        turn one raw source row into a destination-shaped dict.
    insert_batch:
        Callable(list_of_mapped_rows) -> number of rows written. Should
        raise BatchInsertError on failure; this function does not catch
        that -- it propagates so the job is marked failed.
    """
    started_at = datetime.now()
    summary = ResultSummary(
        operation="dump",
        source_type=source_type,
        destination_type=destination_type,
        source_table=source_table,
        destination_table=destination_table,
        started_at=started_at.isoformat(),
    )

    current_key = starting_key
    total_fetched = 0
    total_inserted = 0
    batch_number = 0
    start_time = time.time()

    try:
        while total_fetched < total_limit:
            remaining = total_limit - total_fetched
            batch_limit = min(select_batch_size, remaining)

            batch_number += 1
            logger.info(
                f"Batch #{batch_number} extraction started. " f"after_key={current_key}, limit={batch_limit}"
            )
            rows = fetch_batch(current_key, batch_limit)
            logger.info(f"Batch #{batch_number} extraction completed. rows={len(rows)}")

            if not rows:
                logger.info("No more source rows available. Ending dump loop.")
                break

            total_fetched += len(rows)
            mapped_rows = [map_row(row) for row in rows]

            if dry_run:
                logger.info(
                    f"[DRY_RUN] Would insert {len(mapped_rows)} rows into "
                    f"'{destination_table}'. No data written."
                )
            else:
                written = process_rows_in_insert_batches(mapped_rows, insert_batch_size, insert_batch, logger)
                total_inserted += written

            current_key = get_key_from_row(rows[-1])

            if not dry_run:
                save_checkpoint(
                    Checkpoint(
                        job_key=checkpoint_job_key,
                        last_processed_key=current_key,
                        last_successful_batch_number=batch_number,
                        last_successful_timestamp=time.time(),
                        source_table=source_table,
                        destination_table=destination_table,
                        status="in_progress",
                    ),
                    logger,
                )

            if len(rows) < batch_limit:
                logger.info("Source exhausted before reaching the configured limit.")
                break

        summary.status = "success"

    except Exception as error:
        logger.error(f"Dump job failed: {error}")
        summary.status = "failed"
        summary.error_message = str(error)
        raise

    finally:
        summary.total_fetched = total_fetched
        summary.total_inserted = total_inserted
        summary.finished_at = datetime.now().isoformat()
        summary.elapsed_seconds = time.time() - start_time
        summary.log(logger)

    return summary
