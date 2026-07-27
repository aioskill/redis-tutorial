# Redis Enterprise HA Database with `rladmin`

## Objective

Create and validate a high-availability Redis Enterprise database by using `rladmin` to inspect the cluster, enable replica high availability on the database, and perform a controlled failover test.

## Important Note

Current Redis Enterprise releases do not expose database creation as a standard `rladmin` command. In this exercise, create the database object first in the Cluster Manager UI or through the REST API, then use `rladmin` for HA tuning, inspection, and failover validation.

## Prerequisites

- A healthy Redis Enterprise cluster with at least two nodes
- `rladmin` available on one of the cluster nodes, typically `ca01`
- A Redis Enterprise database already created with:
  - one primary shard
  - one replica shard
- The database endpoint and port shown in the Cluster Manager UI
- `redis-cli` available on the admin machine or on a cluster node

Recommended lab layout:

- Cluster nodes: `ca01`, `ca02`, `ca03`, `ca04`
- Database name: `lab-ha`

## Step 1: Confirm Cluster Health

On `ca01`, check the overall cluster state:

```bash
rladmin status
```

Then check only the database table:

```bash
rladmin status databases
```

Expected result:

- the cluster shows as healthy
- the database appears in the database table
- the database is running before any HA changes are made

## Step 2: Inspect the Database

Find the database name or ID and note its endpoint:

```bash
rladmin info db <db-name-or-id>
```

Useful details to record:

- database name or ID
- database endpoint
- current shard count
- current replica count
- current `slave_ha` setting

## Step 3: Enable Replica HA for the Database

Turn on replica high availability for the database:

```bash
rladmin tune db <db-name-or-id> slave_ha enabled
```

Verify that the change was applied:

```bash
rladmin info db <db-name-or-id> | grep slave_ha
```

If the database already has a replica, the database should now be managed by the replica high-availability mechanism.

## Step 4: Verify Shard Placement

Check the shard table for the database:

```bash
rladmin status shards db <db-name-or-id>
```

Record:

- the shard ID or IDs
- which shard is primary
- which node hosts the primary
- which node hosts the replica

## Step 5: Test Failover

Use the shard ID from the previous step and trigger a controlled failover:

```bash
rladmin failover db <db-name-or-id> shard <shard-id>
```

By default, `rladmin` checks that the replica is in sync before promoting it. That is the safest option for a classroom lab.

After the failover finishes, check the cluster again:

```bash
rladmin status databases
rladmin status shards db <db-name-or-id>
```

Expected result:

- the database remains available
- the shard is promoted cleanly
- the replica role is re-established or the database returns to a healthy state

## Step 6: Test Client Connectivity

Use the database endpoint and port from the Cluster Manager UI:

```bash
redis-cli -h <db-endpoint> -p <db-port> PING
```

If authentication is enabled:

```bash
redis-cli -h <db-endpoint> -p <db-port> -a '<password>' PING
```

Expected result:

- `PING` returns `PONG`
- the endpoint continues to work after failover

## Tasks

1. Confirm cluster health with `rladmin status`.
2. Inspect the database with `rladmin info db`.
3. Enable `slave_ha` for the database with `rladmin tune db`.
4. Verify shard placement with `rladmin status shards`.
5. Perform a controlled failover with `rladmin failover`.
6. Confirm client connectivity with `redis-cli`.

## Deliverable

Submit a short summary with:

- cluster status
- database name or ID
- shard and replica placement
- `slave_ha` setting before and after the change
- failover result
- `PING` output from `redis-cli`

## Success Criteria

The learner can explain how Redis Enterprise database high availability works, can enable or verify it with `rladmin`, and can confirm that the application endpoint still responds after a controlled failover.

## Source Note

This exercise is based on the official Redis Enterprise documentation for `rladmin tune` and replica high availability:

- https://redis.io/docs/latest/operate/rs/references/cli-utilities/rladmin/tune/
- https://redis.io/docs/latest/operate/rs/databases/configure/replica-ha/
