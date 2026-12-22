---
title: Retention
url: https://marlin.example/docs/retention/
---
# Retention

## Default policy

Without a retention policy, Marlin keeps every snapshot for 30 days. Snapshots older than that are pruned by the nightly cleanup job.

## Grandfather-father-son

A retention policy can keep daily, weekly and monthly snapshots. The policy `keep_daily = 7, keep_weekly = 4, keep_monthly = 12` keeps a year of monthly snapshots.

## Legal hold

A snapshot under legal hold is never pruned, even when it is older than the retention policy. Only an admin can place or release a legal hold.
