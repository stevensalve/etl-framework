"""
File-based lock manager to prevent duplicate concurrent job execution.

One lock file per unique (source_type, destination_type, operation,
source_table, destination_table) combination, so unrelated migrations
never block each other.

The lock file stores the PID and start time of the process holding it.
A lock is only ever treated as "stale" if the recorded PID no longer
corresponds to a running process -- age alone is not a sufficient reason
to remove a lock, since a legitimately long-running job must not be
killed by another instance starting up.
"""

from __future__ import annotations

import fcntl
import logging
import os
import time
from dataclasses import dataclass

from config.settings import settings


@dataclass
class LockHandle:
    file_handle: object
    lock_path: str


def _process_is_running(pid: int) -> bool:
    """Best-effort check for whether a PID is still an active process."""
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
    except Exception:
        # If we can't determine process state reliably, err on the side
        # of caution and treat it as still running so we don't steal an
        # active lock.
        return True


def acquire_lock(lock_name: str, logger: logging.Logger) -> tuple[LockHandle | None, bool]:
    """Attempt to acquire a non-blocking exclusive lock.

    Returns (LockHandle, True) on success, or (None, False) if another
    instance already holds the lock.
    """
    lock_dir = settings.lock_base_path
    os.makedirs(lock_dir, exist_ok=True)
    lock_path = os.path.join(lock_dir, f"{lock_name}.lock")

    file_handle = open(lock_path, "a+")

    try:
        fcntl.flock(file_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        # Lock is currently held. Check whether the owning process is
        # actually still alive before giving up, to surface a clear
        # message about stale locks in logs (we do not force-remove it;
        # only the owning process removes its own lock on exit).
        file_handle.seek(0)
        contents = file_handle.read().strip()
        file_handle.close()

        owner_pid = None
        if contents:
            try:
                owner_pid = int(contents.split("|")[0])
            except (ValueError, IndexError):
                owner_pid = None

        if owner_pid and not _process_is_running(owner_pid):
            logger.warning(
                f"Lock file {lock_path} references PID {owner_pid}, which is "
                f"no longer running. The lock appears stale, but this "
                f"framework does not auto-remove locks -- remove the file "
                f"manually after confirming no job is actually running."
            )
        else:
            logger.warning(
                f"Another instance is already running for this job "
                f"(lock: {lock_path}, pid={owner_pid}). Exiting."
            )
        return None, False

    file_handle.seek(0)
    file_handle.truncate()
    file_handle.write(f"{os.getpid()}|{time.time()}")
    file_handle.flush()

    logger.info(f"Lock acquired: {lock_path} (pid={os.getpid()})")
    return LockHandle(file_handle=file_handle, lock_path=lock_path), True


def release_lock(lock_handle: LockHandle | None, logger: logging.Logger) -> None:
    """Release a previously acquired lock. Safe to call with None."""
    if lock_handle is None:
        return
    try:
        fcntl.flock(lock_handle.file_handle.fileno(), fcntl.LOCK_UN)
        lock_handle.file_handle.close()
        logger.info(f"Lock released: {lock_handle.lock_path}")
    except Exception as error:
        # Releasing a lock should never crash the job on the way out.
        logger.warning(f"Error releasing lock {lock_handle.lock_path}: {error}")
