"""
Integration test scaffolding: MongoDB to MySQL.

Requires TEST_MONGODB_URI and TEST_MYSQL_HOST to be set; otherwise all
tests in this file are skipped. Uses examples/sample_mongodb_documents.json
as seed data and examples/sample_mysql_tables.sql for the destination
schema.
"""

import pytest

from tests.integration.conftest import REQUIRES_MONGODB, REQUIRES_MYSQL


@REQUIRES_MONGODB
@REQUIRES_MYSQL
def test_dump_migrates_documents_with_default_field_mapping():
    """
    Expected flow:
    1. Insert the sample documents from
       examples/sample_mongodb_documents.json into a test collection.
    2. Run the mongodb_to_mysql_dump.py script (or
       core.dump_job.run_dump_job directly) against a test MySQL table.
    3. Assert each document's `_id` was stringified into the configured
       primary key column and other fields copied across correctly.
    """
    pytest.skip("Implement against your own disposable MongoDB + MySQL test databases.")


@REQUIRES_MONGODB
@REQUIRES_MYSQL
def test_sync_picks_up_recently_modified_documents():
    pytest.skip("Implement against your own disposable MongoDB + MySQL test databases.")


@REQUIRES_MONGODB
@REQUIRES_MYSQL
def test_validation_recovers_documents_missing_from_mysql():
    pytest.skip("Implement against your own disposable MongoDB + MySQL test databases.")
