import pytest

from utils.exceptions import ValidationError
from utils.validators import (
    validate_identifier,
    validate_non_negative_int,
    validate_positive_int,
    validate_required_string,
)


def test_validate_identifier_accepts_valid_names():
    assert validate_identifier("student_master") == "student_master"
    assert validate_identifier("_internal") == "_internal"
    assert validate_identifier("col1") == "col1"


@pytest.mark.parametrize(
    "bad_name",
    ["1abc", "table;drop", "table name", "table-name", "", None],
)
def test_validate_identifier_rejects_invalid_names(bad_name):
    with pytest.raises(ValidationError):
        validate_identifier(bad_name)


def test_validate_positive_int():
    assert validate_positive_int(5, "limit") == 5
    with pytest.raises(ValidationError):
        validate_positive_int(0, "limit")
    with pytest.raises(ValidationError):
        validate_positive_int(-1, "limit")


def test_validate_non_negative_int():
    assert validate_non_negative_int(0, "offset") == 0
    assert validate_non_negative_int(5, "offset") == 5
    with pytest.raises(ValidationError):
        validate_non_negative_int(-1, "offset")


def test_validate_required_string():
    assert validate_required_string("value", "field") == "value"
    with pytest.raises(ValidationError):
        validate_required_string("", "field")
    with pytest.raises(ValidationError):
        validate_required_string("   ", "field")
