"""
Schema / field mapping engine.

Keeps the transformation layer deliberately simple: a FieldMapping is a
list of FieldRule objects applied in order to produce one destination
row (as a dict) from one source row (as a dict). No expression language,
no plugin system -- if a migration needs more than rename / default /
required / basic type-cast / nested-path extraction, that logic belongs
in a small custom function passed in as `transform`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from connectors.mongodb_connector import get_nested_value
from utils.exceptions import ValidationError


@dataclass
class FieldRule:
    """One column-mapping rule.

    source_field:
        Name (or dotted path, for MongoDB) of the field in the source
        record. None if this destination column has no source and is
        always derived from `default` or `transform`.
    destination_column:
        Name of the column in the destination table.
    required:
        If True and the resolved value is None, raise ValidationError
        instead of silently inserting NULL.
    default:
        Value used when the source field is missing/None and the field
        is not required.
    transform:
        Optional callable(value) -> value for basic type conversion.
        Kept intentionally simple -- one function, one field.
    """

    destination_column: str
    source_field: Optional[str] = None
    required: bool = False
    default: Any = None
    transform: Optional[Callable[[Any], Any]] = None


class FieldMapping:
    """An ordered collection of FieldRule objects for one migration."""

    def __init__(self, rules: List[FieldRule]):
        self.rules = rules

    def destination_columns(self) -> List[str]:
        return [rule.destination_column for rule in self.rules]

    def apply(self, source_record: Dict[str, Any]) -> Dict[str, Any]:
        """Produce a destination-shaped dict from one source record.

        Nested field extraction uses dotted paths (e.g. 'address.city')
        via connectors.mongodb_connector.get_nested_value, which works
        for any nested dict structure, not just MongoDB documents.
        """
        result: Dict[str, Any] = {}

        for rule in self.rules:
            value: Any = None

            if rule.source_field:
                if "." in rule.source_field:
                    value = get_nested_value(source_record, rule.source_field)
                else:
                    value = source_record.get(rule.source_field)

            if value is None:
                value = rule.default

            if value is None and rule.required:
                raise ValidationError(
                    f"Required destination column '{rule.destination_column}' "
                    f"has no value (source field '{rule.source_field}' was "
                    f"missing/None and no default was configured)."
                )

            if value is not None and rule.transform:
                value = rule.transform(value)

            result[rule.destination_column] = value

        return result


def identity_mapping(columns: List[str]) -> FieldMapping:
    """Build a straight-through 1:1 field mapping for same-shaped tables
    (the common case for MySQL-to-MySQL and MySQL-to-ClickHouse dumps,
    where source and destination columns already match).
    """
    return FieldMapping([FieldRule(destination_column=c, source_field=c) for c in columns])
