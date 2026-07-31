# 08. Troubleshooting Guide

| Symptom | Likely Cause | What To Do |
|---|---|---|
| "Job already running... Exiting." (exit 0) | A duplicate instance for the same table/operation is still running, or a stale lock file remains | Check the lock file's PID (`03_Operations_Runbook.md`); if the process is gone, remove the lock manually |
| `ConfigurationError: Missing required environment variable` | `.env` incomplete | Run `python3 scripts/validate_environment.py --check all` |
| `ConnectionError: Failed to connect to MySQL/MongoDB/ClickHouse` | Wrong host/port/credentials, firewall, or DB down | Run `python3 scripts/check_connections.py --target all`; check network access |
| `ValidationError: Invalid <field>` | Bad CLI argument (identifier, date, batch size) | Re-check the argument against `07_CLI_Reference.md`; invalid values are never silently replaced |
| `BatchInsertError` (MySQL) | Constraint violation, wrong types, or missing PRIMARY/UNIQUE key needed for upsert | Check the destination table's schema and keys; the failed batch's transaction was rolled back |
| `BatchInsertError` (ClickHouse) | Column/type mismatch, unreachable server mid-batch | Check `[CLICKHOUSE_...]` log lines for the exact insert; there is nothing to roll back, so re-run once fixed |
| `DataConversionError` | A source value has no defined conversion to the destination ClickHouse type, or a NULL value hit a non-nullable column | Check `connectors/clickhouse_connector.py::convert_value_for_clickhouse`; adjust the destination column type or add a `transform` in a custom mapping |
| Sync keeps re-processing the same rows every run | Expected if the sync window overlaps the previous run — this is intentional idempotent behaviour, not a bug | Confirm the destination reflects the latest values; no action needed |
| ClickHouse destination shows duplicate-looking rows after sync | Expected before a background merge runs | Query with `FINAL` or run `OPTIMIZE TABLE ... FINAL` |
| Validation reports missing keys every run for the same bucket | Recovery insert may itself be failing silently for that key | Check for `[RECOVERY_FAILED]` in the log; inspect the specific row via `fetch_rows_by_keys` manually |
| Dump seems to restart from the beginning unexpectedly | `--primary_key_value` was passed on this run, which always overrides the stored checkpoint | Omit `--primary_key_value` to resume from the checkpoint instead |
| Logs are not appearing where expected | `LOG_BASE_PATH` misconfigured, or looking in the wrong date folder (`DD-MMM-YYYY`) | Confirm `LOG_BASE_PATH` in `.env`; folder names use the server's local date at job start |

## First Steps for Any Unknown Issue

```bash
python3 scripts/check_connections.py --target all
python3 scripts/scan_logs_for_errors.py --last-days 1
```

See also `help/common_errors.md` for a shorter quick-reference version of
this table.
