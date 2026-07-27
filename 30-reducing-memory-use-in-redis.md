# Reducing Memory Use in Redis

## Scope

This chapter covers practical ways to reduce Redis memory usage:

- compact data modeling
- short key and value design
- packed or small structures
- sharded data layouts
- bits and bytes for dense data
- operational checks to spot memory waste

The goal is to help you design Redis data that is efficient without making the model hard to maintain.

## Why Memory Reduction Matters

Redis keeps data in memory, so inefficient modeling can quickly become expensive.

Common symptoms of poor memory design include:

- high memory usage for small logical records
- fragmentation and overhead
- oversized keys
- very large values that are difficult to update
- expensive replication, persistence, and backup operations

## Compact Data Modeling

The first memory optimization is usually the simplest:

- store only the data you actually need
- use short key names that are still understandable
- split large object graphs into smaller keys when it helps
- avoid duplicating the same data across many places unless it is intentional

Example:

```text
user:1001:name
user:1001:city
user:1001:role
```

This is often better than one giant opaque blob when fields need to change independently.

Example target:

- The model should be understandable, but each record should stay as small as practical.

## Short Structures

Redis has internal encodings that make small structures efficient.

Practical examples:

- small hashes
- small sets
- small sorted sets
- small lists

When these structures stay small and well-bounded, Redis can store them compactly and operate on them efficiently.

Practical note:

- Internal encodings have changed across Redis versions, so the exact low-level encoding may vary.
- The operational lesson stays the same: small, bounded structures are usually cheaper than large unbounded ones.

## Small Hashes and Lists

Hashes are often a memory-efficient way to store grouped attributes.

Example:

```text
HSET user:1001 name "Asha" city "Pune" role "admin"
```

Lists are often efficient when used as bounded queues or recent-item buffers.

Example:

```text
LPUSH app:recent:events "event-1"
LTRIM app:recent:events 0 99
```

Why this fits:

- small, bounded structures are easier to keep compact
- trimming prevents runaway growth
- grouped fields reduce the need for many separate top-level keys

Example target:

- A small hash or bounded list should stay easy to operate and should not grow without a limit.

## Set and Integer Packing

Sets are efficient when they hold a modest number of small unique values.

Practical guidance:

- use sets for exact membership
- avoid storing very large or very wide strings when a smaller identifier will do
- prefer integer IDs where appropriate

Example:

```text
SADD followers:1001 1002 1003
```

Why this fits:

- exact membership lookups are simple
- smaller members are easier on memory than larger payloads
- IDs are usually better than repeated full objects

Example target:

- Membership data should stay small enough that set operations remain fast and easy to reason about.

## Packing Bits and Bytes

If the data is dense and boolean-like, consider bit-oriented modeling.

Use cases:

- feature flags
- presence markers
- permission bits
- compact binary counters or status maps

Example:

```text
SETBIT user:flags:1001 0 1
GETBIT user:flags:1001 0
```

Why this fits:

- one bit can represent one yes/no fact
- dense data can be much smaller than many individual keys or fields
- aggregates can be computed over packed values when the use case matches

Example target:

- Dense yes/no data should be stored in a bit-friendly model instead of one key per flag.

## Sharded Structures

Sometimes the best memory improvement is to split a very large structure into smaller ones.

Examples:

- split one huge hash into per-user or per-region hashes
- split one large counter blob into per-shard counters
- split a hot feed into per-topic or per-user keys

Practical example:

```text
stats:requests:us-east
stats:requests:us-west
stats:requests:eu-west
```

Why this fits:

- smaller structures are easier to grow, trim, and replicate
- changes affect only the relevant shard
- the application can aggregate the shards later

Example target:

- A large shared structure should be split when one part grows much faster than the rest.

## Calculating Aggregates Over Sharded Strings

If values are split across multiple keys, the application can still compute totals.

Example:

```text
INCR stats:requests:us-east
INCR stats:requests:us-west
INCR stats:requests:eu-west
```

Later, the application reads all shard counters and sums them.

Why this fits:

- sharding can reduce hot-key pressure and memory concentration
- aggregation can happen on demand or in a reporting job

Example target:

- The system should be able to spread write load while still computing a total when needed.

## Practical Memory Review Checklist

When reviewing memory use:

1. Check whether a structure is too large.
2. Check whether the key names are longer than necessary.
3. Check whether values contain duplicated or unused data.
4. Check whether the structure should be sharded.
5. Check whether a packed bit or counter model would work better.
6. Check whether TTLs can remove stale data automatically.

## Operational Notes

- The exact internal encodings depend on the Redis version.
- Do not optimize memory so aggressively that the data model becomes impossible to maintain.
- Measure before and after any memory-related redesign.
- Validate the impact on persistence, replication, and backup size.

## Common Mistakes

- keeping very large unbounded lists or hashes
- storing full objects when only a few fields are needed
- using oversized strings where compact IDs would work
- not trimming temporary recent-item buffers
- optimizing for memory without considering code complexity and operational cost

## Summary

Memory reduction in Redis usually comes from good data modeling:

- keep structures small
- split hot or oversized data
- pack dense boolean-like data when appropriate
- avoid unnecessary duplication
- measure the operational impact of each design choice

