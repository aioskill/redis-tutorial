# Scaling Redis for Reads, Writes, and Complex Queries

## Scope

This chapter covers the main scaling patterns for Redis:

- scaling reads
- scaling writes and memory capacity
- scaling complex queries
- handling shard configuration
- scaling search-like workloads

The focus is on application design and data distribution, not only on infrastructure capacity.

## Why Scaling Needs a Design

Redis scales well when the workload is shaped to fit the data model.

Common scaling concerns include:

- one key becomes too hot
- one shard gets more traffic than others
- a search or timeline query becomes too expensive
- memory capacity is unevenly used
- read traffic is large enough that replicas or caching are needed

## Scaling Reads

Read scaling usually means pushing repeated reads away from the primary path.

Practical techniques:

- use replicas for read-only traffic where appropriate
- cache expensive application lookups
- store precomputed results for common queries
- keep frequently read data in compact structures

Example pattern:

- a primary handles writes
- replicas or cached keys absorb read traffic
- the application reads the smallest useful structure first

Example target:

- Read traffic should be spread so the primary is not forced to serve every request if the architecture supports read replicas or cached results.

## Scaling Writes and Memory Capacity

Scaling writes is more about distribution than raw speed.

Practical techniques:

- split large key groups into shards
- avoid one hot counter or one giant hash if it absorbs too much traffic
- keep write paths short and atomic
- use TTLs to remove expired data automatically

Examples:

```text
stats:requests:us-east
stats:requests:us-west
stats:requests:eu-west
```

Why this fits:

- writes spread across multiple keys
- each shard can grow independently
- the application can aggregate the result later

Example target:

- Write load should be distributed so one key does not become the only scaling bottleneck.

## Handling Shard Configuration

Shard configuration becomes important when the workload is large or uneven.

Practical guidance:

- decide how keys map to shards
- keep related data distributed consistently
- avoid a design where one shard holds the majority of the traffic
- re-check shard balance after major growth

Example approach:

- separate by region
- separate by tenant
- separate by category
- separate by time window

Why this fits:

- predictable shard keys make scaling easier
- the application can reason about where data lives
- hot partitions are easier to identify and move

Example target:

- The shard plan should make traffic distribution understandable before production growth exposes imbalance.

## Scaling Complex Queries

Complex queries are usually the hardest thing to scale.

Practical approaches:

- precompute candidate sets
- use sets for filters and sorted sets for ranking
- split large indexes into smaller segments
- reduce the amount of data each query must touch

Example model:

- exact filters with sets
- ranking with sorted sets
- object data with hashes

This is the same general pattern used in Redis search-style designs.

### Scaling Search Query Volume

If many users run the same query, cache the result or keep the ranked candidate set precomputed.

Example:

```text
ZADD query:top:redis 100 article:1
ZADD query:top:redis 95 article:2
ZREVRANGE query:top:redis 0 9
```

Why this fits:

- the system returns a ranked result without recomputing every time
- the expensive query work is moved earlier in the pipeline

Example target:

- Popular queries should not require a full rebuild of the same candidate set on every request.

### Scaling a Social Network

Social-style workloads can scale by separating:

- profile data
- relationship data
- status data
- timeline data

This allows each part of the model to grow independently.

Example target:

- The application should not need to scan every user or every status record to build one user’s feed.

## Practical Scaling Checklist

When scaling a Redis workload:

1. Identify the hottest key or query.
2. Determine whether the problem is read load, write load, or query complexity.
3. Split data into smaller logical partitions if one structure is too large.
4. Add replicas or cached results for read-heavy paths.
5. Precompute or index expensive query results.
6. Measure the impact on latency, memory, and replication.

## Operational Notes

- Scaling is easier when the key layout is predictable.
- The same data model that helps one query may hurt another.
- Keep a close watch on hot keys and shard imbalance.
- Revisit query design when the workload changes.

## Common Mistakes

- assuming more memory automatically solves a query design problem
- leaving one giant key to absorb all writes
- treating complex queries as if they were simple key lookups
- scaling reads without checking whether write contention is the real issue
- not rebalancing keys when the traffic pattern changes

## Summary

Redis scaling works best when the data model supports it:

- reads can be spread with replicas or cached results
- writes can be distributed across shards
- complex queries can be precomputed or indexed
- shard configuration should be designed, not guessed

