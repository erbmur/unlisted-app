#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
case "${1:-}" in
 init)
   [[ $EUID == 0 ]] || { echo 'Use sudo for init on a rootful Linux Docker host.'; exit 1; }
   for path in .env compose.yaml compose.override.yaml data control private; do
     [[ ! -e "$path" && ! -L "$path" ]] || { echo "Existing $path detected. Use an empty deployment directory."; exit 1; }
   done
   test -s compose.registry.yaml
   docker compose version
   pw=$(openssl rand -hex 24)
   view=$(openssl rand -hex 32)
   cp compose.registry.yaml compose.yaml
   printf 'DASH_PASSWORD=%s\nVIEW_KEY=%s\nBIND_IP=127.0.0.1\nDAILY_LIMIT=5\n' "$pw" "$view" > .env
   install -d -o 10001 -g 10001 -m 700 data private control
   docker compose pull web
   docker compose up -d --wait web
   echo 'Open http://127.0.0.1:8790 and sign in as admin with DASH_PASSWORD from .env.'
   ;;
 activate)
   docker compose exec -T web python activate.py
   docker compose --profile mail up -d --no-build --wait
   echo 'Inspect Automation for a successful inbox sync before enabling delivery.'
   ;;
 *) echo 'Use init in a new folder or activate after completing Settings.'; exit 1;;
esac
