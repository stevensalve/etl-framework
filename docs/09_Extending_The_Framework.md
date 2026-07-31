# 09. Extending the Framework

The framework is deliberately layered so that adding support for a new
database or migration pair never requires modifying `core/`.

## Adding a New Source or Destination Database

1. Implement `connectors/base_connector.py`'s `SourceConnector` and/or
   `DestinationConnector` abstract methods in a new
   `connectors/<database>_connector.py` module.
2. Add a connection-config builder function in `config/db_config.py`,
   and the corresponding variables in `.env.example`.
3. If the destination has unusual type-conversion needs (like ClickHouse
   does), add a small `convert_value_for_<database>` function in the new
   connector module — do not add per-database branching to `core/`.

Nothing in `core/dump_job.py`, `core/sync_job.py`, or
`core/validation_job.py` needs to change: they only depend on plain
callables (`fetch_batch`, `insert_batch`, `count_modified`, etc.) passed
in by the entry script, never on a concrete connector class.

## Adding a New Migration Pair

1. Create `db-type-wise-scripts/<new-pair>/` with three thin scripts
   (`_dump.py`, `_sync.py`, `_validation.py`), following the structure of
   an existing pair.
2. Each script's job is to: parse CLI args, validate them, connect the
   two connectors, build a `core.schema_mapper.FieldMapping`, and call
   the matching `core/*_job.py` function with small wrapper closures.
3. Add sample DDL/documents under `examples/` and a walkthrough under
   `docs/examples/`.
4. Add unit tests using fakes (see `tests/unit/test_dump_job.py` for the
   pattern) and integration test scaffolding under `tests/integration/`.

## Adding a Custom Field Mapping

Use `core.schema_mapper.FieldMapping` and `FieldRule` directly instead of
`identity_mapping()` / `build_simple_mongo_to_mysql_mapping()`:

```python
from core.schema_mapper import FieldMapping, FieldRule

mapping = FieldMapping([
    FieldRule(destination_column="id", source_field="_id", required=True, transform=str),
    FieldRule(destination_column="city_name", source_field="address.city", default="Unknown"),
    FieldRule(destination_column="status", source_field="status", default=1),
])
```

Keep one `FieldRule` per destination column. If a transformation needs
more than rename / default / required / one-value transform / nested
path, write a small custom function around `mapping.apply()` rather than
extending `FieldRule` itself — this keeps the mapping engine simple and
auditable.

## Adding a New Operation Type

The three existing operations (dump, sync, validation) cover the MVP
scope. A fourth operation (e.g. a full-table snapshot compare, or a
delete-propagation job) should follow the same shape: a generic
`core/<operation>_job.py` that only takes callables, plus thin entry
scripts per migration pair. Avoid embedding pair-specific logic in the
generic engine.

## What Not to Do

- Do not add database-specific `if source_type == "mysql":` branches
  inside `core/`. That defeats the purpose of the connector abstraction.
- Do not build a generic expression/transformation language into
  `schema_mapper.py`. Keep custom logic in small, named Python functions.
- Do not bypass `utils.validators.validate_identifier` when building any
  new raw SQL string.
