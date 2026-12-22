---
title: Notifications
url: https://marlin.example/docs/notifications/
---
# Notifications

## Channels

Marlin can send notifications by email, to a Slack incoming webhook, or to any HTTP webhook. Email needs an SMTP server set in the `[smtp]` section of the config file.

## When notifications are sent

By default Marlin notifies only when a job fails. Set `notify_on = "always"` to also get a message for every successful job.

## Webhook retries

A failed webhook delivery is retried 5 times with exponential backoff, starting at 30 seconds. After the last retry the event is written to the server log.
