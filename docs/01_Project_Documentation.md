# 01. Project Documentation

## Purpose

`etl-framework` provides a single, reusable CLI-based engine for dumping,
synchronising, and validating data across MySQL, MongoDB, and ClickHouse,
so teams stop maintaining dozens of near-identical per-table scripts.

## Business Problem

Ad-hoc migration scripts tend to duplicate locking, logging, retry, and
upsert logic, and validation is often skipped or reduced to a row-count
check. This leads to silent data drift between source and destination
systems, and to production incidents that are hard to reproduce because
every script logs differently.

## Functional Requirements

- Dump: incremental, primary-key based, resumable, memory-safe.
- Sync: time-window based, safe to re-run over overlapping windows.
- Validation: date-bucketed comparison of primary-key sets (not counts
  alone), with recovery of records missing from the destination.
- CLI-based execution with `--help` on every script.
- Configuration via `.env`, never hard-coded.

## Non-Functional Requirements

- Memory-safe batch processing (no full-table loads).
- Safe SQL: parameterised values, validated identifiers.
- No destructive operations without explicit human action.
- Structured, date-wise logs.
- Retry only for transient errors.
- Extensible without modifying `core/`.

## Supported Migrations

MySQL → MySQL, MongoDB → MySQL, MySQL → ClickHouse. Nine scripts total
(dump/sync/validation × 3 pairs).

## Architecture

See `docs/diagrams/high_level_architecture.md`. In summary: CLI script →
configuration → lock manager → source connector → batch processor →
field mapping → destination connector → checkpoint/log/summary.

## Components

- `config/` — typed settings and connection-config builders.
- `utils/` — logging, locking, retry, validators, date helpers, exceptions.
- `connectors/` — one class per database engine.
- `core/` — generic dump/sync/validation engines, checkpointing, field
  mapping, batch chunking, result summaries.
- `db-type-wise-scripts/` — thin CLI entry points that wire connectors
  and mappings into the generic `core/` engines.
- `scripts/` — operational helper CLIs (connection checks, log scanning,
  environment validation, sample config generation).

## Data Flow

Source connector fetches a bounded batch → field mapping transforms
each row → batch processor splits into insert-sized chunks → destination
connector writes each chunk → checkpoint is updated only after a
successful commit → loop continues until the operation's stopping
condition (limit reached, window exhausted, or source drained).

## Limitations

See README.md § 30 "Known Limitations" for the current, accurate list.

## Future Scope

See README.md § 27 "Roadmap" and `docs/09_Extending_The_Framework.md`.
