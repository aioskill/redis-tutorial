# Chapter 20 Exercise: Find the Owning Shard for a Key in Redis Enterprise

## Objective

Practice identifying Redis Enterprise shard placement for a database and understand how the proxy routes a key to the correct shard.

## Prerequisites

- A Redis Enterprise cluster with at least one database
- Access to the Cluster Manager UI on `8443`
- Access to `rladmin` and `redis-cli`
- A database endpoint and port
- If you completed the Redis Enterprise cluster setup lab, you may reuse that cluster and database

## Setup

1. Open the Cluster Manager UI and confirm the cluster is healthy.
2. Identify the database you will use for the exercise.
3. Record the database endpoint and port.
4. Choose a few test keys, including one key with a hash tag.

Example keys:

- `user:1001:profile`
- `user:1001:orders`
- `user:{1001}:profile`
- `user:{1001}:orders`

Useful inspection commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
```

## Verification

Confirm the database endpoint is reachable before you begin:

```text
redis-cli -h <db-endpoint> -p <db-port> PING
redis-cli -h <db-endpoint> -p <db-port> INFO server
redis-cli -h <db-endpoint> -p <db-port> DBSIZE
```

## Diagnostics

If the database is not healthy:

- verify the cluster is healthy first
- confirm the database endpoint and port are correct
- confirm the database is not in a failed or recovery state
- make sure you are connected to the Redis Enterprise database endpoint, not the Cluster Manager UI port

## Task 1: Identify the Database Placement

1. Run `rladmin status databases` to identify the database name or ID.
2. Run `rladmin status shards` to identify which nodes host the database shards.
3. Record the primary and replica placement for the database.
4. Note that Redis Enterprise does not expose a public command that maps an arbitrary key directly to a shard ID. The proxy decides that mapping internally when a client sends the command to the database endpoint.

Commands:

```text
rladmin status databases
rladmin status shards db <db-name-or-id>
```

## Task 2: Confirm the Proxy Path

1. Read and write one sample key through the database endpoint.
2. Confirm that the proxy routes the request to the correct shard automatically.
3. Note that clients do not choose the shard directly.
4. If you want related keys to stay together, use a shared hash tag such as `user:{1001}:profile` and `user:{1001}:orders`.

Commands:

```text
redis-cli -h <db-endpoint> -p <db-port> SET user:{1001}:profile "test"
redis-cli -h <db-endpoint> -p <db-port> GET user:{1001}:profile
```

## Task 3: Compare Co-Located Keys

1. Use the same hash tag in two related keys.
2. Observe that the application can treat them as a related key group.
3. Explain why the hash tag helps the application keep related data together.

Commands:

```text
redis-cli -h <db-endpoint> -p <db-port> SET user:{1001}:profile "profile-data"
redis-cli -h <db-endpoint> -p <db-port> SET user:{1001}:orders "orders-data"
redis-cli -h <db-endpoint> -p <db-port> MGET user:{1001}:profile user:{1001}:orders
```

## Task 4: Verify Shard and Replica Health

1. Re-run `rladmin status shards` after the key operations.
2. Confirm the database is still healthy.
3. Confirm the replica remains available for the shard group.

Commands:

```text
rladmin status
rladmin status databases
rladmin status shards db <db-name-or-id>
```

## Deliverable

Create a short report with:

- the database name or ID
- the endpoint and port used
- the shard nodes hosting the database
- one sentence explaining how the proxy routes client traffic
- one sentence explaining how application key design can keep related keys together

## Success Criteria

The learner can explain how Redis Enterprise places shards, how the proxy routes requests, and how related keys are managed at the application level.
