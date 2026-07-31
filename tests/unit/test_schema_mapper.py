import pytest

from core.schema_mapper import FieldMapping, FieldRule, identity_mapping
from utils.exceptions import ValidationError


def test_identity_mapping_maps_matching_columns():
    mapping = identity_mapping(["id", "name", "status"])
    result = mapping.apply({"id": 1, "name": "Asha", "status": 1, "extra": "ignored"})
    assert result == {"id": 1, "name": "Asha", "status": 1}


def test_field_rule_applies_default_when_missing():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="status", source_field="status", default=1),
        ]
    )
    result = mapping.apply({})
    assert result == {"status": 1}


def test_field_rule_required_raises_when_missing():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="email", source_field="email", required=True),
        ]
    )
    with pytest.raises(ValidationError):
        mapping.apply({"email": None})


def test_field_rule_applies_transform():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="id", source_field="_id", transform=str),
        ]
    )
    result = mapping.apply({"_id": 12345})
    assert result == {"id": "12345"}


def test_field_rule_nested_path_extraction():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="city_name", source_field="address.city"),
        ]
    )
    result = mapping.apply({"address": {"city": "Mumbai"}})
    assert result == {"city_name": "Mumbai"}


def test_field_rule_nested_path_missing_returns_none_or_default():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="city_name", source_field="address.city", default="Unknown"),
        ]
    )
    result = mapping.apply({"address": {}})
    assert result == {"city_name": "Unknown"}


def test_destination_columns_returns_ordered_list():
    mapping = FieldMapping(
        [
            FieldRule(destination_column="a", source_field="a"),
            FieldRule(destination_column="b", source_field="b"),
        ]
    )
    assert mapping.destination_columns() == ["a", "b"]
