from core.schema_mapper import identity_mapping
from core.sync_job import run_sync_job


def test_sync_job_processes_all_rows_in_window(logger):
    rows = [{"id": i, "name": f"n{i}"} for i in range(1, 8)]  # 7 rows
    mapping = identity_mapping(["id", "name"])
    inserted = []

    def fetch_page(offset, limit):
        return rows[offset : offset + limit]

    def insert_batch(mapped_rows):
        inserted.extend(mapped_rows)
        return len(mapped_rows)

    summary = run_sync_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        count_modified=lambda: len(rows),
        fetch_page=fetch_page,
        map_row=mapping.apply,
        insert_batch=insert_batch,
        select_batch_size=3,
        insert_batch_size=2,
        dry_run=False,
    )

    assert summary.total_fetched == 7
    assert summary.total_inserted == 7
    assert summary.status == "success"
    assert [row["id"] for row in inserted] == [1, 2, 3, 4, 5, 6, 7]


def test_sync_job_no_rows_in_window(logger):
    summary = run_sync_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        count_modified=lambda: 0,
        fetch_page=lambda offset, limit: [],
        map_row=lambda row: row,
        insert_batch=lambda rows: len(rows),
        select_batch_size=10,
        insert_batch_size=10,
        dry_run=False,
    )

    assert summary.total_fetched == 0
    assert summary.status == "success"


def test_sync_job_dry_run_does_not_insert(logger):
    rows = [{"id": 1, "name": "a"}]
    mapping = identity_mapping(["id", "name"])

    def insert_batch(mapped_rows):
        raise AssertionError("should not be called in dry-run mode")

    summary = run_sync_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        count_modified=lambda: 1,
        fetch_page=lambda offset, limit: rows if offset == 0 else [],
        map_row=mapping.apply,
        insert_batch=insert_batch,
        select_batch_size=10,
        insert_batch_size=10,
        dry_run=True,
    )

    assert summary.total_inserted == 0
