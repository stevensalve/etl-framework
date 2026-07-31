# Common Errors — Quick Reference

See `docs/08_Troubleshooting_Guide.md` for the full table with detail.
This file is the short version for fast lookup during an incident.

- **`ConfigurationError`** — `.env` is missing a required value. Run
  `python3 scripts/validate_environment.py --check all`.
- **`ConnectionError`** — can't reach the database. Run
  `python3 scripts/check_connections.py --target all`.
- **`ValidationError`** — bad CLI argument (identifier, date, or batch
  size). Check `docs/07_CLI_Reference.md`.
- **`BatchInsertError`** — a batch write failed. MySQL: transaction was
  rolled back automatically. ClickHouse: nothing to roll back, just fix
  and re-run.
- **`DataConversionError`** — a source value can't convert to the
  ClickHouse column's type, or a NULL hit a non-nullable column.
- **`CheckpointError`** — checkpoint file couldn't be read/written; check
  `LOCK_BASE_PATH` permissions.
- **`LockError`** — lock acquire/release failed unexpectedly; check
  `LOCK_BASE_PATH` permissions and disk space.
- **"Job already running... Exiting." (exit 0)** — not an error. Another
  instance is running, or a stale lock remains — verify the recorded PID.
