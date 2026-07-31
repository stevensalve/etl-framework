# 03. Operations Runbook

## Pre-Run Checks

```bash
python3 scripts/validate_environment.py --check all
python3 scripts/check_connections.py --target all
df -h "$LOG_BASE_PATH"    # confirm disk space for logs
```

## Starting a Job

Use the relevant script under `sh/`, or invoke a `db-type-wise-scripts/`
entry point directly with `nohup ... &`. Always confirm the destination
table and `--limit`/`--time_in_minutes` before running against
production data.

## Monitoring Logs

```bash
tail -f logs/$(date +%d-%b-%Y)/<job_name>_<timestamp>.log
python3 scripts/scan_logs_for_errors.py --last-days 1
```

## Verifying Completion

Every job logs a "FINAL EXECUTION SUMMARY" block (see
`core/result_summary.py`) with fetched/inserted/updated/skipped/failed
counts and a `status` field. Exit code `0` means success; `1` means
failure. Grep for `FINAL EXECUTION SUMMARY` in the log file to jump
straight to it.

## Stopping a Job Safely

Send `SIGTERM` to the process (`kill <pid>`, not `kill -9`) so the
current batch can finish and commit before exit. The lock file is only
released in a `finally` block, so an unclean kill may leave a stale lock
— see "Lock Handling" below.

## Restarting

Dump jobs resume automatically from the last saved checkpoint (or the
destination's `MAX(primary_key)` if no checkpoint exists) unless you
pass `--primary_key_value` explicitly, which always takes precedence.
Sync and validation jobs are idempotent and safe to simply re-run.

## Checkpoint Recovery

Checkpoints live under `<LOCK_BASE_PATH>/etl_checkpoints/<job_key>.checkpoint.json`.
Inspect with:

```bash
cat /tmp/etl_checkpoints/mysql_to_mysql_dump_student_master_to_student_master.checkpoint.json
```

Never edit a checkpoint file by hand while a job might be running.

## Lock Handling

Lock files live at `<LOCK_BASE_PATH>/<job_key>.lock` and contain
`pid|start_time`. If a job appears stuck:

```bash
cat /tmp/mysql_to_mysql_dump_student_master_to_student_master.lock
ps -p <pid>   # confirm whether that process is actually still running
```

The framework never auto-removes a lock based on age alone — only
remove a lock file manually after confirming the recorded PID is not
running.

## Disk-Space Monitoring

Logs rotate at 20MB × 5 files per job execution, but many job executions
across many days can still accumulate. Add `logs/` cleanup to your own
retention/cron process; this is a documented manual step, not an
automated one in the MVP.

## Common Operational Commands

```bash
make test                                   # sanity-check the codebase
python3 scripts/generate_sample_config.py --output .env.staging
python3 scripts/check_connections.py --target mysql_source
```
