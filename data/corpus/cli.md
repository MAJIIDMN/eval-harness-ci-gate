---
title: Command line
url: https://marlin.example/docs/cli/
---
# Command line

## Common commands

`marlin backup <path>` starts a one-off backup of a path. `marlin snapshots` lists snapshots, newest first. `marlin forget <snapshot-id>` removes one snapshot from the catalog.

## Exit codes

The command line tool exits with code 0 on success, code 3 when some files could not be read, and code 4 when the repository is locked by another process.

## Unlocking a repository

If a crashed job left a stale lock, run `marlin unlock`. A lock is considered stale after 30 minutes without a heartbeat.
