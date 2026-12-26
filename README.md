# No Proof, No Deploy

A Kubernetes platform that refuses to release an app unless that app has
recently proved it can recover from disaster.

> **Status: week 1 of 12.** Working now: the trading returns app, a local cluster, an AKS
> cluster built by Terraform, and a first recovery test. The nightly drill,
> certificates and release gate come later. See the table below.

## The idea

Most teams have backups. Few restore them often enough to trust them. Here, proof
of recovery works like a TLS certificate: it expires. Every night a drill rebuilds
the app from Git and backups, checks the data, and signs a certificate. When the
certificate runs out, new releases stop.

## Try it on your computer

You need Docker, `kind`, `kubectl` and `make`.

    make up        # create a local cluster
    make deploy    # build and deploy the app
    make open      # see it at http://localhost:8080
    make smoke     # kill the database, then prove the data survived

## Run it on Azure

You also need `az` and `terraform`, and to be signed in with `az login`.

    make az-check      # right account, enough vCPUs, allowed VM size
    make infra-up      # registry and AKS cluster
    make creds
    git add -A && git commit -m "..."    # images are tagged with the commit
    make push
    make deploy-aks
    make smoke-aks
    make aks-stop      # stop paying for nodes when you finish for the day

`make infra-down` deletes everything.

## The app

It records the gain or loss and the interest charged for each account and month,
and shows the totals. A loss is stored with a minus sign, because a database does
not see red text. All data in this repo is made up.

## How the app proves its data

`GET /proof` returns the number of months, the totals and a fingerprint of every
row. The totals are for people. The fingerprint is for the drill: two mistakes can
cancel out and leave the same total, but they still change the fingerprint.

## Progress

| Weeks | Result | Done |
| --- | --- | --- |
| 1 | App on a local cluster and on AKS | |
| 2 | Pipeline with no stored passwords, Argo CD | |
| 3 | Velero backups to Azure Blob Storage | |
| 4 | Azure cluster deleted, app rebuilt elsewhere from backup | |
| 5 to 7 | Nightly drill, checker, signed certificate | |
| 8 | Release gate and emergency path | |
| 9 to 10 | Dashboards, alerts, failure tests | |
| 11 to 12 | Rebuild on Azure, demo | |

Design decisions are in [docs/decisions](docs/decisions).
