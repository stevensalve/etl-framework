# GitHub Presentation Content

Reference content for setting up the GitHub repository page. Not part of
the runtime framework itself.

## Repository Description (short, for the repo header)

> Open-source CLI ETL framework for MySQL, MongoDB, and ClickHouse — dump, sync, and validate data with resumable checkpoints and safe recovery.

## Suggested Tagline

> Dump. Sync. Validate. One framework for MySQL, MongoDB, and ClickHouse migrations.

## Suggested GitHub Topics

```
python
etl
data-engineering
mysql
mongodb
clickhouse
database-migration
data-sync
data-validation
batch-processing
open-source
cli
```

## Suggested "About" Text

> A production-minded, CLI-based Python ETL framework for teams who need a reliable starting point for database migration, synchronisation, and validation between MySQL, MongoDB, and ClickHouse. Built for junior and mid-level developers to understand, run, and extend without a black box.

## Suggested Social Preview Text

> etl-framework: dump, sync, and validate data across MySQL, MongoDB, and ClickHouse — with resumable checkpoints, safe upserts, and primary-key-based reconciliation, not just row-count checks.

## Suggested First Release Notes (v0.1.0)

> Initial MVP release. Nine CLI scripts covering dump, sync, and validation for MySQL-to-MySQL, MongoDB-to-MySQL, and MySQL-to-ClickHouse. Includes central configuration, structured logging, file-based locking, retry handling, checkpointing, a simple field-mapping layer, unit tests, and full documentation. No Docker, CI/CD, or web dashboard in this release — see the Roadmap in README.md.

## Suggested Pinned Repository Description

> CLI ETL framework: MySQL ↔ MySQL, MongoDB → MySQL, MySQL → ClickHouse. Dump, sync, validate — with real reconciliation, not just row counts.

## Suggested Issue Labels

```
bug
enhancement
documentation
good first issue
help wanted
question
connector: mysql
connector: mongodb
connector: clickhouse
operation: dump
operation: sync
operation: validation
needs-triage
wontfix
```

## Suggested Milestone Names

- `v0.2.0 — PostgreSQL connector`
- `v0.3.0 — Schema-drift detection`
- `v1.0.0 — Stable API`

## Ten Starter GitHub Issues

1. Add a PostgreSQL source connector.
2. Add a PostgreSQL destination connector.
3. Support column-level (not just key-level) reconciliation in the
   validation job.
4. Add a `--parallel_tables` option to run multiple table dumps
   concurrently from a config file.
5. Add Prometheus-compatible metrics export for job duration and row
   counts.
6. Support CSV as a source connector for one-off bulk loads.
7. Add schema-drift detection: warn when source/destination columns no
   longer match before a dump runs.
8. Add a `--checksum` mode to the validation job for byte-level row
   comparison, not just key presence.
9. Add Kafka-based CDC as a future source type (design doc first).
10. Add a Docker Compose example for local development against real
    MySQL/MongoDB/ClickHouse containers (documentation only — the
    framework itself stays Docker-independent).

## Five "Good First Issue" Items

1. Add a `--version` flag to every CLI script.
2. Improve error message wording in `utils/exceptions.py` for
   `UnsupportedDataTypeError`.
3. Add a unit test for `core/result_summary.py`'s `log()` formatting.
4. Document the exact retention window for rotated log files in
   `docs/03_Operations_Runbook.md` with a worked example.
5. Add a `--quiet` flag that suppresses console output while keeping
   file logging intact.

## Five Intermediate Contribution Items

1. Implement the PostgreSQL source connector (see Extending guide).
2. Add a `--field_mapping_file` option to load a JSON-defined
   `FieldMapping` instead of hardcoding one per script.
3. Add automatic stale-lock cleanup as an opt-in flag (with strong
   warnings), rather than the current manual-only removal.
4. Add per-bucket key pagination to the validation job so
   `--source_fetch_batch_size` is actually used for very large hour
   buckets.
5. Add a lightweight scheduler wrapper script that runs dump → sync →
   validation in sequence for a list of tables defined in a config file.

## Five Future Advanced Roadmap Items

1. Distributed execution across multiple worker processes/machines.
2. A web dashboard for job status and history (explicitly out of scope
   for the CLI-first MVP).
3. Kafka-based CDC as a first-class source type.
4. PII detection and configurable data masking during transformation.
5. OpenTelemetry tracing across the dump/sync/validation pipeline.
