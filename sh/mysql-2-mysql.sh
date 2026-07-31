#!/usr/bin/env bash
# MySQL to MySQL example launcher.
# Configure PYTHON_BIN if /usr/bin/python3 is not correct for your environment.
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT_DIR="${REPO_ROOT}/db-type-wise-scripts/mysql-2-mysql"

if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
    echo "ERROR: Python binary not found at ${PYTHON_BIN}. Set PYTHON_BIN to override." >&2
    exit 1
fi

mkdir -p "${REPO_ROOT}/logs"

# --- Dump example (initial / incremental) ---
# nohup "${PYTHON_BIN}" "${SCRIPT_DIR}/mysql_to_mysql_dump.py" \
#     --source_table_name student_master \
#     --destination_table_name student_master \
#     --primary_key id \
#     --primary_key_value 0 \
#     --limit 100000 \
#     --select_batch_size 10000 \
#     --insert_batch_size 1000 \
#     > /dev/null 2>&1 &

# --- Sync example (modified records) ---
# nohup "${PYTHON_BIN}" "${SCRIPT_DIR}/mysql_to_mysql_sync.py" \
#     --source_table_name student_master \
#     --destination_table_name student_master \
#     --primary_key id \
#     --modified_field_name modified_time \
#     --time_in_minutes 6 \
#     --select_batch_size 10000 \
#     --insert_batch_size 100 \
#     > /dev/null 2>&1 &

# --- Validation example (missing-record recovery) ---
# nohup "${PYTHON_BIN}" "${SCRIPT_DIR}/mysql_to_mysql_validation.py" \
#     --source_table_name student_master \
#     --destination_table_name student_master \
#     --primary_key id \
#     --date 2026-07-31 \
#     --datetime_field created_time \
#     --insert_batch_size 1000 \
#     --mysql_fetch_batch_size 1000 \
#     > /dev/null 2>&1 &

echo "Uncomment the example you want to run inside this script, then re-run it."
