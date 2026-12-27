#!/usr/bin/env bash
# The first, smallest recovery proof: load made-up data, kill the database Pod,
# and show that every month is still there and unchanged.
set -euo pipefail
cd "$(dirname "$0")/.."
ctx="${1:?usage: smoke.sh KUBE_CONTEXT}"
port="${PORT:-18080}"
url="http://127.0.0.1:${port}"
k() { kubectl --context "$ctx" -n returns "$@"; }

wait_ready() {
  for _ in $(seq 60); do
    # If our own connection died, anything that answers is the wrong app.
    kill -0 "$forward" 2>/dev/null || { echo "FAIL: the connection to $ctx stopped" >&2; return 1; }
    if curl -fsS -m 5 "$url/readyz" >/dev/null 2>&1; then return 0; fi
    sleep 2
  done
  echo "FAIL: the app was not ready after 2 minutes" >&2
  return 1
}

echo "Testing cluster: $ctx"
k rollout status statefulset/returns-db --timeout=180s
k rollout status deployment/returns --timeout=180s

# Never test through a connection that something else left open.
if (exec 3<>"/dev/tcp/127.0.0.1/${port}") 2>/dev/null; then
  echo "FAIL: port $port is already in use. Find it with: lsof -nP -iTCP:$port -sTCP:LISTEN" >&2
  exit 1
fi
# Call kubectl directly, not through k(), so that kill stops kubectl itself.
kubectl --context "$ctx" -n returns port-forward service/returns "${port}:80" >/dev/null &
forward=$!
trap 'kill "$forward" 2>/dev/null || true' EXIT
wait_ready

curl -fsS -F "file=@app/sample_returns.csv" "$url/import"

before=$(curl -fsS "$url/proof")
printf 'before:\n%s\n\n' "$before"
case "$before" in
  "months: 0"*) echo "FAIL: there is no data to protect" >&2; exit 1 ;;
  "months: "*"fingerprint: "*) ;;
  *) echo "FAIL: that is not a proof" >&2; exit 1 ;;
esac

started=$(date +%s)
k delete pod returns-db-0
k rollout status statefulset/returns-db --timeout=180s
wait_ready
after=$(curl -fsS "$url/proof" || true)
printf 'after:\n%s\n\n' "$after"

if [ "$before" = "$after" ]; then
  echo "PASS on $ctx: same months, same totals, same fingerprint. Back in $(( $(date +%s) - started )) seconds."
else
  echo "FAIL: the data changed" >&2
  exit 1
fi
