#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [[ ! -f .env ]]; then
 pw=$(openssl rand -hex 24)
 view=$(openssl rand -hex 32)
 printf 'DASH_PASSWORD=%s\nVIEW_KEY=%s\nBIND_IP=127.0.0.1\nDAILY_LIMIT=5\nGMAIL_USER=\n' "$pw" "$view" > .env
fi
mkdir -p data control private
chmod 700 control private
chown 10001:10001 control private
chown 10001:10001 data
chmod 700 data
if [[ -n ${1:-} ]]; then
 [[ -f "$1" && ! -e data/state.json && ! -e control/enabled ]] || { echo 'Need source state.json and an empty installation'; exit 1; }
 python3 - "$1" <<'PY'
import json,sys
s=json.load(open(sys.argv[1]))
assert isinstance(s.get('requests'),dict) and isinstance(s.get('brokers'),dict)
print('Importing',len(s['requests']),'requests')
PY
 install -m 600 -o 10001 -g 10001 "$1" data/state.json
fi
docker compose up -d --build --wait web
echo 'Dashboard http://127.0.0.1:8790 (admin). Password is DASH_PASSWORD in .env.'
