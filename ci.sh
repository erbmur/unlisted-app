#!/usr/bin/env bash
set -euo pipefail
version=$(cat VERSION)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
python3 -m compileall -q app *.py
for script in *.sh; do bash -n "$script"; done
node --check app/desk.js
python3 demo.py
git diff --exit-code --stat -- Unlisted-Demo.html
node test-demo.cjs
if command -v google-chrome >/dev/null; then python3 test-browser.py; fi
export DASH_PASSWORD=$(openssl rand -hex 32)
export VIEW_KEY=$(openssl rand -hex 32)
for file in compose.yaml compose.registry.yaml; do
  docker compose --profile mail -f "$file" config --quiet
done
docker build --platform linux/amd64 --provenance=false --progress=plain --label org.opencontainers.image.source=https://github.com/erbmur/unlisted-app \
  --label org.opencontainers.image.revision="$(git rev-parse HEAD)" \
  --label org.opencontainers.image.version="$version" -t unlisted:test .
# Exercise the final image in isolation with temporary, empty campaign mounts.
cid=$(docker run -d --network none --read-only --tmpfs /tmp \
  --tmpfs /data:uid=10001,gid=10001,mode=0700 \
  --tmpfs /control:uid=10001,gid=10001,mode=0700 \
  --tmpfs /private:uid=10001,gid=10001,mode=0700 \
  -e DASH_PASSWORD -e VIEW_KEY unlisted:test)
trap 'docker rm -f "$cid" >/dev/null' EXIT
for i in {1..30}; do
  if docker exec "$cid" python -c 'import urllib.request,json,sys; d=json.load(urllib.request.urlopen("http://127.0.0.1:8787/health",timeout=3));assert d["ok"] and d["version"]==sys.argv[1]' "$version" 2>/dev/null; then
    echo "Healthy Unlisted $version"
    exit 0
  fi
  sleep 1
done
docker logs "$cid"
exit 1
