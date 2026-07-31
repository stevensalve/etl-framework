from core.validation_job import build_time_buckets, run_validation_job


def test_build_time_buckets_hourly():
    buckets = build_time_buckets("2026-07-31", use_hour_buckets=True)
    assert len(buckets) == 24
    assert buckets[0] == ("2026-07-31 00:00:00", "2026-07-31 01:00:00")
    assert buckets[-1] == ("2026-07-31 23:00:00", "2026-08-01 00:00:00")


def test_build_time_buckets_daily():
    buckets = build_time_buckets("2026-07-31", use_hour_buckets=False)
    assert buckets == [("2026-07-31 00:00:00", "2026-08-01 00:00:00")]


def test_validation_job_detects_and_recovers_missing_keys(logger):
    # Source has keys 1,2,3 in one bucket; destination only has key 1.
    source_keys = {1, 2, 3}
    destination_keys = {1}
    recovered = []

    def count_source_window(start, end):
        return len(source_keys)

    def count_destination_window(start, end):
        return len(destination_keys)

    def fetch_source_keys(start, end):
        return source_keys

    def fetch_destination_keys(start, end):
        return destination_keys

    def fetch_missing_rows(missing_keys):
        return [{"id": key} for key in missing_keys]

    def insert_batch(mapped_rows):
        recovered.extend(mapped_rows)
        return len(mapped_rows)

    summary = run_validation_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        date_str="2026-07-31",
        count_source_window=count_source_window,
        count_destination_window=count_destination_window,
        fetch_source_keys_window=fetch_source_keys,
        fetch_destination_keys_window=fetch_destination_keys,
        fetch_missing_rows=fetch_missing_rows,
        map_row=lambda row: row,
        insert_batch=insert_batch,
        insert_batch_size=10,
        use_hour_buckets=False,
        dry_run=False,
    )

    assert summary.missing_in_destination == 2
    assert summary.recovered_count == 2
    assert {row["id"] for row in recovered} == {2, 3}


def test_validation_job_reports_destination_only_without_deleting(logger):
    source_keys = {1}
    destination_keys = {1, 2}  # key 2 exists only in destination

    summary = run_validation_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        date_str="2026-07-31",
        count_source_window=lambda s, e: len(source_keys),
        count_destination_window=lambda s, e: len(destination_keys),
        fetch_source_keys_window=lambda s, e: source_keys,
        fetch_destination_keys_window=lambda s, e: destination_keys,
        fetch_missing_rows=lambda keys: [],
        map_row=lambda row: row,
        insert_batch=lambda rows: 0,
        insert_batch_size=10,
        use_hour_buckets=False,
        dry_run=False,
    )

    assert summary.destination_only == 1
    assert summary.missing_in_destination == 0


def test_validation_job_dry_run_does_not_recover(logger):
    source_keys = {1, 2}
    destination_keys = set()

    def insert_batch(mapped_rows):
        raise AssertionError("should not be called in dry-run mode")

    summary = run_validation_job(
        logger=logger,
        source_type="mysql",
        destination_type="mysql",
        source_table="src",
        destination_table="dst",
        date_str="2026-07-31",
        count_source_window=lambda s, e: len(source_keys),
        count_destination_window=lambda s, e: len(destination_keys),
        fetch_source_keys_window=lambda s, e: source_keys,
        fetch_destination_keys_window=lambda s, e: destination_keys,
        fetch_missing_rows=lambda keys: [{"id": k} for k in keys],
        map_row=lambda row: row,
        insert_batch=insert_batch,
        insert_batch_size=10,
        use_hour_buckets=False,
        dry_run=True,
    )

    assert summary.recovered_count == 0
