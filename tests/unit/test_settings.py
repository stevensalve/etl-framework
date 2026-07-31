import pytest

from config.settings import load_settings
from utils.exceptions import ConfigurationError


def test_load_settings_uses_defaults_when_env_missing(monkeypatch):
    monkeypatch.delenv("DEFAULT_SELECT_BATCH_SIZE", raising=False)
    settings = load_settings()
    assert settings.default_select_batch_size == 10000
    assert settings.default_insert_batch_size == 1000


def test_load_settings_reads_int_env_var(monkeypatch):
    monkeypatch.setenv("DEFAULT_MAX_RETRIES", "7")
    settings = load_settings()
    assert settings.default_max_retries == 7


def test_load_settings_rejects_invalid_int(monkeypatch):
    monkeypatch.setenv("DEFAULT_MAX_RETRIES", "not-a-number")
    with pytest.raises(ConfigurationError):
        load_settings()
    monkeypatch.delenv("DEFAULT_MAX_RETRIES", raising=False)


def test_load_settings_reads_bool_env_var(monkeypatch):
    monkeypatch.setenv("DESTINATION_CLICKHOUSE_SECURE", "true")
    settings = load_settings()
    assert settings.destination_clickhouse_secure is True

    monkeypatch.setenv("DESTINATION_CLICKHOUSE_SECURE", "false")
    settings = load_settings()
    assert settings.destination_clickhouse_secure is False


def test_masked_summary_hides_secrets(monkeypatch):
    monkeypatch.setenv("SOURCE_MYSQL_PASSWORD", "super-secret-value")
    settings = load_settings()
    summary = settings.masked_summary()
    assert summary["source_mysql_password"] == "***MASKED***"
    assert "super-secret-value" not in str(summary)
