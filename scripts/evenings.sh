#!/usr/bin/env bash
# Fly.io wakes the cousin's Sprite every evening at 8:00 pm in Lahore. He leaves a voicemail and goes back to sleep.
set -euo pipefail
export MSYS_NO_PATHCONV=1
"${FLY:-fly}" sprites automations create -o "${FLY_ORG:-personal}" perfect-cousin evening --cron '0 20 * * *' --timezone Asia/Karachi \
  --exec --timeout 5m --after sleep_if_woken -- /bin/sh -c 'cd /home/sprite/app && .venv/bin/python -m cousin.evening >> data/evenings.log 2>&1'
