#!/usr/bin/env bash
# Run before terraform apply: right account, enough vCPUs, and an allowed VM size?
set -euo pipefail
location="${1:-canadacentral}"
size="${2:-Standard_D2s_v7}"

az account show --query "{subscription:name, user:user.name, state:state}" -o table
echo
echo "vCPU use and limits in ${location}:"
az vm list-usage -l "$location" -o table | grep -Ei 'CurrentValue|Total Regional vCPUs|DSv7' || true
echo
echo "Checking ${size} (takes up to a minute)..."
found=$(az vm list-skus -l "$location" --size "$size" --resource-type virtualMachines \
  --query "[?length(restrictions)==\`0\`].name" -o tsv)
if [ -n "$found" ]; then
  echo "OK: ${size} is allowed in ${location}"
else
  echo "NOT ALLOWED: ${size} in ${location}. Choose another 2 vCPU, 8 GB size and set node_size in terraform.tfvars" >&2
  exit 1
fi
