---
title: Limits
url: https://marlin.example/docs/limits/
---
# Limits

## File and path limits

The largest single file Marlin can back up is 4 TiB. Paths longer than 4096 bytes are skipped and listed in the job report.

## Agents per server

One Marlin server can manage up to 250 agents. Larger fleets should run several servers that share one storage backend.

## API rate limit

The agent API accepts 600 requests per minute per API token. Requests above the limit get HTTP status 429.
