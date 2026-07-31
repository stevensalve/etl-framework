"""
Validation helpers for CLI arguments and SQL identifiers.

Every table name, column name, and primary key name that ends up inside
a raw SQL string must pass through validate_identifier() first. This is
the framework's main defence against SQL injection via identifiers
(parameterised queries already protect values).
"""

from __future__ import annotations

import re

from utils.exceptions import ValidationError

_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def validate_identifier(name: str, label: str = "identifier") -> str:
    """Validate a table/column/field name before it is interpolated into SQL.

    Only allows letters, digits, and underscores, starting with a letter
    or underscore. Raises ValidationError otherwise.
    """
    if not name or not _IDENTIFIER_PATTERN.match(name):
        raise ValidationError(
            f"Invalid {label}: '{name}'. Only letters, digits, and underscores "
            f"are allowed, and it must not start with a digit."
        )
    return name


def validate_positive_int(value: int, label: str) -> int:
    if value <= 0:
        raise ValidationError(f"{label} must be a positive integer, got {value}.")
    return value


def validate_non_negative_int(value: int, label: str) -> int:
    if value < 0:
        raise ValidationError(f"{label} must be zero or a positive integer, got {value}.")
    return value


def validate_required_string(value: str, label: str) -> str:
    if value is None or str(value).strip() == "":
        raise ValidationError(f"{label} is required and cannot be empty.")
    return value
