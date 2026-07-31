# etl-framework

An open-source, CLI-based Python ETL framework for migrating, synchronising, and validating data between MySQL, MongoDB, and ClickHouse.

## 1. Project Overview

`etl-framework` gives small engineering teams a reliable, well-documented starting point for moving data between databases without re-inventing locking, logging, batching, and reconciliation logic for every new table. It is a foundation to extend, not a black box.

## 2. Problem Being Solved

Teams commonly end up with many one-off, copy-pasted scripts for dumping, syncing, and validating individual tables. Each script re-implements locking, logging, retries, and upsert logic slightly differently, and validation is often bolted on later, comparing only row counts. This framework replaces that pattern with one shared, tested core engine per operation (dump / sync / validate), reused across every supported source-destination pair.

## 3. Supported Source and Destination Combinations

| Source | Destination |
|---|---|
| MySQL 8 | MySQL 8 |
| MongoDB | MySQL 8 |
| MySQL 8 | ClickHouse |

Each combination supports three operations: dump, sync, and validation/recovery — nine scripts total, all under `db-type-wise-scripts/`.

## 4. Key Capabilities

- Primary-key based incremental dump with resumable checkpoints
- Time-window based sync of modified records (MySQL upsert or ClickHouse versioned insert)
- Hour-bucketed validation that compares primary-key sets, not just counts, and recovers only missing rows
- Central typed configuration loaded from `.env`
- Date-wise structured logging
- PID-aware file locking to prevent duplicate concurrent runs
- Configurable retry for transient errors only
- Simple, explicit field-mapping layer (no expression language)
- Dry-run mode on every operation

## 5. Architecture Overview

```
CLI script
  -> Configuration (config/settings.py)
  -> Lock manager (utils/lock_manager.py)
  -> Source connector (connectors/*)
  -> Batch processor (core/batch_processor.py)
  -> Field mapping (core/schema_mapper.py)
  -> Destination connector (connectors/*)
  -> Checkpoint / Logs / Summary (core/checkpoint_manager.py, utils/logger.py, core/result_summary.py)
```

See `docs/diagrams/` for the full set of Mermaid diagrams (architecture, dump flow, sync flow, validation flow, sequence diagram).

## 6. Repository Structure

See `docs/01_Project_Documentation.md` for a full folder-by-folder breakdown. In short:

- `config/` — typed settings, the only place environment variables are read
- `utils/` — logging, locking, retry, validation, date helpers, exceptions
- `connectors/` — one class per database (MySQL, MongoDB, ClickHouse)
- `core/` — the generic dump/sync/validation engines, checkpointing, field mapping
- `db-type-wise-scripts/` — the nine thin CLI entry points
- `examples/`, `sh/` — sample DDL/documents and shell launchers
- `tests/` — unit tests (mocked) and integration scaffolding (skipped without a test DB)
- `docs/`, `help/` — documentation

## 7. Installation

```bash
git clone <this-repo-url> etl-framework
cd etl-framework
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 8. Virtual Environment Setup

Requires Python 3.11+. The `Makefile` wraps common setup commands:

```bash
make install        # runtime dependencies only
make install-dev     # + test/lint/format tooling
```

## 9. Configuration

All configuration flows through `.env` → `config/settings.py` / `config/db_config.py` → connectors. No script calls `os.getenv()` directly.

```bash
cp .env.example .env
# edit .env with real values
python3 scripts/validate_environment.py --check all
```

## 10. `.env.example` Explanation

Every variable is grouped by purpose (app-level, source MySQL, destination MySQL, source MongoDB, destination ClickHouse, framework defaults) and documented in `docs/06_Configuration_Reference.md`. Secrets are never printed; `Settings.masked_summary()` replaces them with `***MASKED***` wherever configuration is logged.

## 11. Sample Table Setup

```bash
mysql < examples/sample_mysql_tables.sql          # source and destination MySQL
clickhouse-client --multiquery < examples/sample_clickhouse_tables.sql
# see examples/sample_mongodb_documents.json for MongoDB seed data
```

Sample tables used throughout: `student_master`, `city_master`, `category_master`.

## 12. Dump Examples

```bash
python3 db-type-wise-scripts/mysql-2-mysql/mysql_to_mysql_dump.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --primary_key_value 0 \
    --limit 100000 \
    --select_batch_size 10000 \
    --insert_batch_size 1000
```

More examples for all three pairs: `docs/examples/`.

## 13. Sync Examples

```bash
python3 db-type-wise-scripts/mysql-2-clickhouse/mysql_to_clickhouse_sync.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --modified_field_name modified_time \
    --time_in_minutes 240 \
    --select_batch_size 10000 \
    --insert_batch_size 1000
```

## 14. Validation Examples

```bash
python3 db-type-wise-scripts/mongodb-2-mysql/mongodb_to_mysql_validation.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id \
    --date 2026-07-31 \
    --datetime_field created_time \
    --insert_batch_size 1000 \
    --source_fetch_batch_size 1000
```

## 15. Logging

Logs are written to `logs/DD-MMM-YYYY/<job_name>_<timestamp>.log`, plus the console. Redirecting console output with `nohup ... > /dev/null 2>&1 &` never affects the log file. Retention is a simple rotating-file policy (20MB × 5 files per job); see `docs/03_Operations_Runbook.md` for manual cleanup guidance.

## 16. Checkpoints

Dump jobs store a JSON checkpoint per job key under `<LOCK_BASE_PATH>/etl_checkpoints/`, written atomically and only advanced after a destination batch commits. `--primary_key_value` on the CLI always takes precedence over a stored checkpoint. See `core/checkpoint_manager.py`.

## 17. Error Handling

A central exception hierarchy (`utils/exceptions.py`) distinguishes configuration, connection, validation, data-conversion, batch-insert, checkpoint, lock, unsupported-combination, and reconciliation errors. Only connection/transient failures are retried.

## 18. Retry Behaviour

`utils/retry.py` wraps individual operations (not whole jobs) with configurable max retries, delay, and backoff. Invalid credentials, bad identifiers, and schema mismatches are never retried.

## 19. Locking

One lock file per `(source_type, destination_type, operation, source_table, destination_table)` combination, storing PID + start time. A second instance of the same job exits cleanly (exit code 0) rather than piling up. See `utils/lock_manager.py`.

## 20. Testing

```bash
make test           # unit tests only, no database required
make test-cov        # with coverage report
```

Integration tests under `tests/integration/` are skipped automatically unless `TEST_MYSQL_HOST`, `TEST_MONGODB_URI`, or `TEST_CLICKHOUSE_HOST` are set to a disposable test database.

## 21. Troubleshooting

See `docs/08_Troubleshooting_Guide.md` and `help/common_errors.md`. Start with:

```bash
python3 scripts/check_connections.py --target all
python3 scripts/scan_logs_for_errors.py --last-days 1
```

## 22. Extension Guide

See `docs/09_Extending_The_Framework.md` for adding a new source/destination connector or migration pair without modifying `core/`.

## 23. Security Considerations

See `SECURITY.md`. Highlights: parameterised queries everywhere, identifier validation before any SQL string interpolation, secrets never logged or checkpointed, no destructive operations (no auto-delete, no auto-truncate) anywhere in the framework.

## 24. Contribution Process

See `CONTRIBUTING.md`.

## 25. Release Process

See `docs/10_Release_Process.md` and `CHANGELOG.md`.

## 26. License

MIT — see `LICENSE`.

## 27. Roadmap

Future source connectors: PostgreSQL, SQL Server, Oracle, CSV, JSON, Parquet, S3, Azure Blob, Kafka.
Future destinations: PostgreSQL, MongoDB, SQL Server, Snowflake, BigQuery, Redshift, Elasticsearch, S3, Azure Data Lake.
Future capabilities: parallel table processing, schema-drift detection, checksums, column-level reconciliation, distributed execution, scheduler, dashboard, metrics/tracing, alerting, transformation plugins, PII detection, CDC, Docker/CI/CD.

None of the above is implemented in the current MVP.

## 28. Project Status

Early MVP (`0.1.0`). Functional and tested at the unit level; integration-tested only against databases you configure yourself. Not benchmarked — no performance numbers are claimed.

## 29. Intended Audience

Junior/mid-level Python developers, data engineers, backend developers, database support teams, and small engineering teams who need a working, extensible ETL foundation rather than a fully managed platform.

## 30. Known Limitations

- Row-count equality is never treated as proof of data equality; validation always compares primary-key sets.
- ClickHouse sync never performs an UPDATE mutation — it relies on `ReplacingMergeTree` (or an equivalent engine) and a `_dw_time` version column configured on the destination table by the operator.
- Source and destination schemas are not assumed to be identical; field mapping must be configured explicitly for non-trivial cases.
- MongoDB documents are not assumed to be flat; nested-array field mapping requires explicit handling, not automatic flattening.
- No web dashboard, Docker, Kubernetes, or CI/CD pipeline in this MVP.
- No exactly-once delivery or zero-data-loss guarantee is claimed; upserts and versioned inserts make re-runs safe, but this is idempotency, not a transactional cross-database guarantee.
