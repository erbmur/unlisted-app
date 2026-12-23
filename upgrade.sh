#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
cd "$src/../broker-desk"
[[ -s .env && -s private/admin.json && ! -e control/cutover && ! -e control/enabled ]] || { echo 'Expected a configured, locked preview.'; exit 1; }
if grep -q 'image: unlisted:0.23.0$' compose.yaml; then echo 'Already upgraded.'; exit 0; fi
grep -q 'image: unlisted:0.2.2$' compose.yaml
sha256sum -c "$src/original.sha256"
test ! -e app/automation.py
ids=$(docker compose --profile mail ps -aq worker)
test -z "$ids" || { echo 'Remove the old preview worker first.'; exit 1; }
backup=$(mktemp -d "$PWD/../unlisted-code-XXXXXXXX")
cp -a app compose.yaml README.md Dockerfile .dockerignore "$backup/"
echo "Code backup $backup"
rollback(){
 trap - ERR
 cp -a "$backup"/{app,compose.yaml,README.md,Dockerfile,.dockerignore} .
 rm -f app/automation.py app/activate.py app/icon.svg
 docker compose up -d --no-deps --no-build web
}
trap rollback ERR
cp "$src"/app/{*.py,desk.js,index.html,style.css,icon.svg} app/
chmod 644 app/{*.py,desk.js,index.html,style.css,icon.svg}
cp "$src"/{README.md,Dockerfile,.dockerignore,LICENSE} .
sed -i 's/image: unlisted:0[.]2[.]2$/image: unlisted:0.23.0/' compose.yaml
docker compose build web
docker compose up -d --no-deps --no-build --wait web
trap - ERR
echo 'Unlisted 0.23.0 ready in preview. No worker started.'
