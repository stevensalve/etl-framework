"""
Batch processing helpers shared by dump, sync, and validation jobs.

Keeps the "fetch N, then insert in smaller chunks of M" pattern in one
place so every job applies the select_batch_size / insert_batch_size
split the same way.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List

from utils.utils import chunked


def process_rows_in_insert_batches(
    rows: List[Dict[str, Any]],
    insert_batch_size: int,
    insert_function: Callable[[List[Dict[str, Any]]], int],
    logger: logging.Logger,
) -> int:
    """Split `rows` into insert_batch_size chunks and call insert_function
    on each chunk in turn. Returns the total number of rows successfully
    written. Propagates any exception raised by insert_function -- the
    caller decides whether that should abort the whole job.
    """
    total_written = 0
    for batch_number, batch in enumerate(chunked(rows, insert_batch_size), start=1):
        written = insert_function(batch)
        total_written += written
        logger.info(
            f"Insert batch #{batch_number} committed: {written} rows " f"(running total: {total_written})"
        )
    return total_written
