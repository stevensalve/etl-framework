# 05. Knowledge Transfer Document

## System Overview

`etl-framework` is a layered CLI framework: nine thin entry scripts
(`db-type-wise-scripts/`) wire concrete database connectors
(`connectors/`) into three generic, source/destination-agnostic engines
(`core/dump_job.py`, `core/sync_job.py`, `core/validation_job.py`).
Configuration, logging, locking, retry, and checkpointing are shared
utilities used identically by every entry script.

## Important Components

- `config/settings.py` — the only place environment variables are read.
- `connectors/base_connector.py` — the interface new database support
  must implement.
- `core/schema_mapper.py` — the field-mapping engine (rename, default,
  required, nested path, transform).
- `core/checkpoint_manager.py` — atomic, crash-safe checkpoint storage.
- `utils/lock_manager.py` — PID-aware file locking.

## End-to-End Flows

See `docs/diagrams/dump_flow.md`, `sync_flow.md`, `validation_flow.md`,
and `sequence_diagram.md` for the exact control flow of each operation.

## Configuration Ownership

Whoever owns the target databases owns `.env` values for that
environment. The framework itself never stores or infers credentials.

## Operational Responsibilities

- Data engineering: schema changes, field-mapping updates, ClickHouse
  table engine/version-column configuration.
- Platform/ops: log retention, disk space, cron/scheduler wiring, lock
  directory permissions.

## Common Changes

- **New table for an existing pair**: add a new invocation (CLI args
  only) — no code change needed if the default field mapping fits.
- **New field mapping**: write a small `core.schema_mapper.FieldMapping`
  (see `core/mongo_mapping.py` for a working example) and wire it into a
  copy of the relevant entry script.
- **New sync cadence**: change `--time_in_minutes` and the scheduler
  trigger; no code change.

## Adding a Migration Type (New Source/Destination Pair)

1. Implement a new connector under `connectors/` implementing
   `SourceConnector` and/or `DestinationConnector`.
2. Add a config builder in `config/db_config.py` and variables in
   `.env.example`.
3. Add three thin entry scripts under a new
   `db-type-wise-scripts/<pair>/` folder, following the pattern in an
   existing pair — they should mostly just wire the new connector's
   methods into the existing `core/dump_job.py`, `core/sync_job.py`, and
   `core/validation_job.py` engines.
4. Add sample DDL/documents under `examples/` and a walkthrough under
   `docs/examples/`.

## Adding a Connector

Implement `connectors/base_connector.py`'s `SourceConnector` and/or
`DestinationConnector` ABCs. No other module needs to change — the
`core/` engines only depend on the callables passed to them, not on any
concrete connector class.

## Support Handover Checklist

- [ ] `.env` reviewed and secrets rotated if needed
- [ ] `python3 scripts/check_connections.py --target all` passes
- [ ] Recent logs reviewed for recurring ERROR patterns
- [ ] Any stale lock files investigated and cleared
- [ ] Scheduler/cron entries documented and handed over
- [ ] This document and `04_Production_Support_Guide.md` reviewed with
      the incoming owner
