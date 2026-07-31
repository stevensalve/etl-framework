from core.dump_job import run_dump_job
from core.schema_mapper import identity_mapping


def make_fake_source(all_rows):
    def fetch_batch(after_key, limit):
        if after_key is None:
            filtered = all_rows
        else:
            filtered = [row for row in all_rows if row["id"] > after_key]
        return filtered[:limit]

    return fetch_batch


def test_dump_job_fetches_until_limit_reached(logger, tmp_path, monkeypatch):
    import dataclasses

    from core import checkpoint_manager

    patched_settings = dataclasses.replace(checkpoint_manager.settings, lock_base_path=str(tmp_path))
    monkeypatch.setattr(checkpoint_manager, "settings", patched_settings)

    rows = [{"id": i, "name": f"name-{i}"} for i in range(1, 11)]
    mapping = identity_mapping(["id", "name"])
    inserted_rows = []

    def insert_batch(mapped_rows):
        inserted_rows.extend(mapped_rows)
        return len(mapped_rows)

    summary = run_dump_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        fetch_batch=make_fake_source(rows),
        get_key_from_row=lambda row: row["id"],
        map_row=mapping.apply,
        insert_batch=insert_batch,
        starting_key=None,
        total_limit=5,
        select_batch_size=2,
        insert_batch_size=2,
        checkpoint_job_key="test_dump_job_key",
        dry_run=False,
    )

    assert summary.total_fetched == 5
    assert summary.total_inserted == 5
    assert summary.status == "success"
    assert [row["id"] for row in inserted_rows] == [1, 2, 3, 4, 5]


def test_dump_job_stops_when_source_exhausted(logger, tmp_path, monkeypatch):
    import dataclasses

    from core import checkpoint_manager

    patched_settings = dataclasses.replace(checkpoint_manager.settings, lock_base_path=str(tmp_path))
    monkeypatch.setattr(checkpoint_manager, "settings", patched_settings)

    rows = [{"id": i, "name": f"name-{i}"} for i in range(1, 4)]  # only 3 rows
    mapping = identity_mapping(["id", "name"])

    summary = run_dump_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        fetch_batch=make_fake_source(rows),
        get_key_from_row=lambda row: row["id"],
        map_row=mapping.apply,
        insert_batch=lambda mapped_rows: len(mapped_rows),
        starting_key=None,
        total_limit=100,  # more than available
        select_batch_size=10,
        insert_batch_size=10,
        checkpoint_job_key="test_dump_job_key_2",
        dry_run=False,
    )

    assert summary.total_fetched == 3
    assert summary.status == "success"


def test_dump_job_dry_run_does_not_call_insert(logger, tmp_path, monkeypatch):
    import dataclasses

    from core import checkpoint_manager

    patched_settings = dataclasses.replace(checkpoint_manager.settings, lock_base_path=str(tmp_path))
    monkeypatch.setattr(checkpoint_manager, "settings", patched_settings)

    rows = [{"id": 1, "name": "a"}]
    mapping = identity_mapping(["id", "name"])

    def insert_batch(mapped_rows):
        raise AssertionError("insert_batch should not be called in dry-run mode")

    summary = run_dump_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        fetch_batch=make_fake_source(rows),
        get_key_from_row=lambda row: row["id"],
        map_row=mapping.apply,
        insert_batch=insert_batch,
        starting_key=None,
        total_limit=1,
        select_batch_size=1,
        insert_batch_size=1,
        checkpoint_job_key="test_dump_job_key_3",
        dry_run=True,
    )

    assert summary.total_inserted == 0
    assert summary.status == "success"
