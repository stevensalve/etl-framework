"""
Integration test configuration.

These tests exercise real MySQL / MongoDB / ClickHouse connections and
are skipped automatically unless the corresponding TEST_* environment
variables are set. This lets `pytest` run safely in any environment
without requiring live databases, per the project's "no Docker required"
testing policy -- see docs/02_Developer_Onboarding_Guide.md for how to
point these at a local or shared test database.
"""

import os

import pytest

REQUIRES_MYSQL = pytest.mark.skipif(
    not os.getenv("TEST_MYSQL_HOST"),
    reason="TEST_MYSQL_HOST not set -- skipping MySQL integration tests.",
)

REQUIRES_MONGODB = pytest.mark.skipif(
    not os.getenv("TEST_MONGODB_URI"),
    reason="TEST_MONGODB_URI not set -- skipping MongoDB integration tests.",
)

REQUIRES_CLICKHOUSE = pytest.mark.skipif(
    not os.getenv("TEST_CLICKHOUSE_HOST"),
    reason="TEST_CLICKHOUSE_HOST not set -- skipping ClickHouse integration tests.",
)
