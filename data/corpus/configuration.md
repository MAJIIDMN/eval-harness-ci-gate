---
title: Configuration
url: https://marlin.example/docs/configuration/
---
# Configuration

## Config file

Marlin reads its settings from `/etc/marlin/marlin.toml`. You can point to another file with the `--config` flag or the `MARLIN_CONFIG` environment variable. Environment variables take precedence over values in the config file.

## Data directory

The data directory defaults to `/var/lib/marlin`. It holds the catalog database, the local chunk cache and the server logs. Set `data_dir` in the config file to move it.

## Log level

The `log_level` setting accepts `error`, `warn`, `info` and `debug`. The default log level is `info`. Logs rotate daily and Marlin keeps the last 14 log files.
