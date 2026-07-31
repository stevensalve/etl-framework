# 10. Release Process

## Versioning

Semantic versioning (`MAJOR.MINOR.PATCH`), starting at `0.1.0` for the
initial MVP. Pre-1.0 releases may include breaking changes between minor
versions; this will stop once the project reaches `1.0.0`.

## Release Steps

1. Ensure `make test` passes and `make lint` / `make typecheck` are
   clean.
2. Update `CHANGELOG.md` with a new dated section describing what
   changed, using the categories: Added / Changed / Fixed / Removed.
3. Bump the version in `pyproject.toml`.
4. Update any documentation affected by the change (especially
   `docs/07_CLI_Reference.md` if CLI arguments changed).
5. Commit with a message like `chore(release): v0.2.0`.
6. Tag the release: `git tag -a v0.2.0 -m "v0.2.0"` then `git push --tags`.
7. Create a GitHub release from the tag, pasting the relevant
   `CHANGELOG.md` section as the release notes.

## Branching

- `main` is always releasable.
- Feature work happens on short-lived branches, merged via pull request
  (see `CONTRIBUTING.md`).
- No long-lived release branches are needed at this project's current
  size; tags on `main` are sufficient.

## Pre-Release Checklist

- [ ] `make test` passes
- [ ] `make lint` and `make typecheck` are clean
- [ ] `CHANGELOG.md` updated
- [ ] Version bumped in `pyproject.toml`
- [ ] README and affected docs updated
- [ ] No secrets or real hostnames committed (`.env` is git-ignored)

## Package Publication (Future, Not Yet Implemented)

Publishing to PyPI is listed in the roadmap but not implemented in the
MVP. When it is, this section will document the `build`/`twine` steps
and the required `pyproject.toml` metadata additions (currently minimal,
since the project is not yet distributed as an installable package).
