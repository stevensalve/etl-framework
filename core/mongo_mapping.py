"""
Simple default field mapping for MongoDB -> MySQL migrations.

Kept intentionally simple, per the framework's transformation philosophy:
- Mongo's `_id` (an ObjectId) always maps to the destination primary key
  column, converted to its string representation.
- Every other destination column is populated from a source document
  field of the same name.

This covers the common case where a MySQL destination table's columns
were designed to mirror the Mongo document's top-level fields. Any
migration that needs renames, nested-path extraction, defaults, or
required-field enforcement should build a custom core.schema_mapper.FieldMapping
(see docs/examples/mongodb_to_mysql_examples.md) instead of this helper --
this function does not try to guess those cases automatically.
"""

from __future__ import annotations

from typing import List

from core.schema_mapper import FieldMapping, FieldRule


def build_simple_mongo_to_mysql_mapping(
    destination_columns: List[str], primary_key_column: str
) -> FieldMapping:
    """Build a straightforward 1:1 Mongo document -> MySQL row mapping.

    `primary_key_column` must be present in destination_columns and is
    always sourced from the document's `_id` field, stringified.
    """
    rules = []

    for column in destination_columns:
        if column == primary_key_column:
            rules.append(
                FieldRule(
                    destination_column=column,
                    source_field="_id",
                    required=True,
                    transform=str,
                )
            )
        else:
            rules.append(FieldRule(destination_column=column, source_field=column))

    return FieldMapping(rules)
