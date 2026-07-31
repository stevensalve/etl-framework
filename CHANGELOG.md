# Changelog

All notable changes to this project are documented in this file.
Format based on [Keep a Changelog](https://keepachangelog.com/), and
this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

Nothing yet.

## [0.1.0] - Initial MVP

### Added
- Central typed configuration loaded from `.env` (`config/settings.py`,
  `config/db_config.py`).
- Structured, date-wise logging (`utils/logger.py`).
- PID-aware file locking with stale-lock detection
  (`utils/lock_manager.py`).
- Configurable retry decorator for transient errors only
  (`utils/retry.py`).
- Central exception hierarchy (`utils/exceptions.py`).
- MySQL, MongoDB, and ClickHouse connectors
  (`connectors/mysql_connector.py`, `connectors/mongodb_connector.py`,
  `connectors/clickhouse_connector.py`).
- Generic, source/destination-agnostic dump, sync, and validation
  engines (`core/dump_job.py`, `core/sync_job.py`,
  `core/validation_job.py`).
- Atomic checkpoint management for resumable dumps
  (`core/checkpoint_manager.py`).
- Simple, explicit field-mapping engine (`core/schema_mapper.py`,
  `core/mongo_mapping.py`).
- Nine CLI entry scripts covering dump/sync/validation for
  MySQL-to-MySQL, MongoDB-to-MySQL, and MySQL-to-ClickHouse.
- Sample MySQL/ClickHouse DDL and MongoDB sample documents
  (`examples/`).
- Shell launcher scripts (`sh/`).
- Operational helper scripts: connection checks, environment
  validation, log scanning, sample config generation (`scripts/`).
- Unit test suite (58 tests, no database required) and integration test
  scaffolding gated behind `TEST_*` environment variables (`tests/`).
- Full documentation set (`docs/`, `README.md`, `help/`).
