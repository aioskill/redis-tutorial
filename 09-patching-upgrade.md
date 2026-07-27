# Patching and Upgrade

## Objective

| Goal | Meaning |
| --- | --- |
| Preserve continuity | Keep the service available |
| Protect replication | Keep replica coverage healthy |
| Minimize failover risk | Avoid avoidable promotion or slot loss |
| Keep rollback possible | Keep the prior version and recovery path ready |

## Prerequisites

| Item | Why it matters |
| --- | --- |
| Approved maintenance window | Covers patching, checks, and rollback |
| Topology notes | Show primaries, replicas, and datacenters |
| Healthy cluster state | Do not start with degraded replication or slots |
| Recent backups | Support recovery if rollback is not enough |
| Rollback package | Avoid emergency downloads during the window |
| Stakeholder notice | Tell teams the order and expected impact |

## Pre-Patch Checklist

| Check | Recommendation |
| --- | --- |
| Maintenance window | Use one that covers the full cycle |
| Topology | Record each shard, role, and datacenter location |
| Replication health | Start only when lag and cluster health are normal |
| Backups | Confirm they are recent enough |
| Rollback package | Keep the previous supported build ready |
| Notifications | Share order, impact, and rollback plan |

## Risk Areas

| Risk | Why it matters | What to do |
| --- | --- | --- |
| Cross-datacenter lag | Can hide patch issues | Measure a baseline first |
| Unexpected failover | A restart can promote a new primary | Preserve quorum and redundancy |
| Client routing changes | Clients may reconnect or redirect | Confirm client behavior first |
| Mixed versions | Rolling patch may mix versions | Verify the mixed-version state is supported |

## Recommended Sequence

### Multi-Datacenter Patch Flow

```mermaid
flowchart LR
    A[Check cluster health] --> B[Patch replica in DC1]
    B --> C[Validate replication and cluster state]
    C --> D[Patch replica in DC2]
    D --> E[Validate health again]
    E --> F[Controlled failover if needed]
    F --> G[Patch former primary]
    G --> H[Repeat shard by shard]
```

| Step | Action |
| --- | --- |
| 1 | Patch replica nodes first |
| 2 | Validate replication and health after each node |
| 3 | Perform controlled failover only when required |
| 4 | Patch former primary nodes after traffic shifts |
| 5 | Repeat shard by shard and datacenter by datacenter |

## Execution Guidelines

| Rule | Why it matters |
| --- | --- |
| Do not patch all members of the same shard at once | Keeps one healthy data path |
| Keep quorum and failover rules in mind | Prevents avoidable instability |
| Monitor continuously | Tracks lag, state, slots, and latency |
| Pause immediately on instability | Stops the rollout before it spreads |

## Validation After Each Step

| Check | Recommendation | Example target |
| --- | --- | --- |
| Node rejoins | Confirm healthy role and visibility | Node should return with the expected version and state |
| Replication resumes | Verify sync returns to normal | Lag should return near baseline |
| Slot coverage | Confirm all required slots remain owned | No shard should be under-protected |
| Client latency | Compare with the baseline | Latency should not stay elevated |
| Alerts | Check for warnings or critical conditions | Alert state should remain normal |

## Rollback Triggers

| Trigger | Why it matters | Action |
| --- | --- | --- |
| Node fails to rejoin | The node is not returning | Roll back promptly |
| Replication remains broken | Redundancy is at risk | Roll back rather than continue |
| Cluster becomes unstable | Repeated failover or slot loss is a red flag | Stop and evaluate rollback |
| Error rate increases materially | User impact is no longer acceptable | Stop on the agreed threshold |

## Step By Step Node Patch

Use this sequence for one node at a time.

### Step 1: Select a replica node

Pick the next node in the patch order and make sure it is not serving a primary shard.

### Step 2: Put the node into maintenance mode

Drain the node before patching:

```bash
rladmin node <node_id> maintenance_mode on overwrite_snapshot
```

Expected result:
- the node enters maintenance mode
- shards and endpoints move away from the node

### Step 3: Verify the drain completed

Check that the node is no longer carrying shard traffic:

```bash
rladmin status
```

Expected result:
- the node shows maintenance state
- the `SHARDS` field should no longer show active data placement

### Step 4: Confirm cluster health

Before you reboot or patch the host, verify the cluster is still healthy:

```bash
rladmin status extra all
rlcheck
```

Expected result:
- no new warnings
- no shard loss
- no unexpected failover

### Step 5: Patch or upgrade the node

Apply the approved operating-system patch or node release update.

### Step 6: Verify the node returns cleanly

After the node comes back, confirm the platform is healthy:

```bash
rlcheck
rladmin status extra all
```

Expected result:
- the node rejoins normally
- the cluster returns to green or expected warning state

### Step 7: Exit maintenance mode

Bring the node back into service:

```bash
rladmin node <node_id> maintenance_mode off
```

Expected result:
- the node becomes available again
- shard placement can resume on that node

### Step 8: Recheck replication and slot coverage

Before moving to the next node, confirm:

- replication lag is back to baseline
- shard health is normal
- endpoint placement is correct
- client latency is acceptable

### Node Patch Command Flow

```text
rladmin status
rlcheck
rladmin node <node_id> maintenance_mode on overwrite_snapshot
rladmin status extra all
<patch or upgrade the node>
rlcheck
rladmin status extra all
rladmin node <node_id> maintenance_mode off
rladmin status extra all
```

### Node Patch Checklist

Use these checks before moving to the next node:

- Before maintenance mode: the node is a replica or otherwise safe to drain.
- During maintenance mode: shards and endpoints are moved off the node.
- After patching: the node rejoins with the expected version.
- After exit from maintenance: replication and slot coverage are normal.
- Before the next node: cluster health and latency are back near baseline.

## Database Upgrade Procedure

Use this when the goal is to upgrade a Redis database version, not the node OS or Redis Enterprise software version.

### Step 1: Confirm the cluster is healthy

Start only when the cluster is fully upgraded and stable.

```bash
rladmin status extra all
```

Expected result:
- nodes are healthy
- shards are healthy
- endpoints are healthy

### Step 2: Review the current database version

Check the database version before you change it:

```bash
rladmin status databases extra all
```

Expected result:
- the current Redis database version is visible
- the database is in an expected state before the upgrade

### Step 3: Confirm the target version is supported

Check the cluster version and the release notes before you upgrade. Do not assume every Redis version is valid for every cluster version.

### Step 4: Back up the database

Take a usable backup or make sure you have a recovery path before the upgrade begins.

### Step 5: Upgrade the database

Run the standard database upgrade command:

```bash
rladmin upgrade db db:<id> preserve_roles
```

Expected result:
- the database restarts under the newer database version
- shard roles are preserved when possible

### Step 6: Upgrade to a specific Redis version if needed

If you need to target a specific Redis version, include it in the command:

```bash
rladmin upgrade db db:<id> redis_version <version> preserve_roles
```

Expected result:
- the database moves to the requested Redis version
- the cluster keeps the database placement stable when possible

### Step 7: Verify the post-upgrade state

After the upgrade finishes, confirm the database is healthy and the version is correct:

```bash
rladmin status databases extra all
```

Expected result:
- the database shows the expected version
- the database returns to a healthy state

### Database Upgrade Command Flow

```text
rladmin status extra all
rladmin status databases extra all
rladmin upgrade db db:<id> preserve_roles
rladmin status databases extra all
```

### Database Upgrade Checklist

Use these checks before and after the upgrade:

- Before upgrade: the cluster is healthy and the target version is supported.
- Backup: a usable backup or recovery path exists.
- During upgrade: the database restarts cleanly.
- After upgrade: the database shows the expected Redis version.
- Post-upgrade: clients and alerts remain normal.

## Upgrade Model

| Item | Purpose | Practical note |
| --- | --- | --- |
| `rlec_supervisor` | Main host service for the platform | Check it with `systemctl status rlec_supervisor` |
| `rladmin status` | Cluster and database health check | Use this before, during, and after the upgrade |
| `rlcheck` | Redis Software health validation tool | Run it as a quick post-change sanity check |
| `rladmin upgrade db` | Database compatibility upgrade | Use it when the database version still needs to be advanced |
| `8443` | Cluster Manager UI | Use it to confirm the cluster and database state visually |

Key ideas:

- verify cluster health before you upgrade
- upgrade one node at a time in a rolling sequence when the cluster has multiple nodes
- validate the cluster after each node upgrade
- upgrade databases separately if their compatibility version still needs to change

## Pre-Upgrade Checks

| Check | Why it matters |
| --- | --- |
| Cluster health | Do not start if the cluster is already unstable |
| Node status | All nodes should be online before change begins |
| Shard health | No shard failures should already be in progress |
| Endpoint health | Database endpoints should respond before the window starts |
| Backup readiness | Rollback needs a verified recovery path |
| Release approval | The target release should be approved and supported |
| Client compatibility | Client libraries and automation should be checked first |
| Release notes | Extra prerequisites can block or change the upgrade path |

Practical rule:

- do not start an upgrade until the cluster is already stable

## Upgrade Readiness and Rollback Planning

Before the first node changes, capture the information that will make rollback possible if the upgrade does not go as planned.

| Item | Why it matters |
| --- | --- |
| Release notes | Capture breaking changes that affect commands, persistence, security, or management |
| Upgrade path | Not every version can be upgraded directly to every newer version |
| Application compatibility | Check client libraries, automation, and modules before production changes |
| Backup state | Preserve both runtime data and configuration state |
| Rollback steps | Document the exact downgrade or replacement procedure before the upgrade begins |

### Version Compatibility Rule

| Rule | Meaning |
| --- | --- |
| Same version to same version | Safest path |
| Older version to supported newer version | Often possible, but must be tested |
| Newer version back to older version | Do not assume it works unless documentation explicitly says so |

### Rollback Preparation

1. Take and verify a backup on the current version.
2. Record the source version, target version, modules, and special features in use.
3. Test restore or import in a non-production environment before the production upgrade window.
4. Read downgrade restrictions before assuming rollback is available.

## Cluster Upgrade Planning

Treat the cluster upgrade as a node-by-node workflow.

| Step | Action |
| --- | --- |
| 1 | Record the current cluster and database state |
| 2 | Confirm backup or recovery readiness |
| 3 | Upgrade one node |
| 4 | Verify `rlec_supervisor`, `rladmin status`, and `rlcheck` |
| 5 | Move to the next node only after the cluster is healthy again |

Example health checks:

```bash
systemctl status rlec_supervisor
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
rlcheck
```

Practical notes:

- keep the cluster available by upgrading nodes in a rolling order
- if a node comes back unhealthy, stop and correct the issue before moving on

## Upgrade Methods

| Method | When to use | Practical note |
| --- | --- | --- |
| Rolling cluster upgrade | Recommended for multi-node clusters | Upgrade one node at a time so the cluster remains available |
| In-place node upgrade | Acceptable for isolated labs or maintenance windows | Expect the node being upgraded to be temporarily unavailable |
| Database compatibility upgrade | Use when the platform is upgraded but the database compatibility version still needs to move | Apply after the cluster upgrade if needed |

## Example Cluster Upgrade Workflow

1. Check cluster health.
2. Confirm the current version and release notes.
3. Upgrade the first node using the approved Redis Software package.
4. Wait for the node to return to healthy state.
5. Validate cluster and database status.
6. Repeat on the next node.

Example commands:

```bash
systemctl status rlec_supervisor
rladmin status
rlcheck
```

The actual upgrade command depends on your deployment package and procedure, but the operational flow is always the same: upgrade one node, verify, then continue.

## Stop Conditions

Stop the upgrade and reassess if:

| Condition | Why it matters |
| --- | --- |
| Node fails to restart cleanly | The upgrade is not healthy |
| Replica does not rejoin or stays far behind | Recovery path is at risk |
| Cluster state becomes degraded | The platform is no longer stable |
| Application smoke tests fail | User-facing behavior is broken |
| Command or module compatibility issues appear | The new version is not usable as-is |

## Rollback SOP

Rollback is not always a direct binary downgrade. In many environments, rollback means restoring service by using:

- the verified pre-upgrade backup
- the recorded pre-upgrade configuration
- the last known-good topology
- a replacement cluster or node set if direct downgrade is unsupported

The exact rollback path depends on how far the upgrade progressed and whether the newer version can safely be reversed.

### Rollback Decision Points

| Situation | Preferred action |
| --- | --- |
| One replica upgrade failed and the cluster is otherwise healthy | Stop and recover that shard before touching more nodes |
| An upgraded primary causes compatibility issues | Restore service at the shard level first |
| Multiple nodes are already upgraded and downgrade is not supported | Rebuild from the verified pre-upgrade backup |

### Phase 1: Declare Upgrade Halt

1. Stop further node upgrades immediately.
2. Freeze topology changes, failover experiments, and unrelated maintenance.
3. Record the exact point of failure, including node names, database mapping, versions, and observed symptoms.
4. Decide whether the rollback is shard-local or cluster-wide.

Administrative commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
rladmin info db <affected-db-name-or-id>
```

### Phase 2: Stabilize Service

1. Confirm which shards are still healthy.
2. Keep healthy shards serving traffic where possible.
3. If a replica was successfully upgraded but the old primary is still healthy, prefer service continuity over further change.
4. If a primary was upgraded and became unstable, shift traffic to a healthy replica or replacement primary if the platform supports it.
5. Do not continue version changes until the service state is stable.

### Phase 3: Select the Rollback Method

Use one of these methods:

| Method | When to use |
| --- | --- |
| Method A: Rejoin the Previous Version on a Shard | Use this only when the version path explicitly supports it and the node data compatibility is known to be safe |
| Method B: Rebuild from the Pre-Upgrade Backup | Use this when direct downgrade is unsupported or unsafe |

### Phase 4: Execute Shard-Level Rollback

Use this when the issue is isolated to one shard and the rest of the cluster is healthy.

1. Confirm the affected shard and current role assignments.
2. Remove the unstable upgraded node from service if required.
3. Reintroduce a healthy node running the previous version, or rebuild the shard from the pre-upgrade backup if downgrade is unsupported.
4. Restore replication for that shard.
5. Validate database placement, replication, and application behavior for the shard.
6. Do not proceed to additional database or node upgrades until root cause is understood.

### Phase 5: Execute Cluster-Wide Rollback

Use this when the upgrade created broad compatibility or stability problems.

1. Stop further upgrades.
2. Restore service from the verified pre-upgrade backup or replacement environment.
3. Rebuild cluster nodes or databases as required by the chosen recovery path.
4. Validate the entire cluster before reintroducing application traffic.

### Phase 6: Post-Rollback Verification

| Check | Why it matters |
| --- | --- |
| `rladmin status` | Confirms the cluster is healthy again |
| `rladmin info cluster` | Confirms cluster policy and state |
| `rladmin status databases` | Confirms the databases are back and healthy |
| `rlcheck` | Quick post-change sanity check |
| Application smoke tests | Confirms the workload behaves correctly again |

### Practical Recommendation

- Use the least disruptive rollback path that restores a stable, supported state.
- Prefer shard-level recovery when the failure is isolated.
- Prefer backup-based rebuild when downgrade is not safe.

## Post-Upgrade Validation

After the upgrade, confirm:

| Check | Why it matters |
| --- | --- |
| Cluster health | The platform is stable |
| Node health | All upgraded nodes returned cleanly |
| Database state | Databases still have the expected version and role layout |
| Endpoints | Applications can still connect |
| Smoke tests | The application still works |

Practical note:

- keep the post-upgrade validation as strict as the pre-upgrade readiness check

## Common Upgrade Mistakes

| Mistake | Why it hurts |
| --- | --- |
| Skipping release notes | You can miss a hidden prerequisite or unsupported path |
| Upgrading too many nodes at once | You can lose availability or make rollback harder |
| Ignoring client compatibility | The platform may upgrade successfully while the app breaks |
| Forgetting database compatibility upgrades | The cluster is upgraded, but some databases remain behind |
| Skipping rollback planning | Failure recovery becomes slow and risky |

## Summary

| Upgrade principle | Meaning |
| --- | --- |
| Upgrade one node at a time | Keep the cluster available |
| Validate after each change | Stop issues before they spread |
| Upgrade databases separately if needed | Cluster upgrade and database compatibility are different tasks |
| Prepare rollback before the first change | Recovery should be a plan, not a scramble |

## Exercise

### Task Worksheet

| # | Task |
| --- | --- |
| 1 | List each shard and identify the primary and replica nodes |
| 2 | Mark which nodes are in each datacenter |
| 3 | Propose a patch order that starts with replicas |
| 4 | Define health checks to run after each node patch |
| 5 | Define at least three rollback triggers |

### Deliverable

| Item | What to submit |
| --- | --- |
| Patch order | The sequence you plan to use |
| Validation checks | The health checks you will run after each step |
| Rollback triggers | The conditions that stop the rollout |

### Success Criteria

- The plan preserves shard redundancy.
- The plan avoids patching all members of a shard at once.

## Summary

Patch replicas first, validate every step, keep quorum intact, and stop immediately if health, latency, or slot ownership becomes unstable.

## Upgrade Exercise

Use the upgrade sections above to answer the questions below. Do not repeat the commands in your answer unless the question asks for them.

### Task Worksheet

| # | Task |
| --- | --- |
| 1 | Explain how a rolling upgrade differs from an in-place node upgrade |
| 2 | Name the command that shows whether a database still needs a compatibility upgrade |
| 3 | List the minimum checks you would repeat after each node upgrade |
| 4 | Explain why only one node should be upgraded at a time in a multi-node cluster |
| 5 | Describe what you would capture before the first node changes so rollback remains practical |
| 6 | Explain when you would choose shard-level rollback instead of cluster-wide rollback |

### Answer Check

Good answers should mention:

- cluster health, backups or recovery readiness, release notes, client compatibility, and rollback preparation
- `rladmin status`, `rladmin info cluster`, `rladmin status databases`, and `rlcheck`
- upgrading one node at a time
- `rladmin status databases extra all`
- `rladmin upgrade db <db-name-or-id> preserve_roles`
- checking `rlec_supervisor`, cluster health, database endpoints, and the UI after each step
- recording the pre-upgrade backup, topology, version, and module inventory
- choosing shard-level rollback for an isolated shard issue and cluster-wide rollback for broad compatibility or stability problems
