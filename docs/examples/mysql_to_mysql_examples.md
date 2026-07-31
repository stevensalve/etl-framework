# MySQL to MySQL Examples

All examples assume `examples/sample_mysql_tables.sql` has been applied
to both the source and destination databases, and `.env` is configured
per `.env.example`.

## Dump

```bash
nohup python3 db-type-wise-scripts/mysql-2-mysql/mysql_to_mysql_dump.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --primary_key_value 0 \
    --limit 100000 \
    --select_batch_size 10000 \
    --insert_batch_size 1000 \
    > /dev/null 2>&1 &
```

`--primary_key_value 0` starts from the beginning of an integer-keyed
table. Omit it to resume from the last saved checkpoint, or from the
destination's current `MAX(id)` if no checkpoint exists yet.

## Sync

```bash
nohup python3 db-type-wise-scripts/mysql-2-mysql/mysql_to_mysql_sync.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --modified_field_name modified_time \
    --time_in_minutes 6 \
    --select_batch_size 10000 \
    --insert_batch_size 100 \
    > /dev/null 2>&1 &
```

Safe to run on a schedule with overlapping windows — writes use
`INSERT ... ON DUPLICATE KEY UPDATE`.

## Validation and Recovery

```bash
nohup python3 db-type-wise-scripts/mysql-2-mysql/mysql_to_mysql_validation.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --date 2026-07-31 \
    --datetime_field created_time \
    --insert_batch_size 1000 \
    --mysql_fetch_batch_size 1000 \
    > /dev/null 2>&1 &
```

Compares source and destination hour-by-hour across the given date,
recovers rows missing from the destination, and reports (without
deleting) any rows that exist only in the destination.

## Dry Run

Add `--dry_run` to any of the three scripts above to validate
configuration, connections, and the intended operation without writing
any data.
