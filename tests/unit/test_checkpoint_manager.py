import dataclasses

import pytest

from core import checkpoint_manager
from core.checkpoint_manager import (
    Checkpoint,
    load_checkpoint,
    resolve_starting_key,
    save_checkpoint,
)


@pytest.fixture(autouse=True)
def isolated_checkpoint_dir(tmp_path, monkeypatch):
    patched_settings = dataclasses.replace(checkpoint_manager.settings, lock_base_path=str(tmp_path))
    monkeypatch.setattr(checkpoint_manager, "settings", patched_settings)
    yield tmp_path


def test_save_and_load_checkpoint(logger):
    checkpoint = Checkpoint(
        job_key="mysql_to_mysql_dump_student_master_to_student_master",
        last_processed_key=42,
        last_successful_batch_number=3,
        last_successful_timestamp=1234.5,
        source_table="student_master",
        destination_table="student_master",
        status="in_progress",
    )
    save_checkpoint(checkpoint, logger)

    loaded = load_checkpoint(checkpoint.job_key, logger)
    assert loaded is not None
    assert loaded.last_processed_key == 42
    assert loaded.last_successful_batch_number == 3


def test_load_checkpoint_returns_none_when_missing(logger):
    assert load_checkpoint("does_not_exist", logger) is None


def test_resolve_starting_key_prefers_cli_value(logger):
    result = resolve_starting_key("some_job", cli_primary_key_value=99, logger=logger)
    assert result == 99


def test_resolve_starting_key_falls_back_to_checkpoint(logger):
    checkpoint = Checkpoint(
        job_key="fallback_job",
        last_processed_key=10,
        last_successful_batch_number=1,
        last_successful_timestamp=1000.0,
        source_table="t",
        destination_table="t",
        status="in_progress",
    )
    save_checkpoint(checkpoint, logger)

    result = resolve_starting_key("fallback_job", cli_primary_key_value=None, logger=logger)
    assert result == 10


def test_resolve_starting_key_returns_none_when_nothing_available(logger):
    result = resolve_starting_key("brand_new_job", cli_primary_key_value=None, logger=logger)
    assert result is None
