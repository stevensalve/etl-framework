"""
Retry helper for transient failures only.

Do NOT use this to retry invalid credentials, bad table names, invalid
CLI arguments, or permanent schema mismatches -- those will fail the
same way every time and retrying just wastes time and hides the real
error. Wrap only operations known to fail transiently: opening a
connection, a single network call, a single batch insert.
"""

from __future__ import annotations

import functools
import logging
import time
from typing import Callable, Tuple, Type, TypeVar

from config.settings import settings

T = TypeVar("T")


def retry_on_exception(
    exceptions: Tuple[Type[BaseException], ...],
    max_retries: int | None = None,
    delay_seconds: int | None = None,
    backoff_multiplier: float = 2.0,
    logger: logging.Logger | None = None,
) -> Callable:
    """Decorator factory that retries a function on specific exceptions.

    Parameters
    ----------
    exceptions:
        Tuple of exception classes considered transient/retryable.
        Any other exception propagates immediately without retrying.
    max_retries:
        Number of retry attempts after the first failure. Defaults to
        settings.default_max_retries.
    delay_seconds:
        Initial delay before the first retry. Defaults to
        settings.default_retry_delay_seconds.
    backoff_multiplier:
        Delay is multiplied by this factor after each failed attempt.
    logger:
        Logger used to record retry attempts. If None, retries happen
        silently (still functionally correct, just not logged).
    """

    resolved_max_retries = settings.default_max_retries if max_retries is None else max_retries
    resolved_delay = settings.default_retry_delay_seconds if delay_seconds is None else delay_seconds

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            attempt = 0
            current_delay = resolved_delay

            while True:
                try:
                    return func(*args, **kwargs)
                except exceptions as error:
                    attempt += 1
                    if attempt > resolved_max_retries:
                        if logger:
                            logger.error(
                                f"Retry limit reached for {func.__name__} "
                                f"after {attempt - 1} retries. Last error: {error}"
                            )
                        raise

                    if logger:
                        logger.warning(
                            f"Retry attempt {attempt}/{resolved_max_retries} for "
                            f"{func.__name__} after error: {error}. "
                            f"Waiting {current_delay}s before retrying."
                        )

                    time.sleep(current_delay)
                    current_delay *= backoff_multiplier

        return wrapper

    return decorator
