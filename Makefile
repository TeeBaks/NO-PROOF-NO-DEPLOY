# Every kubectl command names its cluster, so a command never lands on the wrong one.
LOCAL := kind-npnd
AKS   := npnd-aks
TF    := terraform -chdir=infra/azure
TAG   ?= $(shell git rev-parse --short HEAD)

# Read only when a target needs them.
RG      = $(shell $(TF) output -raw resource_group)
CLUSTER = $(shell $(TF) output -raw cluster)
ACR     = $(shell $(TF) output -raw registry)
ACRNAME = $(shell $(TF) output -raw registry_name)

.PHONY: help test up deploy open sample smoke down az-check infra-up creds push deploy-aks smoke-aks aks-stop aks-start infra-down

help: ## list the commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-12s %s\n", $$1, $$2}'

test: ## run the unit tests
	cd app && python3 -m venv .venv && .venv/bin/pip -q install -r requirements-dev.txt && .venv/bin/python -m pytest -q

up: ## local: create the cluster
	kind get clusters | grep -qx npnd || kind create cluster --name npnd

deploy: ## local: build the app and deploy it
	docker build --build-arg APP_VERSION=dev -t returns:dev app
	kind load docker-image returns:dev --name npnd
	scripts/secret.sh $(LOCAL)
	kubectl --context $(LOCAL) apply -k k8s/overlays/local
	kubectl --context $(LOCAL) -n returns rollout restart deployment/returns

open: ## local: show the app at http://localhost:8080 (Ctrl+C stops it)
	kubectl --context $(LOCAL) -n returns port-forward service/returns 8080:80

sample: ## local: load made-up data (needs "make open" in another terminal)
	curl -fsS -F file=@app/sample_returns.csv http://localhost:8080/import

smoke: ## local: kill the database and prove the data survived
	scripts/smoke.sh $(LOCAL)

down: ## local: delete the cluster
	kind delete cluster --name npnd

az-check: ## azure: check account, vCPU limit and VM size
	scripts/azure-check.sh

infra-up: ## azure: create the registry and AKS cluster
	$(TF) init
	$(TF) apply

creds: ## azure: connect kubectl to AKS
	az aks get-credentials -g $(RG) -n $(CLUSTER) --context $(AKS) --overwrite-existing

push: ## azure: build for Intel/AMD nodes and push to the registry
	az acr login -n $(ACRNAME)
	docker buildx build --platform linux/amd64 --build-arg APP_VERSION=$(TAG) -t $(ACR)/returns:$(TAG) --push app
	scripts/set-aks-image.sh $(ACR) $(TAG)

deploy-aks: ## azure: deploy to AKS
	scripts/secret.sh $(AKS)
	kubectl --context $(AKS) apply -k k8s/overlays/aks

smoke-aks: ## azure: kill the database and prove the data survived
	scripts/smoke.sh $(AKS)

aks-stop: ## azure: stop the nodes to save credit
	az aks stop -g $(RG) -n $(CLUSTER)

aks-start: ## azure: start the nodes again
	az aks start -g $(RG) -n $(CLUSTER)

infra-down: ## azure: delete everything
	$(TF) destroy
