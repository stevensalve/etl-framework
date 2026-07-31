# 07. CLI Reference

Every script supports `--help`. This reference lists arguments,
defaults, and exit codes shared across all nine migration scripts.

## Common Arguments

| Argument | Applies to | Required | Notes |
|---|---|---|---|
| `--source_table_name` | all | yes | MySQL table name or MongoDB collection name |
| `--destination_table_name` | all | yes | Destination table name |
| `--primary_key` | all | yes | Source/destination primary key column |
| `--primary_key_value` | dump | no | Resume-after value; CLI value always wins over a stored checkpoint |
| `--limit` | dump | yes | Total records for the whole job, not per query |
| `--modified_field_name` | sync | yes | Timestamp column/field used for the sync window |
| `--time_in_minutes` | sync | yes | Sync window size; must be positive |
| `--date` | validation | yes | `YYYY-MM-DD` |
| `--datetime_field` | validation | yes | Timestamp column/field used for bucketing |
| `--select_batch_size` | dump, sync | no (default 10000) | Fetch page size |
| `--insert_batch_size` | all | no (default 1000) | Destination write chunk size |
| `--source_fetch_batch_size` | validation | no (default 1000) | Reserved for future per-bucket key pagination |
| `--mysql_fetch_batch_size` | validation, MySQL source only | no | Backward-compatible alias for `--source_fetch_batch_size` |
| `--dry_run` | all | no (flag) | Validates configuration/connections; writes nothing |
| `--log_level` | all | no | Overrides `LOG_LEVEL` for this run |

## Scripts

### `db-type-wise-scripts/mysql-2-mysql/`
- `mysql_to_mysql_dump.py`
- `mysql_to_mysql_sync.py`
- `mysql_to_mysql_validation.py`

### `db-type-wise-scripts/mongodb-2-mysql/`
- `mongodb_to_mysql_dump.py` (`--source_table_name` = Mongo collection)
- `mongodb_to_mysql_sync.py`
- `mongodb_to_mysql_validation.py`

### `db-type-wise-scripts/mysql-2-clickhouse/`
- `mysql_to_clickhouse_dump.py`
- `mysql_to_clickhouse_sync.py` (versioned insert, requires `ReplacingMergeTree` + `_dw_time`)
- `mysql_to_clickhouse_validation.py`

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success, or another instance was already running (job skipped cleanly) |
| `1` | Job failed (see log file for the specific exception) |

## Validation Rules Applied to All CLI Input

- Table/column/field identifiers must match `^[A-Za-z_][A-Za-z0-9_]*$`.
- All batch sizes and `--limit`/`--time_in_minutes` must be positive
  integers.
- `--date` must be a real `YYYY-MM-DD` date.
- Invalid values raise a clear `ValidationError` message and exit `1` —
  invalid CLI input is never silently replaced with a default.
