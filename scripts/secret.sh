#!/usr/bin/env bash
# Creates the database password once. It never goes into Git.
set -euo pipefail
ctx="${1:?usage: secret.sh KUBE_CONTEXT}"
k() { kubectl --context "$ctx" "$@"; }
k apply -f "$(dirname "$0")/../k8s/base/namespace.yaml"
if k -n returns get secret returns-db >/dev/null 2>&1; then
  echo "secret returns-db already exists: left alone"
else
  k -n returns create secret generic returns-db --from-literal=password="$(openssl rand -hex 24)"
fi
