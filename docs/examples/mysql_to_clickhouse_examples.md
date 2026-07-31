# MySQL to ClickHouse Examples

Assumes `examples/sample_mysql_tables.sql` applied to the source MySQL
database and `examples/sample_clickhouse_tables.sql` applied to the
destination ClickHouse database (tables use `ReplacingMergeTree` with a
`_dw_time` version column).

## Dump

```bash
nohup python3 db-type-wise-scripts/mysql-2-clickhouse/mysql_to_clickhouse_dump.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --primary_key_value 0 \
    --limit 100000 \
    --select_batch_size 10000 \
    --insert_batch_size 1000 \
    > /dev/null 2>&1 &
```

Values are converted per-column to match the destination's actual
ClickHouse types (Nullable, Date, DateTime, Decimal, Enum, UUID,
boolean-compatible) before insert — see
`connectors/clickhouse_connector.py::convert_value_for_clickhouse`.

## Sync (Versioned Insert, Not UPDATE)

```bash
nohup python3 db-type-wise-scripts/mysql-2-clickhouse/mysql_to_clickhouse_sync.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --modified_field_name modified_time \
    --time_in_minutes 240 \
    --select_batch_size 10000 \
    --insert_batch_size 1000 \
    > /dev/null 2>&1 &
```

ClickHouse has no row-level UPDATE suitable for frequent sync. This
script instead re-inserts a new version of each changed row, stamped
with `_dw_time`. The destination table **must** use `ReplacingMergeTree`
(or an equivalent versioned engine) for the newest version to eventually
win once background merges run. Query with `FINAL` (or an
`argMax(...)`-based query) if you need the guaranteed-latest row before
a merge has happened:

```sql
SELECT * FROM student_master FINAL WHERE id = 123;
```

## Validation and Recovery

```bash
nohup python3 db-type-wise-scripts/mysql-2-clickhouse/mysql_to_clickhouse_validation.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --date 2026-07-31 \
    --datetime_field created_time \
    --insert_batch_size 1000 \
    --source_fetch_batch_size 1000 \
    > /dev/null 2>&1 &
```

Recovered rows are also stamped with `_dw_time` if the destination table
defines that column.

## Operational Notes

- This framework never assumes the destination table is distributed or
  replicated. `ON CLUSTER` usage is documented as an example only in
  `examples/sample_clickhouse_tables.sql` — never assumed at runtime.
- Deduplication is a property of your table's engine and merge
  schedule, not of any single insert call. Duplicate-looking rows are
  expected to exist temporarily between merges.
