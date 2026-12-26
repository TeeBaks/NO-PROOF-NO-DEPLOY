#!/usr/bin/env bash
# Local recovery drill: back up, lose the disk, restore, compare.
set -euo pipefail; cd "$(dirname "$0")/.."
k() { kubectl --context kind-npnd -n returns "$@"; }
url=http://localhost:8080

echo "1. Back up and check the backup"
curl -fsS "$url/proof" > private/before.txt
k exec returns-db-0 -- pg_dump -U returns -d returns --clean --if-exists > private/backup.sql
grep -q "Demo" private/backup.sql || { echo "STOP: the backup is empty"; exit 1; }

SECONDS=0
echo "2. Lose the disk"
k scale statefulset returns-db --replicas=0
k delete pvc data-returns-db-0
k scale statefulset returns-db --replicas=1
k rollout status statefulset/returns-db --timeout=180s

echo "3. Wait for the empty database, then restore"
for _ in {1..90}; do curl -fs -m 5 "$url/readyz" > /dev/null && break; sleep 1; done
k exec -i returns-db-0 -- psql -U returns -d returns -q -v ON_ERROR_STOP=1 < private/backup.sql > /dev/null

echo "4. Compare"
curl -fsS "$url/proof" > private/after.txt
if diff private/before.txt private/after.txt; then
  echo "PASS: fully recovered in $SECONDS seconds"
else
  echo "FAIL: the data does not match"; exit 1
fi
