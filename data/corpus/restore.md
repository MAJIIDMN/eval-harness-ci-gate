---
title: Restore
url: https://marlin.example/docs/restore/
---
# Restore

## Restore files

Run `marlin restore <snapshot-id> --target /restore/path` to restore a snapshot into a folder. Marlin never overwrites existing files unless you add `--overwrite`.

## Restore a single file

Use `--include` with a glob pattern, for example `--include "home/ana/*.pdf"`, to restore only matching files.

## Verify a restore

Run `marlin check --read-data` to read back every chunk and compare its checksum. A full check downloads all data, so it can take hours on large repositories.
