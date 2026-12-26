# 1. Recovery proof expires

**Status:** accepted, not built yet (weeks 5 to 8)

**Problem.** A backup that has never been restored is a guess. A restore that
worked six months ago says little about today, because the schema, the
configuration and the tools have all changed since.

**Decision.** Every app needs a recovery certificate. The nightly drill issues
one only after it rebuilds the app from Git and backups, and checks the data.
The certificate lasts 48 hours. With no valid certificate, the cluster refuses
new releases of that app.

**Why 48 hours.** The drill runs every 24 hours, so one failed night gives a
warning, and two in a row stop releases.

**What it costs.** A broken drill can block a good release. So running Pods are
never touched, only new releases are blocked, and there is a logged emergency
path for urgent fixes.
