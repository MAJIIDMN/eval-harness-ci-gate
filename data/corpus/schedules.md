---
title: Schedules
url: https://marlin.example/docs/schedules/
---
# Schedules

## Backup schedules

A backup schedule uses standard five-field cron syntax, for example `0 2 * * *` for every night at 02:00. Schedules run in the server's local time zone unless the schedule sets `timezone`.

## Missed runs

If the server was offline when a schedule was due, Marlin starts the missed backup within 10 minutes after it comes back. Only the most recent missed run is started; older missed runs are skipped.

## Concurrent jobs

By default Marlin runs at most 4 backup jobs at the same time. Set `max_parallel_jobs` to change this limit.
