-- Sample ClickHouse destination tables, compatible with the MySQL
-- sample tables in sample_mysql_tables.sql.
--
-- `_dw_time` is the version column used by the sync scripts under
-- db-type-wise-scripts/mysql-2-clickhouse/. ReplacingMergeTree keeps the
-- row with the highest `_dw_time` per ORDER BY key once background
-- merges run. Query with FINAL (or an argMax-based query) if you need
-- the guaranteed-latest row before a merge has happened.
--
-- ON CLUSTER usage is shown only as a documented example below -- the
-- framework itself never assumes a distributed/replicated table.

CREATE TABLE IF NOT EXISTS city_master
(
    id           UInt64,
    city_code    String,
    city_name    String,
    state_name   String,
    country_name String,
    status       UInt8,
    created_time DateTime,
    modified_time DateTime,
    _dw_time     DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(_dw_time)
ORDER BY id;

CREATE TABLE IF NOT EXISTS category_master
(
    id            UInt64,
    category_code String,
    category_name String,
    description   Nullable(String),
    status        UInt8,
    created_time  DateTime,
    modified_time DateTime,
    _dw_time      DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(_dw_time)
ORDER BY id;

CREATE TABLE IF NOT EXISTS student_master
(
    id            UInt64,
    student_code  String,
    first_name    String,
    last_name     String,
    email         String,
    city_id       Nullable(UInt64),
    category_id   Nullable(UInt64),
    status        UInt8,
    created_time  DateTime,
    modified_time DateTime,
    _dw_time      DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(_dw_time)
ORDER BY id;

-- Example only -- illustrates ON CLUSTER syntax for a replicated setup.
-- Do not run this unless your ClickHouse deployment actually has a
-- cluster named 'my_cluster' configured.
--
-- CREATE TABLE IF NOT EXISTS student_master ON CLUSTER my_cluster
-- (
--     id UInt64,
--     ...
-- )
-- ENGINE = ReplicatedReplacingMergeTree(
--     '/clickhouse/tables/{shard}/student_master', '{replica}', _dw_time
-- )
-- ORDER BY id;
