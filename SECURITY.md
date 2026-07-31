# Security Policy

## Supported Versions

This project is currently pre-1.0 (`0.1.x`). Only the latest released
minor version receives security fixes until a stable `1.0.0` is
released, after which this policy will be updated.

## Reporting a Vulnerability

Please do not open a public GitHub issue for security vulnerabilities.
Instead, contact a maintainer privately (see the repository's contact
information) with:

- A description of the vulnerability and its potential impact
- Steps to reproduce, if possible
- Any suggested fix, if you have one

Expect an initial response within a reasonable timeframe; the fix will
be released and credited in `CHANGELOG.md` unless you request otherwise.

## Secret Management Rules

- All credentials live in `.env`, which is git-ignored by default
  (`.gitignore`). Never commit a real `.env` file.
- `config/settings.py` is the only module permitted to call
  `os.getenv()`. Every other module receives configuration through
  `config.settings.settings` or `config.db_config.*`.
- `Settings.masked_summary()` must be used any time configuration is
  logged; raw secret fields are never printed to logs, console, or
  checkpoint files.

## Safe Logging Guidance

- Do not log full row contents by default — logs record counts, batch
  numbers, and query shapes, not raw field values, except where a
  specific error message includes a single offending value for
  debugging (e.g. `DataConversionError`).
- Never log a password, connection URI, or API key, even at DEBUG level.

## SQL Injection Prevention

- All table/column/field identifiers used in raw SQL must pass through
  `utils.validators.validate_identifier` before interpolation.
- All values are passed as query parameters (`%s` placeholders / driver
  parameter binding), never string-formatted into a query.

## Dependency Security Expectations

- Runtime dependencies are pinned to a minimum-compatible, capped-major
  version range (see `requirements.txt`).
- Contributors should run `pip list --outdated` periodically and open a
  PR to bump dependency floors when security advisories are published
  for a pinned package.
- This project does not currently run automated dependency scanning in
  CI (there is no CI in the MVP) — treat dependency updates as a manual,
  deliberate maintenance task.
