# Redis CLI Commands Guide

## Purpose

This document provides a practical starting guide to common `redis-cli` commands for both developers and administrators.

It is intended to help with:

- connecting to Redis
- inspecting keys and values
- working with common data types
- checking health and configuration
- performing safe operational checks

## Basic Connection Examples

### Connect to a Local Redis Instance

```text
redis-cli
```

### Connect to a Remote Redis Instance

```text
redis-cli -h <host> -p <port>
```

### Connect with Authentication

```text
redis-cli -h <host> -p <port> -a <password>
```

### Connect with TLS

```text
redis-cli -h <host> -p <port>
```

Practical note:

- Use `-a` when the server requires a password.
- TLS and ACL examples require a Redis build that supports those features.

## First Commands to Get Started

### Check Connectivity

```text
PING
```

Expected result:

```text
PONG
```

### Check Server Info

```text
INFO server
```

### Check General Stats

```text
INFO stats
```

### Check Memory Info

```text
INFO memory
```

### Select a Database

```text
SELECT 0
```

Practical note:

- In Redis Cluster, logical database switching is not used the same way as in a non-clustered Redis deployment.

## Common Developer Commands

## Strings

### Set and Get a Value

```text
SET app:status active
GET app:status
```

### Set a Value with Expiry

```text
SET session:1001 online EX 300
TTL session:1001
```

### Delete a Key

```text
DEL app:status
```

## Counters

```text
SET login:count 0
INCR login:count
INCRBY login:count 5
DECR login:count
```

## Hashes

### Create and Read Hash Fields

```text
HSET user:1001 name Alice role admin
HGET user:1001 name
HGETALL user:1001
HKEYS user:1001
HLEN user:1001
```

## Lists

### Push and Read List Values

```text
LPUSH jobs pending1 pending2
RPUSH jobs pending3
LRANGE jobs 0 -1
LPOP jobs
```

## Sets

### Add and Read Set Members

```text
SADD tags redis cache performance
SMEMBERS tags
SISMEMBER tags redis
SCARD tags
```

## Sorted Sets

### Leaderboard Example

```text
ZADD leaderboard 100 alice 120 bob 95 carol
ZRANGE leaderboard 0 -1 WITHSCORES
ZREVRANGE leaderboard 0 2 WITHSCORES
ZSCORE leaderboard bob
```

## Key Inspection

### Check Whether a Key Exists

```text
EXISTS user:1001
```

### Find the Key Type

```text
TYPE user:1001
```

### Check Remaining TTL

```text
TTL session:1001
PTTL session:1001
```

### Rename a Key

```text
RENAME old:key new:key
```

## Safe Key Search

Use `SCAN` instead of `KEYS` in production-sized environments.

```text
SCAN 0 MATCH app1:* COUNT 100
```

Practical note:

- `KEYS *` can be disruptive on large databases because it scans the entire keyspace in one blocking operation.
- `SCAN` is safer because it iterates gradually.

## Common Admin Commands

## Health and Identity

### Check Server Role and Replication State

```text
INFO replication
ROLE
```

### Check Cluster Health

```text
INFO server
INFO replication
```

### Check Connected Clients

```text
INFO clients
CLIENT LIST
```

## Performance and Troubleshooting

### Check Command Statistics

```text
INFO commandstats
```

### Review Slow Commands

```text
SLOWLOG LEN
SLOWLOG GET 10
SLOWLOG RESET
```

### Review Latency Events

```text
LATENCY LATEST
LATENCY DOCTOR
```

## Memory Administration

### Review Memory Usage

```text
INFO memory
MEMORY STATS
MEMORY USAGE user:1001
```

### Review Configuration Related to Memory

```text
CONFIG GET maxmemory
CONFIG GET maxmemory-policy
```

## Persistence and Backup Checks

### Review Persistence Status

```text
INFO persistence
```

### Trigger an RDB Save

```text
BGSAVE
```

### Rewrite the AOF

```text
BGREWRITEAOF
```

Practical note:

- These commands should be used according to the operational SOP, not casually in production without understanding the load and storage impact.

## Configuration and ACL Administration

### Read Configuration

```text
CONFIG GET *
CONFIG GET appendonly
CONFIG GET dir
```

### View ACL Users

```text
ACL USERS
ACL LIST
ACL GETUSER default
```

### Confirm the Current Authenticated User

```text
ACL WHOAMI
```

## Module and Feature Checks

### List Loaded Modules

```text
MODULE LIST
```

### Check Command Availability

```text
COMMAND INFO GET
COMMAND COUNT
```

## Pub/Sub Testing

### Subscribe to a Channel

```text
SUBSCRIBE alerts
```

### Publish a Message

```text
PUBLISH alerts "redis test message"
```

Practical note:

- Use two terminal sessions for simple Pub/Sub testing: one subscriber and one publisher.

## Cluster-Aware CLI Examples

When working with Redis Cluster, use the cluster-aware mode:

```text
redis-cli -c -h <host> -p <port>
```

Useful cluster administration commands:

```text
redis-cli --cluster check <seed-node>:<port>
redis-cli --cluster info <seed-node>:<port>
redis-cli --cluster reshard <seed-node>:<port>
redis-cli --cluster add-node <new-node>:<port> <seed-node>:<port>
redis-cli --cluster del-node <seed-node>:<port> <node-id>
```

Practical note:

- `-c` tells `redis-cli` to follow `MOVED` and `ASK` redirections automatically.

## Useful Troubleshooting Patterns

### Check Whether a Key Is Too Large

```text
MEMORY USAGE app1:large:key
TYPE app1:large:key
```

### Check a User Can Access Only Its Own Keys

```text
redis-cli --user appuser --pass <password> GET app1:test
redis-cli --user appuser --pass <password> GET otherapp:test
```

Note:

- The `--user` ACL examples require Redis 6+ support and are not available on the classroom Redis 5.0.3 build.

### Check Replication Health Quickly

```text
INFO replication
```

What to look for:

- `role:master` or `role:slave` / `role:replica`
- connected replicas
- sync state
- lag or disconnect symptoms

## Commands to Use Carefully

- `KEYS *`
  Reason: blocks while scanning the full keyspace
- `FLUSHALL`
  Reason: deletes all keys in all databases
- `FLUSHDB`
  Reason: deletes all keys in the current database
- `CONFIG SET`
  Reason: changes runtime behavior and may have production impact
- `DEBUG` commands
  Reason: not for routine operational use

Practical recommendation:

- Restrict dangerous commands with ACLs for non-admin users.
- Use production SOPs for any destructive or configuration-changing command.

## Quick Command Cheat Sheet

### Developer Quick Start

```text
PING
SET mykey hello
GET mykey
SET temp:value 123 EX 60
TTL temp:value
HSET user:1 name Alice role dev
HGETALL user:1
LPUSH jobs job1 job2
LRANGE jobs 0 -1
SADD tags redis cache
SMEMBERS tags
ZADD leaderboard 10 alice 20 bob
ZREVRANGE leaderboard 0 -1 WITHSCORES
SCAN 0 MATCH user:* COUNT 100
```

### Admin Quick Start

```text
PING
INFO server
INFO memory
INFO replication
INFO persistence
INFO clients
INFO commandstats
SLOWLOG GET 10
LATENCY DOCTOR
ACL USERS
MODULE LIST
INFO server
```

## Summary

`redis-cli` is the fastest way to learn Redis behavior and verify operational state. Developers mainly use it to understand keys, data types, TTLs, and application behavior. Administrators mainly use it to inspect health, replication, persistence, ACLs, and cluster state.
