# Redis Configurations

## Purpose

Redis Enterprise configuration determines how the cluster behaves for networking, memory management, persistence, shard placement, security, logging, and runtime operations. Correct configuration is essential for stability, performance, and recoverability.

## Scope

This chapter explains the main Redis Enterprise configuration areas and how administrators should review them before production use.

It focuses on:

- what the important cluster and database settings do
- what values or behaviors should be validated
- how to inspect effective runtime configuration safely

## Configuration Sources

Redis Enterprise configuration is typically managed through:

- the Cluster Manager UI
- `rladmin`
- the REST API
- database-level tuning operations
- platform-managed configuration files and services on the nodes

Administrator recommendation:

- Treat Redis Enterprise configuration as controlled infrastructure code rather than making untracked manual edits in production.
- Distinguish between cluster-level settings, database-level settings, and runtime inspection. A value visible in a status command may reflect current state rather than the source of truth.

## Main Configuration Areas

### Configuration Overview

```mermaid
flowchart TD
    A[Redis Enterprise Configuration] --> B[Cluster Settings]
    A --> C[Database Settings]
    A --> D[Memory and Persistence]
    A --> E[Shard Placement and HA]
    A --> F[Security]
    A --> G[Logging and Diagnostics]
    A --> H[Runtime Limits]
```

## Cluster Settings

Cluster-level settings control overall platform behavior.

Common areas:

- minimum TLS version
- session timeout
- node and cluster health policy
- alerting and notification policy
- cluster-wide security settings

Useful inspection commands:

```text
rladmin info cluster
rladmin status
rladmin cluster config
```

Recommendations:

- Review cluster-wide security and timeout settings before production rollout.
- Validate alerting and role-based access controls as part of the baseline configuration.

Example target:

- The cluster should enforce the organization’s minimum TLS and access policies without breaking approved clients.

## Database Settings

Database-level settings control how an individual Redis Enterprise database behaves.

Common areas:

- database size and memory limits
- number of shards and replicas
- persistence behavior
- data access permissions
- TLS requirements for the endpoint
- endpoint routing and placement

Useful inspection commands:

```text
rladmin status databases
rladmin info db <db-name-or-id>
rladmin status shards db <db-name-or-id>
```

Recommendations:

- Tune the database for the workload instead of copying settings from another database.
- Review shard count, replica count, and memory headroom together.

Example target:

- Each database should have enough memory and shard capacity for expected load, plus failover headroom.

## Memory and Persistence

Redis Enterprise still needs intentional planning for memory and persistence behavior.

Important planning areas:

- memory limits per database
- overhead for replicas and failover
- persistence and backup behavior
- background tasks such as rewrites, sync, and rebalance operations

Useful inspection commands:

```text
rladmin info db <db-name-or-id>
rladmin status databases
```

Recommendations:

- Set memory with headroom rather than aiming for 100 percent utilization.
- Validate persistence and recovery behavior after any major configuration change.

Example target:

- Normal memory usage should remain in a safe operating band, often below about 70 to 80 percent of usable capacity.

## Shard Placement and High Availability

Redis Enterprise configuration must account for shard layout, replica placement, and failover behavior.

Important planning areas:

- shard count
- replica count
- node distribution
- maintenance mode
- migration behavior

Useful inspection commands:

```text
rladmin status shards db <db-name-or-id>
rladmin status
rladmin migrate node <node-id> all_shards target_node <other-node-id>
```

Recommendations:

- Review where primaries and replicas are placed before approving a change.
- Use maintenance mode and migration before planned node work.

Example target:

- A database should remain available or recoverable when a single node is taken out of service.

## Security Configuration

Common Redis Enterprise security settings include:

- TLS for the Cluster Manager UI
- TLS for database endpoints
- authentication and ACLs
- certificate and key management
- user and role management

Useful inspection commands:

```text
rladmin info cluster
redis-cli --tls -h <db-endpoint> -p <db-port> PING
redis-cli ACL LIST
```

Recommendations:

- Prefer ACL-based access control over shared passwords where supported.
- Encrypt production traffic with TLS.
- Protect certificate and key materials with least-privilege access.

Example target:

- Production deployments should not allow unauthorized or plaintext administrative access unless explicitly approved by policy.

## Logging and Diagnostics

Common diagnostics areas include:

- cluster and database status
- alert history
- replication and shard health
- event and audit trails

Useful inspection commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards db <db-name-or-id>
```

Recommendations:

- Keep enough operational history for troubleshooting without making diagnostics noisy or unbounded.
- Send logs and alerts to the platform’s standard monitoring path where possible.

Example target:

- Operators should be able to identify whether an issue is local to one node, one database, or the entire cluster.

## Runtime Inspection Commands

Useful commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards db <db-name-or-id>
redis-cli -h <db-endpoint> -p <db-port> INFO server
redis-cli -h <db-endpoint> -p <db-port> INFO memory
```

Practical recommendation:

- Use `rladmin` for cluster and database state.
- Use `redis-cli` against the database endpoint for application-facing runtime checks.

## Administrative Guide: Review and Validate Configuration

This section provides a practical runbook for reviewing Redis Enterprise configuration and verifying that it matches the intended operational policy.

The safest model is:

- review the cluster first
- review each database separately
- validate TLS, ACL, memory, and placement together
- make one controlled change at a time
- verify health after every change

### Step 1: Inspect Cluster Configuration

Administrative commands:

```text
rladmin info cluster
rladmin status
rladmin cluster config
```

Practical recommendation:

- Review cluster-wide policies before changing any database settings so the base platform behavior is known.

### Step 2: Inspect Database Configuration

Administrative commands:

```text
rladmin status databases
rladmin info db <db-name-or-id>
rladmin status shards db <db-name-or-id>
```

What to verify:

- memory and shard counts are appropriate
- replicas are present where required
- the database is healthy
- the endpoint is reachable

### Step 3: Inspect Security and Access Settings

Administrative commands:

```text
redis-cli --tls -h <db-endpoint> -p <db-port> ACL LIST
redis-cli --tls -h <db-endpoint> -p <db-port> ACL USERS
```

What to verify:

- the intended roles exist
- access is limited to the expected commands and key patterns
- the endpoint requires the expected security controls

### Step 4: Validate Runtime Behavior

Administrative commands:

```text
redis-cli --tls -h <db-endpoint> -p <db-port> INFO server
redis-cli --tls -h <db-endpoint> -p <db-port> INFO memory
redis-cli --tls -h <db-endpoint> -p <db-port> INFO replication
```

What to verify:

- runtime status matches the intended configuration
- memory and replication behavior remain healthy after the change

### Step 5: Save and Document the Change

If the change was made through the Cluster Manager UI, `rladmin`, or the REST API, record the final settings and note the validation result.

Practical recommendation:

- Keep a small change log for database and cluster tuning so future operators can understand why the settings were chosen.

## Summary

Redis Enterprise configuration is best managed as a controlled cluster-and-database workflow. The main goal is to keep security, memory, persistence, placement, and runtime behavior aligned with the workload and the recovery objective.

## Exercise

Use the tables and command examples in this chapter to answer the questions below.

### Review Tasks

| # | Task |
| --- | --- |
| 1 | Inspect cluster settings and name three values that affect platform-wide behavior |
| 2 | Inspect one database and list its memory, shard, persistence, and placement settings |
| 3 | Identify two security settings that should be reviewed before production use |
| 4 | Name one `rladmin` command for cluster inspection and one for database inspection |
| 5 | Explain how to validate runtime behavior after a configuration change |

### Questions

1. Why should Redis Enterprise configuration be managed as controlled infrastructure instead of ad hoc production edits?
2. Why should cluster settings and database settings be reviewed separately?
3. Why must shard placement and replica count be validated before production use?
4. Why should TLS and ACL settings be reviewed together?
5. Why should runtime changes be handled carefully in production?
6. Name three configuration areas that directly affect availability or recovery.

### Answer Check

Good answers should mention:

- controlled change management
- memory safety and headroom
- persistence overhead
- shard placement and replica layout
- restricted network exposure
- secure access control
- the risk of untracked runtime changes
