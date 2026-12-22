---
title: Install
url: https://marlin.example/docs/install/
---
# Install

## Requirements

Marlin needs a 64-bit Linux or macOS host with at least 512 MB of free memory. Windows hosts are not supported. The server binary requires glibc 2.31 or newer on Linux.

## Install the server

Run `curl -fsSL https://marlin.example/get | sh` to install the latest stable release into `/usr/local/bin/marlin`. Package users can run `apt install marlin-backup` after adding the Marlin apt repository.

## First start

Start the server with `marlin serve`. The web console listens on port 7420 by default, and the agent API listens on port 7421. On first start Marlin creates an admin account and prints a one-time setup code that expires after 15 minutes.
