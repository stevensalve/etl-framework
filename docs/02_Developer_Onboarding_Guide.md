# 02. Developer Onboarding Guide

## Prerequisites

- Python 3.11+
- Access to a MySQL 8 instance (source and/or destination)
- Access to MongoDB and/or ClickHouse, depending on which pair you work on
- `git`

## Setup

```bash
git clone <this-repo-url> etl-framework
cd etl-framework
python3 -m venv .venv
source .venv/bin/activate
make install-dev
cp .env.example .env
```

## Virtual Environment

Always work inside `.venv`. `make install-dev` installs both
`requirements.txt` and `requirements-dev.txt`.

## Dependencies

Runtime dependencies are pinned to a minimum-compatible, capped-major
range (see `requirements.txt` for the rationale). Dev dependencies
(`pytest`, `ruff`, `mypy`, `black`, `pre-commit`) are only needed to
contribute, not to run the framework.

## Configuration

Edit `.env` with real values, then verify:

```bash
python3 scripts/validate_environment.py --check all
python3 scripts/check_connections.py --target all
```

## Running Sample Jobs

```bash
mysql < examples/sample_mysql_tables.sql
python3 db-type-wise-scripts/mysql-2-mysql/mysql_to_mysql_dump.py \
    --source_table_name student_master \
    --destination_table_name student_master \
    --primary_key id --primary_key_value 0 --limit 10 \
    --select_batch_size 10 --insert_batch_size 10 --dry_run
```

Remove `--dry_run` once you're satisfied with the plan.

## Debugging

- Logs: `logs/DD-MMM-YYYY/<job_name>_<timestamp>.log`
- Run `python3 scripts/scan_logs_for_errors.py --last-days 1` to surface
  ERROR-level lines quickly.
- Every script accepts `--log_level DEBUG` for more verbose output.

## Running Tests

```bash
make test           # unit tests, no database required
make test-cov
```

Integration tests in `tests/integration/` need `TEST_MYSQL_HOST`,
`TEST_MONGODB_URI`, or `TEST_CLICKHOUSE_HOST` set to a disposable test
database, and are skipped otherwise.

## Coding Standards

- Python 3.11 syntax, type hints, and docstrings on every function.
- No bare `except:`; no swallowed exceptions.
- SQL identifiers validated via `utils.validators.validate_identifier`
  before being interpolated into any query string; values always passed
  as query parameters.
- Small, focused functions; no metaclass/plugin-discovery magic.
- Format with `make format` (black), lint with `make lint` (ruff),
  type-check with `make typecheck` (mypy) before opening a PR.

## Pull Request Expectations

See `CONTRIBUTING.md`.
