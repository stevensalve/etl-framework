# Contributing to etl-framework

Thanks for considering a contribution. This project prioritises
readability and production safety over cleverness — please keep that in
mind when proposing changes.

## Reporting an Issue

Open a GitHub issue with:
- What you expected to happen vs. what actually happened
- The exact CLI command run (with secrets removed)
- The relevant log excerpt (with secrets/PII removed)
- Your Python version and OS

## Requesting a Feature

Open a GitHub issue describing the use case, not just the desired API.
Explain what problem you're trying to solve — the maintainers may
suggest a simpler existing option or a different design.

## Creating a Branch

```bash
git checkout -b feature/<short-description>
# or
git checkout -b fix/<short-description>
```

Branch from an up-to-date `main`.

## Coding Standards

- Python 3.11+ syntax, type hints, and docstrings on every public
  function/class.
- No bare `except:`; never swallow exceptions silently.
- Any new raw SQL identifier must go through
  `utils.validators.validate_identifier` before interpolation; values
  must always be passed as query parameters.
- Keep functions small and single-purpose. Avoid metaclasses,
  auto-discovery plugin systems, or other "clever" abstractions.
- Run `make format`, `make lint`, and `make typecheck` before opening a PR.

## Test Requirements

- New logic in `core/` or `utils/` needs unit tests with mocked/fake
  dependencies (no real database connections in `tests/unit/`).
- New connectors should include integration test scaffolding under
  `tests/integration/`, gated behind the appropriate `TEST_*`
  environment variable (see `tests/integration/conftest.py`).
- `make test` must pass before a PR is opened.

## Documentation Requirements

- Update `docs/07_CLI_Reference.md` if you add/change/remove a CLI
  argument.
- Update `README.md` § Known Limitations if your change removes or adds
  a limitation.
- Add a `docs/examples/` walkthrough for any new migration pair.

## Pull Request Checklist

- [ ] Tests added/updated and passing (`make test`)
- [ ] Linted and type-checked (`make lint`, `make typecheck`)
- [ ] Documentation updated where relevant
- [ ] `CHANGELOG.md` entry added under "Unreleased"
- [ ] No secrets, real hostnames, or credentials included anywhere in the diff

## Commit Message Guidance

Use a short imperative summary line, optionally followed by a blank line
and more detail:

```
Add PostgreSQL source connector

Implements SourceConnector for PostgreSQL using psycopg. Includes
unit tests with a fake cursor; integration tests gated behind
TEST_POSTGRES_HOST.
```
