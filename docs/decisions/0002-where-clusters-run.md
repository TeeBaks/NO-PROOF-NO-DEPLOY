# 2. Where the clusters run

**Status:** accepted

| Cluster | Runs on | Lives for |
| --- | --- | --- |
| Main | AKS during the Azure credit, then local kind | weeks |
| Drill | kind inside a GitHub Actions job | minutes |

**Why the drill is not on AKS.** A free Azure account has 4 vCPUs per region and
can't ask for more. The main node uses 2 and an upgrade needs 2 spare, so there
is no room for a second cluster.

**What it costs.** kind has different storage and networking from AKS. The drill
proves that the backup, the manifests and the data are good. It does not prove
that Azure itself can be rebuilt, so week 11 tests that separately.
