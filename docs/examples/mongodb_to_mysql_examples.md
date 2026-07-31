# MongoDB to MySQL Examples

Assumes a MongoDB collection seeded with documents shaped like
`examples/sample_mongodb_documents.json`, and a destination MySQL table
created from `examples/sample_mysql_tables.sql`.

The default field mapping (`core/mongo_mapping.py`) is a simple 1:1
match: every destination column is populated from a document field of
the same name, except the configured `--primary_key` column, which is
always populated from the document's `_id`, stringified. For renames,
nested-path extraction, or arrays, build a custom
`core.schema_mapper.FieldMapping` instead (see `core/schema_mapper.py`
docstrings) and wire it into a copy of the entry script.

## Dump

```bash
nohup python3 db-type-wise-scripts/mongodb-2-mysql/mongodb_to_mysql_dump.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --limit 100000 \
    --select_batch_size 10000 \
    --insert_batch_size 1000 \
    > /dev/null 2>&1 &
```

`--source_table_name` is the MongoDB collection name. Pagination is
range-based on `_id` — large `skip()` values are never used.

## Sync

```bash
nohup python3 db-type-wise-scripts/mongodb-2-mysql/mongodb_to_mysql_sync.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --modified_field_name modified_time \
    --time_in_minutes 6 \
    --select_batch_size 10000 \
    --insert_batch_size 100 \
    > /dev/null 2>&1 &
```

`--modified_field_name` can be a dotted path (e.g. `audit.updated_at`)
for a nested timestamp field.

## Validation and Recovery

```bash
nohup python3 db-type-wise-scripts/mongodb-2-mysql/mongodb_to_mysql_validation.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --date 2026-07-31 \
    --datetime_field created_time \
    --insert_batch_size 1000 \
    --source_fetch_batch_size 1000 \
    > /dev/null 2>&1 &
```

## Handling Nested Fields and Arrays

The default mapping never silently flattens nested documents or arrays.
If a document field resolves to a list, extracting a nested path through
it raises `DataConversionError` rather than guessing — map list fields
explicitly with a custom `FieldMapping` and a `transform` function (e.g.
to join, count, or pick the first element) instead.
