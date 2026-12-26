#!/usr/bin/env bash
# One computer becomes two. Copies perfect-home into perfect-cousin and lets him start on the promises.
set -euo pipefail
export MSYS_NO_PATHCONV=1
org=${FLY_ORG:-personal}; fly=${FLY:-fly}

checkpoint=$("$fly" sprites checkpoint create -o "$org" -s perfect-home --comment "the day the promises were made" | grep -oE '\bv[0-9]+\b' | head -1)
at=$(date -u +%Y-%m-%dT%H:%M:%S+00:00); start=$(date +%s.%N)
"$fly" sprites fork -o "$org" perfect-home --checkpoint "$checkpoint" --name perfect-cousin > /dev/null
seconds=$(awk "BEGIN{printf \"%.1f\", $(date +%s.%N) - $start}")
echo "born at $at from checkpoint $checkpoint in $seconds seconds"

# A copy does not inherit the spending limit or the public address, so set both now.
"$fly" sprites spend-limit set perfect-cousin 2.00 -o "$org" | cut -c1-60
"$fly" sprites config update -o "$org" perfect-cousin --url-auth public > /dev/null
"$fly" sprites exec -o "$org" -s perfect-cousin -- bash -c "cd ~/app && .venv/bin/python -m cousin.setup born $at $seconds $checkpoint"
