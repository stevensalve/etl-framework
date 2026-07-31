"""
Central exception hierarchy for the ETL framework.

Grouping exceptions this way lets job orchestration code decide, in one
place, which errors are retryable (see utils.retry) and which must abort
the run immediately.
"""


class EtlFrameworkError(Exception):
    """Base class for all framework-raised exceptions."""


class ConfigurationError(EtlFrameworkError):
    """Raised when required configuration is missing or invalid.

    Never retryable -- fix the configuration and re-run.
    """


class ConnectionError(EtlFrameworkError):
    """Raised when a database connection attempt fails.

    Potentially retryable (network blips, temporary unavailability).
    """


class ValidationError(EtlFrameworkError):
    """Raised when CLI arguments or data fail validation.

    Never retryable -- the input itself is invalid.
    """


class DataConversionError(EtlFrameworkError):
    """Raised when a source value cannot be safely converted for the
    destination database (e.g. an unsupported ClickHouse type mapping).

    Never retryable without a configuration change.
    """


class BatchInsertError(EtlFrameworkError):
    """Raised when a batch write to the destination fails.

    Potentially retryable depending on the underlying cause; the job
    layer decides based on the wrapped original exception.
    """


class CheckpointError(EtlFrameworkError):
    """Raised when reading or writing a checkpoint file fails."""


class LockError(EtlFrameworkError):
    """Raised when a job lock cannot be acquired or released safely."""


class UnsupportedCombinationError(EtlFrameworkError):
    """Raised when a source/destination database combination is not
    implemented by any connector.
    """


class UnsupportedDataTypeError(EtlFrameworkError):
    """Raised when a value's type has no configured conversion rule for
    the destination database.
    """


class ReconciliationError(EtlFrameworkError):
    """Raised when validation/reconciliation cannot complete safely
    (e.g. the destination could not be re-queried after recovery).
    """
