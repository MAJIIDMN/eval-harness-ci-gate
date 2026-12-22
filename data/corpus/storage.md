---
title: Storage backends
url: https://marlin.example/docs/storage/
---
# Storage backends

## Supported backends

Marlin can store backups on a local disk, over SFTP, or in any S3-compatible object store. Azure Blob Storage is supported through its S3 compatibility layer only.

## Chunking and deduplication

Files are split into content-defined chunks with an average size of 1 MiB. Identical chunks are stored once per repository, which deduplicates data across all hosts that share it.

## Upload limits

Uploads to S3 use multipart uploads with a part size of 16 MiB. The `upload_limit_kbps` setting caps upload bandwidth per job; the default is no limit.
