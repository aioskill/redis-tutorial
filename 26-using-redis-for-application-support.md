# Using Redis for Application Support

## Scope

This chapter covers classic application-support patterns that Redis can handle well:

- recent logs
- counters and statistics
- IP-to-location lookup
- application configuration
- service discovery and heartbeat-style presence

The goal is to show how Redis can support an application, not replace the primary system of record.

## Why Redis Fits Application Support

Redis is useful for support tasks because it is:

- fast
- simple to query
- good for temporary or derived data
- suitable for counters, lookups, and short-lived operational state

In practice, Redis is often used as a support layer for:

- logs that only need to keep the most recent entries
- counters that must update quickly
- cached lookups such as IP-to-country mapping
- runtime configuration that services read frequently
- service registry and heartbeat data

## Pattern Overview

```mermaid
flowchart TD
    A[Application support need] --> B{Recent events?}
    B -->|Yes| C[Bounded log list or stream]
    A --> D{Fast counter or statistic?}
    D -->|Yes| E[Counter or hash]
    A --> F{Lookup data?}
    F -->|Yes| G[Cache or hash]
    A --> H{Runtime configuration?}
    H -->|Yes| I[Hash or string config]
    A --> J{Service discovery?}
    J -->|Yes| K[Set + TTL heartbeat]
```

## Recent Logs

Use Redis to keep the most recent application log entries when you only need a rolling window.

Common model:

- `LIST` for simple recent-log buffers
- `STREAM` when you want retention, replay, or consumer groups

Example recent-log pattern with a bounded list:

```text
LPUSH app:logs "2026-05-26 10:00:01 INFO Order accepted"
LTRIM app:logs 0 99
```

Practical note:

- This keeps the latest 100 log entries.
- Use `STREAM` if you need durable event consumption instead of a simple rolling buffer.

Example target:

- The application should be able to inspect the last few log entries without reading a full log file.

## Counters and Statistics

Counters are one of the strongest Redis use cases.

Typical commands:

```text
INCR app:stats:page_views
INCRBY app:stats:requests 25
HINCRBY app:stats:errors status_500 1
HINCRBY app:stats:errors status_404 1
```

Python example:

```python
import redis

DB_ENDPOINT = "<db-endpoint>"
DB_PORT = 12000  # replace with your database port

r = redis.Redis(host=DB_ENDPOINT, port=DB_PORT, decode_responses=True)

def record_request():
    r.incr("app:stats:requests")

def record_error(code: str):
    r.hincrby("app:stats:errors", code, 1)
```

Why this fits:

- counters update quickly
- grouped statistics fit naturally in a hash
- the application can read or reset counters without expensive database queries
- connect the service to the Redis Enterprise database endpoint shown in the Cluster Manager UI, not the admin portal port

Example target:

- Counters should update in constant time and remain easy to aggregate for dashboards or reports.

## IP-to-Location Lookup

Use Redis as a cache for lookup data that changes rarely but is read often.

Practical model:

- key: `geo:ip:<address>`
- value: country, city, region, or a JSON blob from an external GeoIP source

Example commands:

```text
SET geo:ip:192.168.1.10 "Pune, IN"
GET geo:ip:192.168.1.10
```

Python example:

```python
def cache_location(ip: str, location: str):
    r.set(f"geo:ip:{ip}", location, ex=86400)

def lookup_location(ip: str):
    return r.get(f"geo:ip:{ip}")
```

Why this fits:

- the lookup is read-heavy
- cached results reduce repeated work
- TTL lets you refresh stale location data periodically

Example target:

- Frequently requested IP addresses should be served from Redis instead of recomputing the lookup every time.

## Application Configuration

Redis can store configuration values that services read at startup or refresh periodically.

Practical model:

- use a hash for related settings
- use a string for a single flag or value

Example commands:

```text
HSET app:config checkout_timeout 30 feature_new_ui enabled api_mode strict
HGETALL app:config
```

Python example:

```python
def load_config():
    return r.hgetall("app:config")
```

Why this fits:

- configuration is often read more than it is written
- hashes keep related settings together
- a service can reload configuration without redeploying

Example target:

- The application should be able to read runtime configuration from Redis with low latency and predictable key names.

## Service Discovery and Heartbeats

Redis is often used to track which application instances are currently alive.

Practical model:

- each service instance writes a heartbeat key with a TTL
- a set tracks the active members

Example commands:

```text
SADD service:checkout:instances checkout-1
SET service:checkout:heartbeat:checkout-1 "up" EX 30
SMEMBERS service:checkout:instances
```

Refresh the heartbeat periodically:

```text
SET service:checkout:heartbeat:checkout-1 "up" XX EX 30
```

Why this fits:

- TTL makes stale instances disappear automatically
- a set makes the current member list easy to inspect
- the pattern is useful for lightweight service discovery and health signaling

Example target:

- If an instance stops renewing its heartbeat, it should disappear from the active set after the TTL window.

## Operational Notes

- Use clear prefixes such as `app:logs`, `app:stats`, `app:config`, and `service:<name>`.
- Keep log buffers bounded so they do not grow forever.
- Use TTLs for temporary support data.
- Decide early whether the data is just a cache or part of an operational control path.
- Use Streams when you need durable event processing rather than a short-lived buffer.

## Common Mistakes

- treating Redis as a full log archive
- allowing counters to grow without a reset or retention plan
- storing long-lived config without any change process
- using a simple list for data that really needs replay or consumer tracking
- forgetting that heartbeat keys need TTL refresh logic

## Summary

Redis is a strong fit for application support patterns where the data is operational, fast-moving, and often temporary.

Good uses include:

- recent logs
- counters and statistics
- cached lookups
- runtime configuration
- service discovery and heartbeat tracking
