# 06. Configuration Reference

All variables are read once by `config/settings.py`. No other module
calls `os.getenv()` directly.

| Variable | Purpose | Default |
|---|---|---|
| `APP_ENV` | Environment label (development/staging/production) | `development` |
| `LOG_BASE_PATH` | Root folder for date-wise logs | `./logs` |
| `LOCK_BASE_PATH` | Root folder for lock files and checkpoints | `/tmp` |
| `LOG_LEVEL` | Default log level | `INFO` |
| `SOURCE_MYSQL_HOST` / `_PORT` / `_USER` / `_PASSWORD` / `_DATABASE` / `_CHARSET` / `_CONNECT_TIMEOUT` | Source MySQL connection | — |
| `DESTINATION_MYSQL_HOST` / `_PORT` / `_USER` / `_PASSWORD` / `_DATABASE` / `_CHARSET` / `_CONNECT_TIMEOUT` | Destination MySQL connection | — |
| `SOURCE_MONGODB_URI` | Full Mongo connection URI | — |
| `SOURCE_MONGODB_DATABASE` | Mongo database name | — |
| `SOURCE_MONGODB_CONNECT_TIMEOUT_MS` | Mongo connect timeout (ms) | `10000` |
| `DESTINATION_CLICKHOUSE_HOST` / `_PORT` / `_USERNAME` / `_PASSWORD` / `_DATABASE` | ClickHouse connection | — |
| `DESTINATION_CLICKHOUSE_SECURE` | Use TLS (`true`/`false`) | `false` |
| `DESTINATION_CLICKHOUSE_CONNECT_TIMEOUT` | Connect timeout (seconds) | `10` |
| `DEFAULT_SELECT_BATCH_SIZE` | Fallback fetch batch size | `10000` |
| `DEFAULT_INSERT_BATCH_SIZE` | Fallback insert batch size | `1000` |
| `DEFAULT_SYNC_MINUTES` | Fallback sync window | `60` |
| `DEFAULT_MAX_RETRIES` | Retry attempts for transient errors | `3` |
| `DEFAULT_RETRY_DELAY_SECONDS` | Initial retry delay | `5` |
| `DEFAULT_JOB_TIMEOUT_SECONDS` | Reserved for future job-level timeout enforcement | `3600` |

## Validation Rules

- Numeric variables that are set but not valid integers raise
  `ConfigurationError` immediately (fail fast) rather than silently
  falling back to a default.
- Boolean variables accept `1/0`, `true/false`, `yes/no`, `on/off`
  (case-insensitive).
- Secrets (`*_PASSWORD`, `SOURCE_MONGODB_URI`) are never printed; use
  `Settings.masked_summary()` if you need to log the loaded
  configuration for debugging.

## Per-Environment Setup

Use `python3 scripts/generate_sample_config.py --output .env.staging` to
create a starter file per environment, then load the correct one via
your process manager or `export $(cat .env.staging | xargs)` before
running a job — the framework code itself never changes between
environments.
