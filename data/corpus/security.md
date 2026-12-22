---
title: Security
url: https://marlin.example/docs/security/
---
# Security

## Reporting a vulnerability

Report vulnerabilities to security@marlin.example. The team answers within 3 working days and publishes an advisory for every confirmed issue.

## API tokens

API tokens are scoped to one agent and expire after 90 days. An admin can revoke a token at any time in the web console.

## Telemetry

Marlin sends no telemetry by default. Anonymous usage statistics are sent only when `telemetry = true` is set in the config file.
