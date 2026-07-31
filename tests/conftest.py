"""
Shared pytest fixtures.

Unit tests never touch a real database -- they use plain Python fakes /
mocks. Integration tests (tests/integration/) are skipped automatically
unless the required test-database environment variables are present;
see tests/integration/conftest.py.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import logging

import pytest


@pytest.fixture
def logger() -> logging.Logger:
    test_logger = logging.getLogger("etl_framework_tests")
    test_logger.setLevel(logging.DEBUG)
    if not test_logger.handlers:
        test_logger.addHandler(logging.NullHandler())
    return test_logger
