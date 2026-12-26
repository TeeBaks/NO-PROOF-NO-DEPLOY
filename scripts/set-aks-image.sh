#!/usr/bin/env bash
# Writes the AKS overlay so it points at one exact image. Commit the result:
# from week 2, Argo CD deploys whatever this file says.
set -euo pipefail
registry="${1:?usage: set-aks-image.sh REGISTRY TAG}"
tag="${2:?usage: set-aks-image.sh REGISTRY TAG}"
cd "$(dirname "$0")/.."
cat > k8s/overlays/aks/kustomization.yaml <<YAML
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
images:
  - name: returns
    newName: ${registry}/returns
    newTag: "${tag}"
YAML
echo "k8s/overlays/aks now uses ${registry}/returns:${tag}"
