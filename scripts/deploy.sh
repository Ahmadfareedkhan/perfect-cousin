#!/usr/bin/env bash
# Sends the code to one home and starts it. The home's own memory (data/) is never touched.
#   scripts/deploy.sh perfect-home
set -euo pipefail
export MSYS_NO_PATHCONV=1
sprite=$1; org=${FLY_ORG:-personal}; fly=${FLY:-fly}
cd "$(dirname "$0")/.."
pack=app-$sprite.tgz
tar --exclude=__pycache__ -czf "$pack" cousin web papers pyproject.toml uv.lock
"$fly" sprites file push -o "$org" -s "$sprite" "./$pack" /tmp/app.tgz > /dev/null
rm "$pack"
"$fly" sprites exec -o "$org" -s "$sprite" -- bash -c '
  set -e
  mkdir -p ~/app && cd ~/app && rm -rf cousin web papers && tar -xzf /tmp/app.tgz && uv sync --quiet --no-dev
  sprite-env service register http --port 8080 --protocol http --restart always --cwd /home/sprite/app -- /home/sprite/app/.venv/bin/python -m cousin > /dev/null
  sprite-env service register homework --port 8081 --protocol http --description "The cousin does homework here. Family only." > /dev/null
  sprite-env service restart http > /dev/null
  for i in $(seq 40); do curl -fs -o /dev/null http://localhost:8080/style.css && echo "$(hostname) is open" && exit 0; sleep .5; done
  sprite-env service logs http | tail -20; exit 1'
