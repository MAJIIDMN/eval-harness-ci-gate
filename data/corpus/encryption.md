---
title: Encryption
url: https://marlin.example/docs/encryption/
---
# Encryption

## Algorithms

Marlin encrypts every chunk with AES-256-GCM before it leaves the host. Chunk names are derived with HMAC-SHA256, so the storage backend never sees file names.

## Repository password

The repository key is derived from your password with Argon2id. A repository password must be at least 12 characters long. Marlin cannot recover a lost repository password.

## Key rotation

Run `marlin key rotate` to create a new repository key. Old snapshots stay readable because the old key is kept, wrapped by the new one.
