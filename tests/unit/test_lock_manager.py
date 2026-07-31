import dataclasses
import os

import pytest

from utils import lock_manager


@pytest.fixture(autouse=True)
def isolated_lock_dir(tmp_path, monkeypatch):
    patched_settings = dataclasses.replace(lock_manager.settings, lock_base_path=str(tmp_path))
    monkeypatch.setattr(lock_manager, "settings", patched_settings)
    yield tmp_path


def test_acquire_and_release_lock(logger, isolated_lock_dir):
    handle, acquired = lock_manager.acquire_lock("test_job", logger)
    assert acquired is True
    assert handle is not None
    assert os.path.exists(handle.lock_path)

    lock_manager.release_lock(handle, logger)


def test_duplicate_lock_acquisition_is_rejected(logger, isolated_lock_dir):
    first_handle, first_acquired = lock_manager.acquire_lock("duplicate_job", logger)
    assert first_acquired is True

    second_handle, second_acquired = lock_manager.acquire_lock("duplicate_job", logger)
    assert second_acquired is False
    assert second_handle is None

    lock_manager.release_lock(first_handle, logger)


def test_lock_can_be_reacquired_after_release(logger, isolated_lock_dir):
    handle, acquired = lock_manager.acquire_lock("reacquire_job", logger)
    assert acquired is True
    lock_manager.release_lock(handle, logger)

    handle2, acquired2 = lock_manager.acquire_lock("reacquire_job", logger)
    assert acquired2 is True
    lock_manager.release_lock(handle2, logger)


def test_release_lock_is_safe_with_none(logger):
    # Should not raise.
    lock_manager.release_lock(None, logger)
