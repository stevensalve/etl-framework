#!/usr/bin/env bash
# Generic validation runner: pick a script path and pass CLI args through.
# Usage: ./run-validation-example.sh <path-to-validation-script> [-- extra args...]
set -euo pipefail
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3}"

if [ "$#" -lt 1 ]; then
    echo "Usage: $0 <path-to-validation-script.py> [script args...]" >&2
    exit 1
fi

SCRIPT_PATH="$1"
shift || true

if [ ! -f "${SCRIPT_PATH}" ]; then
    echo "ERROR: Script not found: ${SCRIPT_PATH}" >&2
    exit 1
fi

nohup "${PYTHON_BIN}" "${SCRIPT_PATH}" "$@" > /dev/null 2>&1 &
echo "Started with PID $!"
