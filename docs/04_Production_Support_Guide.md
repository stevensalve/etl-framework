# 04. Production Support Guide

## Incident Triage

1. Identify the failing job from its log file name (source, destination,
   operation, tables, timestamp are all encoded in it).
2. Grep for `ERROR` and the `FINAL EXECUTION SUMMARY` block.
3. Check whether a lock file is stuck (see `03_Operations_Runbook.md`).
4. Re-run with `--dry_run` first if you suspect a configuration issue.

## Log Interpretation

Every log line has a timestamp and level. Key markers to search for:

- `[MYSQL_SELECT_QUERY]` / `[MYSQL_SELECT_PARAMS]` — exact query run
- `[CLICKHOUSE_...]` — ClickHouse-specific query/type info
- `[MONGODB_QUERY]` / `[MONGODB_SYNC_QUERY]` — Mongo filter used
- `Insert batch #N committed` — successful batch writes
- `FINAL EXECUTION SUMMARY` — end-of-job totals and status

## Connection Failures

Run `python3 scripts/check_connections.py --target all` first. Common
causes: expired credentials, network/firewall changes, wrong host/port
in `.env`. `ConnectionError` in the log includes the underlying driver
error message (never the password).

## Partial Inserts

For MySQL destinations, a failed batch rolls back and the whole run
aborts (see `connectors/mysql_connector.py::insert_batch`) — there is no
partial commit within one batch. For ClickHouse, there is no transaction
to roll back; a failed batch simply did not apply. Re-running the same
dump/sync command is safe (upsert / versioned insert), so recovery is
typically "fix the underlying issue, then re-run."

## Duplicate Records

- MySQL destinations: `ON DUPLICATE KEY UPDATE` requires the destination
  table to have a PRIMARY KEY / UNIQUE KEY matching the source's logical
  identity. If duplicates appear, verify that key exists.
- ClickHouse destinations: duplicate-looking rows are expected between
  merges. Query with `FINAL` or wait for a merge before drawing
  conclusions; `OPTIMIZE TABLE ... FINAL` forces one if needed.

## Count Mismatches

Never conclude "everything matches" from equal counts alone. Run the
validation script for the affected date — it compares primary-key sets
per hour bucket and reports both missing-in-destination and
destination-only keys.

## Invalid Data Types

`DataConversionError` in the log (ClickHouse path) means a source value
had no defined conversion for the destination column's type. Check
`connectors/clickhouse_connector.py::convert_value_for_clickhouse` and
either fix the destination column type or add a `transform` in a custom
field mapping.

## Stale Locks

See `03_Operations_Runbook.md` § Lock Handling. Never delete a lock file
without confirming the recorded PID is not running.

## Performance Degradation

This framework does not claim or measure specific performance numbers.
If a job slows down, check: `--select_batch_size` / `--insert_batch_size`
tuning, destination-side indexes on the primary key / modified-time
columns, and (for ClickHouse) merge backlog (`system.merges`,
`system.parts`).

## Recovery Procedures

1. Stop the affected job cleanly (`SIGTERM`).
2. Confirm no stale lock remains.
3. Fix the underlying cause (credentials, schema, disk space, etc).
4. Re-run the same command — dump resumes from checkpoint, sync/validation
   are idempotent and safe to repeat.

## Escalation Information Template

```
Job: <source_type>_to_<destination_type>_<operation>_<source_table>_to_<destination_table>
Log file: logs/<date>/<job_name>_<timestamp>.log
Exit code: <0/1>
First ERROR line:
Last FINAL EXECUTION SUMMARY:
Steps already tried:
```
