# Synthetic payment service incident runbook

This runbook is original synthetic project data for local retrieval tests.
It is labeled `Apache-2.0` for this project. All names, numbers, and incidents
are fictional.

## Database connection pool exhaustion

If the payment API returns HTTP 503 while its database is reachable, inspect
pool saturation, active connection count, acquisition wait time, and database
connection limits. A pool at its configured maximum with increasing wait time
supports a connection-pool exhaustion hypothesis. Compare application demand
with the database connection limit before changing either setting. Do not infer
that restarting the service fixes the underlying capacity constraint.

## Deployment readiness checks

After a deployment, compare readiness probe failures, rollout timestamps, and
instance counts. Keep new instances out of service until readiness succeeds.
If readiness fails only during startup, inspect initialization timeouts and the
readiness check's dependencies before changing traffic routing. A deployment
correlation alone does not establish that the release caused the incident.

## Dependency outage

When the payment API returns HTTP 503 and a required upstream dependency is
unavailable, inspect the dependency's status, request timeout, and recent error
rate. Distinguish connection failures from application errors using the
recorded response class. Report the dependency as a hypothesis only when the
incident evidence includes a matching failure; otherwise request the missing
upstream status or request trace.
