#!/bin/bash
set -euo pipefail
umask 077
src=$(cd "$(dirname "$0")" && pwd)
cd "$src/../broker-desk"
grep -q 'image: unlisted:0.24.1$' compose.yaml || { echo 'Upgrade first'; exit 1; }
[[ -s private/gmail-key && -s private/admin.json && -s control/checked.json && ! -e control/cutover && ! -e control/enabled ]] || { echo 'Need a locked preview and verified Gmail.'; exit 1; }
python3 "$src/migrate.py"
case "$1" in
 check) echo 'State check passed. No changes. Apply requires FDB down and paused.'; exit 0;;
 apply) ;;
 *) echo 'Choose check or apply'; exit 1;;
esac
offline(){
 local ids
 ids=$(cd ../fdb && docker compose ps -aq)
 [[ -z "$ids" && -d ../fdb/b-control && ! -e ../fdb/b-control/enabled ]] || { echo 'Pause FDB and run docker compose down in fdb first.'; return 1; }
}
offline
ids=$(docker compose --profile mail ps -aq worker)
test -z "$ids" || { echo 'Unexpected worker. Aborting.'; exit 1; }
backup=$(mktemp -d "$PWD/../unlisted-cutover-XXXXXXXX")
echo "Private rollback backup $backup"
docker compose stop web
trap 'docker compose up -d --no-build --no-deps web' ERR
tar -cpf "$backup/preview.tar" data control private .env compose.yaml
tar -C ../fdb -cpf "$backup/source.tar" data b-control
mkdir -p "$backup/stage/data"
python3 "$src/migrate.py" "$backup/stage"
outbox="$PWD/../fdb/data/outbox"
(cd "$backup/stage" && python3 "$src/import-letters.py" "$outbox")
offline
rollback(){
 trap - ERR
 docker compose --profile mail down
 mv data "$backup/interrupted-data"
 mv control "$backup/interrupted-control"
 tar -xpf "$backup/preview.tar" data control
 docker compose up -d --no-build --no-deps web
}
trap rollback ERR
for f in state.json state.bak; do
 install -o 10001 -g 10001 -m 600 "$backup/stage/data/state.json" "data/$f"
done
rm -f control/{run,sync,listening,heartbeat,receive-off,master-paused}
install -o 10001 -g 10001 -m 600 /dev/null control/cutover
docker compose --profile mail up -d --no-build --wait web worker
for i in {1..30}; do [[ ! -e control/heartbeat ]] || break; sleep 1; done
test -e control/heartbeat
trap - ERR
echo 'Unlisted is live with inbox monitoring only. Leave FDB down. Check Automation before enabling sending.'
