# Redis CLI Commands Lab

## Objective

This lab helps learners practice the most common `redis-cli` commands used by developers and administrators.

By the end of the lab, the learner should be able to:

- connect to Redis with `redis-cli`
- create and inspect common data types
- work with TTLs and key inspection
- use `SCAN` safely
- check health, memory, replication, and persistence
- inspect ACL and cluster information

## Prerequisites

- a Redis instance or test cluster is available
- `redis-cli` is installed
- the learner has valid connection details
- the lab is performed in a non-production environment

## Lab Setup

Replace placeholders as needed:

```text
export REDIS_HOST=127.0.0.1
export REDIS_PORT=6379
```

Basic connection:

```text
redis-cli -h $REDIS_HOST -p $REDIS_PORT
```

If authentication is required:

```text
redis-cli -h $REDIS_HOST -p $REDIS_PORT -a <password>
```

If TLS is required:

```text
redis-cli -h $REDIS_HOST -p $REDIS_PORT
```

Note:

- username-based authentication and TLS examples require a Redis build that supports those features

## Part 1: Verify Connectivity

Run:

```text
PING
INFO server
```

Verify:

- `PING` returns `PONG`
- `INFO server` shows Redis version details

## Part 2: Work with Strings and TTL

Run:

```text
SET lab:string hello
GET lab:string
SET lab:temp session EX 120
TTL lab:temp
DEL lab:string
```

Verify:

- the string value is returned correctly
- the temporary key shows a positive TTL
- deleted keys no longer exist

## Part 3: Work with Hashes

Run:

```text
HSET lab:user:1001 name Alice role developer team platform
HGET lab:user:1001 name
HGETALL lab:user:1001
HLEN lab:user:1001
```

Verify:

- the expected fields and values are stored
- the field count matches the inserted data

## Part 4: Work with Lists, Sets, and Sorted Sets

Run:

```text
LPUSH lab:jobs job1 job2
LRANGE lab:jobs 0 -1

SADD lab:tags redis training cache
SMEMBERS lab:tags

ZADD lab:leaderboard 100 alice 120 bob 95 carol
ZREVRANGE lab:leaderboard 0 -1 WITHSCORES
```

Verify:

- list order is visible
- set members are stored
- sorted set scores appear in descending order with `ZREVRANGE`

## Part 5: Inspect Keys Safely

Run:

```text
TYPE lab:user:1001
EXISTS lab:user:1001
SCAN 0 MATCH lab:* COUNT 100
```

Verify:

- the key type is correct
- the key exists
- `SCAN` returns matching lab keys without using `KEYS *`

## Part 6: Check Memory and Performance Signals

Run:

```text
INFO memory
MEMORY USAGE lab:user:1001
INFO commandstats
SLOWLOG LEN
LATENCY LATEST
```

Verify:

- memory information is visible
- a specific key memory size can be inspected
- command and latency sections return data

## Part 7: Check Persistence and Replication

Run:

```text
INFO persistence
INFO replication
ROLE
```

Verify:

- persistence status is visible
- replication role is visible
- `ROLE` matches the expected server role

## Part 8: Check ACL and Module Information

Run:

```text
ACL USERS
ACL WHOAMI
MODULE LIST
```

Verify:

- ACL users are listed if ACLs are enabled
- the authenticated user is shown
- loaded modules are visible

## Part 9: Cluster Checks

If the environment is a Redis cluster, run:

```text
INFO server
INFO replication
```

Or from the shell:

```text
redis-cli --cluster check $REDIS_HOST:$REDIS_PORT
```

Verify:

- node identity and runtime details are visible
- replication state is healthy

Practical note:

- Skip this section if the environment is not clustered.

## Part 10: Negative Testing

Try a few safe negative checks:

```text
GET lab:missing:key
TTL lab:missing:key
```

Verify:

- missing keys return null behavior rather than a crash or unexpected output
- the learner understands how Redis reports absent data

## Cleanup

Run:

```text
DEL lab:temp
DEL lab:user:1001
DEL lab:jobs
DEL lab:tags
DEL lab:leaderboard
```

Verify:

- the lab keys are removed

## Reflection Questions

1. Which commands are most useful for developers during normal feature work?
2. Which commands are most useful for admins during incident response?
3. Why is `SCAN` preferred over `KEYS *` in larger environments?
4. Which command would you use first to check replication health?
5. Which command would you use first to inspect memory pressure?

## Success Criteria

The learner has completed the lab successfully if they can:

- connect to Redis correctly
- create and inspect common Redis data types
- use key inspection commands safely
- retrieve basic health and operational information
- explain the difference between developer-focused and admin-focused CLI usage
