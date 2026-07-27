# Redis Data Types and Operations

## Keys and Values

Redis stores data as key-value pairs. A key is a unique identifier, and the value can be one of several supported data structures.

To find the type of a key, use:

```text
TYPE mykey
```

Example:

```text
SET user:1 "Asha"
TYPE user:1
```

Result:

```text
string
```

## Common Data Types

### Redis Data Type Selection

```mermaid
flowchart TD
    A[What are you storing?] --> B[Single value]
    A --> C[Field-value object]
    A --> D[Ordered queue]
    A --> E[Unique collection]
    A --> F[Ranked collection]
    A --> G[Event stream]
    B --> B1[String]
    C --> C1[Hash]
    D --> D1[List]
    E --> E1[Set]
    F --> F1[Sorted Set]
    G --> G1[Stream]
```

- String
- Hash
- List
- Set
- Sorted Set
- Stream
- Bitmap
- HyperLogLog
- Geospatial indexes

### String

Strings are the most general-purpose Redis type. They are used for counters, cache values, tokens, flags, and serialized objects.

Core operations developers should know:

- `SET`, `GET`, `MSET`, `MGET`
- `APPEND`, `STRLEN`
- `DEL`, `EXISTS`
- `INCR`, `INCRBY`, `DECR`, `DECRBY`
- `GETSET`, `SETNX`
- `SET` with options such as `NX`, `XX`, `EX`, `PX`, `EXAT`, `PXAT`, and `KEEPTTL`
- `SETEX`, `PSETEX`
- `GETRANGE`, `SETRANGE`
- `GETDEL`, `GETEX`

Common use cases:

- cache entries
- session payloads
- counters and rate-limit buckets
- feature flags

Numeric example:

```text
SET amount 100.0
INCRBYFLOAT amount -12.3
```

Result:

```text
87.7
```

For currency values, storing the amount in cents as an integer is usually safer than using floating-point math:

```text
SET amount_cents 10000
DECRBY amount_cents 1230
```

Result:

```text
8770
```

Numeric operation reference:

| Command | Change type | Example |
| --- | --- | --- |
| `INCR` | Add 1 | `INCR visits` |
| `INCRBY` | Add integer amount | `INCRBY visits 25` |
| `DECR` | Subtract 1 | `DECR visits` |
| `DECRBY` | Subtract integer amount | `DECRBY visits 10` |
| `INCRBYFLOAT` | Add or subtract decimal amount | `INCRBYFLOAT amount -12.3` |

Counter pattern note:

- Use a `String` when you need one counter per key, such as `visits:home`
- Use a `Hash` when you want multiple related counters under one logical object, such as `stats:app` with fields like `page_views` and `errors`
- Prefer `HINCRBY` for grouped integer counters
- Prefer `INCR` or `INCRBY` for a single counter

Hash counter example:

```text
HINCRBY stats:app page_views 1
HINCRBY stats:app errors 1
HINCRBY stats:app logins 1
HGETALL stats:app
```

### Hash

Hashes are field-value maps. They are useful when you want to update parts of an object without rewriting the entire value.

Core operations developers should know:

- `HSET`, `HGET`, `HMSET`, `HMGET`
- `HDEL`, `HEXISTS`
- `HGETALL`
- `HKEYS`, `HVALS`
- `HLEN`
- `HINCRBY`, `HINCRBYFLOAT`
- `HSETNX`
- `HSTRLEN`
- `HRANDFIELD`
- `HSCAN`

Common use cases:

- user profiles
- session metadata
- configuration records
- object-like documents with a small number of fields

String storage note:

- Hash field names are strings
- Hash field values are strings
- Redis stores the payload as a binary-safe string even when the application interprets it as JSON, a number, or another format

Size note:

- A hash can hold a very large number of fields, but the real operational limit is usually memory, latency, and manageability
- Very large hashes are usually acceptable when fields are small and access is field-based

Note on type mismatch:

- If a key already stores a `LIST`, commands such as `HSET` will fail with `WRONGTYPE`
- Redis does not convert the existing key into a hash; the key keeps its original type until it is deleted

### List

Lists are ordered collections that support queue-like and stack-like operations.

Internal structure note:

- Redis lists are implemented as `quicklist`
- A quicklist is a linked list of compact internal listpacks
- This design keeps push and pop operations efficient while using memory more efficiently than a plain linked list
- Lists are not intended for random-access workloads where you need frequent middle-element lookup

Index access note:

- You can read by index with `LINDEX`
- You can update an element by index with `LSET`
- You cannot directly delete an element by index with one dedicated command
- If you need index-based removal, you usually read the list, rebuild it, and write back the updated content

Slicing and trimming note:

- Use `LRANGE` to read a slice of the list
- Use `LTRIM` to keep only a slice of the list
- `LRANGE` does not modify the list
- `LTRIM` does modify the list by removing items outside the selected range

Pattern search note:

- Redis does not provide a pattern-matching scan command for list members
- To search for a pattern in a list, read the elements with `LRANGE` and filter them in application code
- `LPOS` finds exact elements, not wildcard patterns
- If frequent pattern search is required, a list is usually not the best data structure

Empty list note:

- Redis does not keep a list key around once all elements are removed
- In practice, a list is created when the first element is pushed
- If you need an always-present placeholder, use a different Redis type or treat a missing key as an empty list in application code

Core operations developers should know:

- `LPUSH`, `RPUSH`
- `LPOP`, `RPOP`
- `LRANGE`
- `LINDEX`
- `LLEN`
- `LSET`
- `LREM`
- `LTRIM`
- `BLPOP`, `BRPOP`
- `LPOS`
- `LMOVE`, `BLMOVE`
- `RPOPLPUSH` for older compatibility patterns

Common use cases:

- task queues
- recent activity lists
- bounded work buffers
- simple event buffers

Bounded FIFO queue example:

```text
RPUSH queue:jobs job1
LTRIM queue:jobs -100 -1
LPOP queue:jobs
```

How it works:

- `RPUSH` appends new work items to the tail
- `LPOP` removes work items from the head, which gives FIFO behavior
- `LTRIM` keeps only the most recent 100 items in the queue

Practical note:

- If you need a durable multi-consumer queue with acknowledgements, use a `Stream` instead of a `List`

Atomic bounded queue example:

```text
MULTI
RPUSH queue:jobs job1
LTRIM queue:jobs -100 -1
EXEC
```

Practical note:

- `MULTI` / `EXEC` keeps the enqueue-and-trim sequence together as one transaction
- If you need stricter server-side logic, you can also use Lua scripting for the same pattern

String storage note:

- List elements are strings
- Redis stores the payload as a binary-safe string even when the application interprets it as text, JSON, or a serialized object

Size note:

- A list can hold a very large number of elements, but the practical limit is usually memory, latency, and how the application accesses the data
- Very large lists are usually a poor fit if the application needs frequent middle-element lookup or index-based deletion

Note on type mismatch:

- If a key already stores a `HASH`, commands such as `LPUSH` will fail with `WRONGTYPE`
- Redis does not convert the existing key into a list; the key keeps its original type until it is deleted

### Set

Sets store unique, unordered members.

Core operations developers should know:

- `SADD`, `SREM`
- `SMEMBERS`
- `SISMEMBER`
- `SCARD`
- `SINTER`, `SUNION`, `SDIFF`
- `SINTERSTORE`, `SUNIONSTORE`, `SDIFFSTORE`
- `SSCAN`
- `SMOVE`
- `SPOP`
- `SRANDMEMBER`

Common use cases:

- tags
- membership tracking
- deduplication
- access control groups

### Sorted Set

Sorted sets store unique members with scores and are useful when ranking or ordering matters.

Core operations developers should know:

- `ZADD`, `ZREM`
- `ZRANGE`, `ZREVRANGE`
- `ZRANGEBYSCORE`, `ZREVRANGEBYSCORE`
- `ZINCRBY`
- `ZSCORE`
- `ZCARD`
- `ZRANK`, `ZREVRANK`
- `ZCOUNT`
- `ZPOPMIN`, `ZPOPMAX`
- `ZMSCORE`
- `ZRANGESTORE`
- `ZINTER`, `ZUNION`, `ZDIFF`
- `ZINTERSTORE`, `ZUNIONSTORE`, `ZDIFFSTORE`
- `ZSCAN`

Common use cases:

- leaderboards
- priority queues
- scheduling and delayed execution
- ordered windows of recent activity

### Stream

Streams are append-only event logs designed for event processing and consumer groups.

Core operations developers should know:

- `XADD`, `XDEL`
- `XRANGE`, `XREVRANGE`
- `XLEN`
- `XREAD`, `XREADGROUP`
- `XGROUP CREATE`, `XGROUP SETID`
- `XGROUP DESTROY`, `XGROUP DELCONSUMER`
- `XACK`
- `XPENDING`
- `XCLAIM`, `XAUTOCLAIM`
- `XTRIM`
- `XINFO`
- `XSETID`

Common use cases:

- event pipelines
- reliable message delivery
- audit trails
- asynchronous work queues

### Bitmap

Bitmaps are string values treated as bit arrays.

Core operations developers should know:

- `SETBIT`, `GETBIT`
- `BITCOUNT`
- `BITOP`
- `BITPOS`
- `BITFIELD`
- `BITFIELD_RO`

Common use cases:

- presence flags
- feature enrollment
- compact boolean state
- daily activity tracking

### HyperLogLog

HyperLogLog is used for approximate cardinality counting with low memory usage.

Mathematically, HyperLogLog estimates the number of distinct values by hashing each item and tracking the pattern of leading zeroes in the hash output across multiple registers. More leading zeroes usually means the item is rarer in the observed hash space, and the combined register state gives an estimate of total distinct elements.

Simple example:

- If you add 1,000 page-view user IDs and many of them repeat, HyperLogLog may estimate the unique count as something like `973` instead of `1000`.
- The value is intentionally approximate, but the memory use stays very small compared with storing all 1,000 IDs.
- This makes it useful when you need a fast, low-memory estimate of unique visitors, unique events, or distinct sessions.

Core operations developers should know:

- `PFADD`
- `PFCOUNT`
- `PFMERGE`

Common use cases:

- approximate unique visitors
- approximate distinct event counts
- large-scale counting where exact cardinality is not required
- fraud detection

Fraud detection is often about identifying unusual cardinality patterns like:

“Too many unique cards from one IP”
“Too many accounts using one device”
“One phone number linked to thousands of users”
“Sudden spike in unique identities”

### Geospatial Indexes

Geospatial commands are built on sorted sets and are used for location-aware search.

Core operations developers should know:

- `GEOADD`
- `GEODIST`
- `GEOPOS`
- `GEOHASH`
- `GEOSEARCH`
- `GEOSEARCHSTORE`

Common use cases:

- nearby store lookup
- delivery or ride-hailing radius search
- location-aware recommendations
- nearest-asset tracking

### Java and Python Data Type Mapping

Redis does not store Java or Python objects directly. Application data must be mapped to Redis data structures, usually with a serializer or client library.

#### Practical mapping guide

| Java type | Python type | Common Redis type | Typical use |
| --- | --- | --- | --- |
| `String` | `str` | String | cache values, tokens, flags |
| `long`, `int` | `int` | String with numeric commands | counters, rate limits |
| `Map<String, String>` | `dict` | Hash | user profile, session metadata |
| `List<T>` | `list` | List or Stream | queue, ordered events |
| `Set<T>` | `set` | Set | membership, tags |
| `Map<String, double>` | `dict` | Sorted Set | leaderboard, ranking |
| `byte[]` | `bytes` | String | serialized payloads, binary blobs |
| POJO / record | dataclass / dict | Hash or serialized String | application object |

#### Example mappings

- Java `Map<String, String>` representing a user profile maps naturally to a Redis `Hash`.
- Python `int` used for a visit counter maps naturally to a Redis `String` value updated with `INCR`.
- Java `List<String>` representing a job queue maps naturally to a Redis `List`.
- Python `set` of tags maps naturally to a Redis `Set`.

#### Serialization note

- If the object is complex, many teams store it as JSON in a Redis `String`.
- If individual fields must be updated independently, a `Hash` is usually better than storing one large serialized blob.
- If ordering, ranking, or event replay matters, choose `List`, `Sorted Set`, or `Stream` instead of a plain object serialization.

## Expiration and TTL

Redis supports key expiration. TTL helps manage cache freshness and memory usage.

Common TTL and lifecycle commands:

- `EXPIRE`
- `PEXPIRE`
- `EXPIREAT`
- `PEXPIREAT`
- `TTL`
- `PTTL`
- `PERSIST`

Example target:

- Temporary data such as sessions, OTP codes, and presence markers should usually have explicit TTLs instead of relying on manual cleanup.
- TTL values should match the business need, for example tens of seconds for presence and minutes for session inactivity windows.

Examples:

```text
SET session:1001 "active" EX 1800
TTL session:1001
```

## Atomic Operations

Most Redis commands are atomic at the command level. This makes Redis useful for counters, rate limits, and coordination workflows.

Delete and removal reference:

| Data type | Delete command | Example |
| --- | --- | --- |
| Any key | `DEL` | `DEL user:1` |
| String field-level overwrite | `SET` with a new value | `SET user:1 "new value"` |
| Hash field | `HDEL` | `HDEL user:1 name` |
| List item from front or back | `LPOP` / `RPOP` | `LPOP queue:1` |
| Set member | `SREM` | `SREM tags redis` |
| Sorted set member | `ZREM` | `ZREM leaderboard user1` |
| Stream entry | `XDEL` | `XDEL events 1690000000000-0` |

## Persistence

### Persistence Choice

```mermaid
flowchart LR
    A[Need durability] --> B{Recovery need}
    B -->|Point-in-time backups| C[RDB]
    B -->|More complete write history| D[AOF]
    B -->|Both fast restore and durability balance| E[RDB plus AOF]
```

- RDB is efficient for backups and faster restart scenarios.
  Example target: RDB is often chosen when point-in-time backup and faster restart behavior matter more than capturing every individual write.
- AOF provides a more complete command history for recovery.
  Example target: AOF is often chosen when the tolerated data-loss window must be smaller than what snapshot intervals allow.
- Persistence strategy should match recovery point and recovery time requirements.

## Replication

Replication copies data from a primary to one or more replicas. It improves availability and can reduce read pressure on the primary.

Example target:

- In a healthy same-datacenter deployment, replication lag is often expected to remain very low, commonly under 100 ms.

## Eviction Policies

Redis eviction is the memory-pressure behavior that applies when `maxmemory` is reached. It is separate from key expiration:

- expiration removes keys because their TTL has ended
- eviction removes keys because Redis needs room for new data

The configured policy determines which keys Redis can remove under memory pressure.

| Policy | What it can evict | How it chooses keys | Good fit | Pitfall |
| --- | --- | --- | --- | --- |
| `noeviction` | Nothing | Writes fail instead of deleting keys | Workloads where data loss is not acceptable | Applications must handle write errors when memory is full |
| `allkeys-lru` | Any key | Least recently used keys are removed first | Cache workloads with broad key access | A hot-but-important key can still be evicted if memory pressure is high |
| `allkeys-lfu` | Any key | Least frequently used keys are removed first | Caches with stable hot sets | A recently warm key may be removed if it is not accessed often enough |
| `volatile-lru` | Only keys with TTL | Least recently used TTL keys are removed first | Mixed workloads where only cache keys should expire under pressure | If too few keys have TTL, Redis may still run out of room for writes |
| `volatile-lfu` | Only keys with TTL | Least frequently used TTL keys are removed first | TTL-based cache layers with predictable access patterns | Non-TTL data is protected, so memory pressure can still block writes |
| `volatile-random` | Only keys with TTL | Random TTL keys are removed | Simple TTL-heavy workloads | Unpredictable key loss makes it a poor fit for most production caches |
| `volatile-ttl` | Only keys with TTL | Keys with the shortest remaining TTL are removed first | Systems where the soonest-expiring data should go first | Short TTL does not always mean low business importance |

Example target:

- Unexpected evictions should normally remain at zero unless eviction is an intentional behavior of the workload, such as caching.
- If you are building a cache, pick an eviction policy deliberately instead of relying on the default or leaving it unspecified.
- If data loss is unacceptable, use `noeviction` and make the application handle `OOM` errors explicitly.

#### Recommendations

- Use `noeviction` for databases where the application must never silently lose data.
- Use `allkeys-lru` when the whole keyspace is cache-like and the most recently used data should stay hot.
- Use `allkeys-lfu` when frequency is more important than recency.
- Use `volatile-*` policies only when your application already marks evictable keys with TTL.
- Size memory for the real working set, not the full raw dataset, if eviction is meant to be part of the design.

#### Common pitfalls

- Confusing TTL expiration with eviction. TTL removes keys on schedule; eviction removes keys under memory pressure.
- Using a `volatile-*` policy but forgetting to set TTLs on the keys you expect to be evicted.
- Assuming eviction is harmless. It is intentional data removal and should be treated as part of the data-loss model.
- Assuming `allkeys-*` only affects cache keys. It can remove any key in the database.
- Treating `noeviction` as a performance setting. It is a safety setting that shifts pressure back to the application.

## Transactions and Lua

- `MULTI` and `EXEC` allow grouped execution.
- Lua scripts support server-side logic with atomic execution. See [Redis Lua Scripting](./23-redis-lua-scripting.md) for a full chapter on `EVAL`, `EVALSHA`, and common patterns.

## Pub/Sub and Streams

- Pub/Sub supports transient message delivery.
- Streams support persistent event consumption patterns with consumer groups.

### Stream Use Cases

Common Redis Stream use cases:

- event ingestion
- work queues
- audit trails
- real-time notifications
- asynchronous processing
- change-data pipelines
- IoT telemetry
- retry and dead-letter handling

Common Stream commands:

- `XADD` to append an event
- `XRANGE` and `XREVRANGE` to read stream history
- `XREAD` and `XREADGROUP` to consume entries
- `XGROUP CREATE` to create a consumer group
- `XACK` to acknowledge successful processing
- `XPENDING` to inspect unprocessed entries
- `XCLAIM` or `XAUTOCLAIM` to recover abandoned messages

Simple example:

```text
XADD orders * orderId 1001 status created amount 87.70
XGROUP CREATE orders order-workers 0 MKSTREAM
XREADGROUP GROUP order-workers worker-1 COUNT 10 BLOCK 5000 STREAMS orders >
XACK orders order-workers 1710000000000-0
```

Practical note:

- Use Streams when message durability and replay matter
- Use Pub/Sub when transient notification is enough and replay is not needed

## Naming Conventions

Use structured key names such as:

```text
app:user:1234:profile
cache:product:9981
session:web:abcd1234
```

## Summary

Understanding data types, expiration, persistence, replication, and memory behavior is essential before designing or operating Redis-based solutions.

## Key Discovery and Inspection

When you need to inspect keys at scale, use the `SCAN` family rather than `KEYS`.

Common commands:

- `SCAN`
- `HSCAN`
- `SSCAN`
- `ZSCAN`

Practical note:

- `SCAN` is cursor-based and safer for large keyspaces than `KEYS`
- use type-specific scan commands when you need to inspect members or fields inside a structure

## Lab

### Objective

Practice the common Redis data types, inspect their behavior, and confirm TTL handling.

### Tasks

| # | Task | Example commands |
| --- | --- | --- |
| 1 | Work with strings | `SET`, `GET`, `INCRBY`, `EXPIRE`, `TTL` |
| 2 | Work with hashes | `HSET`, `HGET`, `HMGET`, `HEXISTS` |
| 3 | Work with lists | `LPUSH`, `RPUSH`, `LRANGE`, `LPOP` |
| 4 | Work with sets | `SADD`, `SISMEMBER`, `SCARD`, `SMEMBERS` |
| 5 | Work with sorted sets | `ZADD`, `ZRANGE`, `ZINCRBY`, `ZRANK` |
| 6 | Work with streams | `XADD`, `XRANGE`, `XGROUP CREATE`, `XREADGROUP`, `XACK` |
| 7 | Work with bitmaps | `SETBIT`, `GETBIT`, `BITCOUNT` |
| 8 | Work with HyperLogLog | `PFADD`, `PFCOUNT` |
| 9 | Work with geospatial data | `GEOADD`, `GEOSEARCH` |
| 10 | Implement a bounded queue | `RPUSH`, `LTRIM`, `LPOP` |
| 11 | Compare counters | `SET`, `INCRBY`, `HINCRBY`, `HGETALL` |

# Find total number of keys 


```
redis-cli DBSIZE
```

```
redis-cli info keyspace
```

# Size of keys

Use SCAN to iterate keys safely, then MEMORY USAGE to measure each key.

```sh
redis-cli --scan --pattern '*' | while read -r key; do
  bytes=$(redis-cli MEMORY USAGE "$key")
  printf "%s %s\n" "$bytes" "$key"
done | sort -nr | head -20
```

That gives you the biggest keys first.

For value-type-specific checks:

- strings: STRLEN key
- hashes: HLEN key
- lists: LLEN key
- sets: SCARD key
- sorted sets: ZCARD key
- streams: XLEN key
