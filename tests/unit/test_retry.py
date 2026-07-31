import pytest

from utils.retry import retry_on_exception


class TransientError(Exception):
    pass


class PermanentError(Exception):
    pass


def test_retry_succeeds_after_transient_failures(logger):
    attempts = {"count": 0}

    @retry_on_exception((TransientError,), max_retries=3, delay_seconds=0, logger=logger)
    def flaky():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise TransientError("temporary")
        return "success"

    assert flaky() == "success"
    assert attempts["count"] == 3


def test_retry_gives_up_after_max_retries(logger):
    attempts = {"count": 0}

    @retry_on_exception((TransientError,), max_retries=2, delay_seconds=0, logger=logger)
    def always_fails():
        attempts["count"] += 1
        raise TransientError("always fails")

    with pytest.raises(TransientError):
        always_fails()

    assert attempts["count"] == 3  # 1 initial attempt + 2 retries


def test_retry_does_not_catch_unlisted_exceptions(logger):
    @retry_on_exception((TransientError,), max_retries=3, delay_seconds=0, logger=logger)
    def raises_permanent():
        raise PermanentError("do not retry this")

    with pytest.raises(PermanentError):
        raises_permanent()
