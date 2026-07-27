# Redis in Practice: Developer's Guide

This guide complements the training chapters by showing how common Redis use cases can be implemented in practice. It focuses on data models, key naming, command patterns, and operational considerations for developers.

## How to Use This Guide

Use this document when you need to move from concept to implementation. Each section includes:

- When to use the pattern
- Suggested key design
- Example data model
- Common Redis operations
- Design notes and cautions

## Key Naming Conventions

Use structured, predictable key names. Good examples:

- `app:user:1001:profile`
- `chat:room:22:messages`
- `presence:user:1001`
- `leaderboard:weekly`
- `stream:orders`

Recommendations:

- Keep names readable and consistent.
- Include entity type and identifier.
- Use environment prefixes if multiple environments share infrastructure.
- Keep related keys easy to locate by pattern.

## 1. Live Notifications with Pub/Sub

### When to Use

Use Pub/Sub when connected consumers need immediate broadcast delivery and missed messages do not need to be replayed.

### Example Use Case

In-app notification popups for active users.

### Data Model

Channel names:

- `notify:user:1001`
- `notify:group:sales`
- `notify:system`

There is no stored message history in basic Pub/Sub. Messages are pushed to active subscribers only.

### Common Operations

Publish a message:

```text
PUBLISH notify:user:1001 "{\"type\":\"banner\",\"text\":\"Build completed\"}"
```

Subscribe from a client:

```text
SUBSCRIBE notify:user:1001
```

Subscribe to a pattern:

```text
PSUBSCRIBE notify:user:*
```

### Design Notes

- Keep payloads small.
  Example target: For many notification systems, payloads in the low KB range are easier to handle than large multi-hundred-KB or MB-scale messages.
- Put routing information in the channel name.
- Add a durable fallback path if users must receive missed notifications after reconnect.

### Common Caution

Pub/Sub is not a message queue. If the subscriber is disconnected, the message is gone. Use streams or another durable system when missed delivery is not acceptable.

## 2. Reliable Event Processing with Streams

### When to Use

Use streams when events must be retained, acknowledged, replayed, or processed by multiple workers.

### Example Use Case

Order events sent from a web application to backend workers.

### Data Model

Stream key:

- `stream:orders`

Consumer group names:

- `orders:billing`
- `orders:inventory`

Message fields:

- `order_id`
- `event_type`
- `user_id`
- `amount`
- `created_at`

### Common Operations

Add an event:

```text
XADD stream:orders * order_id 501 event_type created user_id 1001 amount 249.00
```

Create a consumer group:

```text
XGROUP CREATE stream:orders orders:billing 0
```

Read from the group:

```text
XREADGROUP GROUP orders:billing worker-1 COUNT 10 BLOCK 5000 STREAMS stream:orders >
```

Acknowledge processed events:

```text
XACK stream:orders orders:billing 1712323232323-0
```

Inspect pending work:

```text
XPENDING stream:orders orders:billing
```

### Design Notes

- Use one stream per logical event flow.
- Use consumer groups for parallel workers.
- Define a retention strategy so streams do not grow without bound.

### Common Caution

Streams require operational cleanup and monitoring. Unacknowledged entries can accumulate if workers fail.

## 3. Leaderboards with Sorted Sets

### When to Use

Use sorted sets when you need fast rank and score retrieval.

### Example Use Case

Weekly game leaderboard.

### Data Model

Key:

- `leaderboard:weekly`

Member:

- Player identifier such as `player:1001`

Score:

- Numeric score or timestamp

### Common Operations

Add or update score:

```text
ZADD leaderboard:weekly 1450 player:1001
```

Increase score:

```text
ZINCRBY leaderboard:weekly 50 player:1001
```

Get top 10:

```text
ZREVRANGE leaderboard:weekly 0 9 WITHSCORES
```

Get one player's rank:

```text
ZREVRANK leaderboard:weekly player:1001
```

### Design Notes

- Use separate keys for daily, weekly, and monthly boards.
- Store profile details in hashes and ranking in sorted sets.
- Consider TTL or rotation if leaderboards are time-bounded.

### Common Caution

If the same leaderboard receives a disproportionate share of total reads or writes for sustained periods, it can become a hotspot even in a cluster.

## 4. Presence Tracking with Expiring Keys

### When to Use

Use expiring keys when a presence or liveness signal should disappear automatically if the client stops refreshing it.

### Example Use Case

Track whether a user is online.

### Data Model

Key:

- `presence:user:1001`

Value:

- `online`

TTL:

- Often 15 to 60 seconds depending on heartbeat frequency

### Common Operations

Set user online with TTL:

```text
SET presence:user:1001 online EX 30
```

Refresh TTL:

```text
EXPIRE presence:user:1001 30
```

Check presence:

```text
GET presence:user:1001
TTL presence:user:1001
```

### Design Notes

- Refresh the key on each heartbeat from the client or gateway.
- Use short TTLs for fast disappearance of stale state.
- If presence needs to be audited, store audit events separately in a stream.

### Common Caution

Do not use presence keys as durable session records. Expiry is the design, not a failure. Presence keys often use TTLs in the 15 to 60 second range, which is far too short for durable identity or session history.

## 5. Session or Profile State with Hashes

### When to Use

Use hashes when storing multiple fields for one logical object.

### Example Use Case

Web session metadata.

### Data Model

Key:

- `session:web:abcd1234`

Fields:

- `user_id`
- `role`
- `last_seen`
- `ip`

Optional TTL:

- Set if the entire session object should expire

### Common Operations

Create session:

```text
HSET session:web:abcd1234 user_id 1001 role admin last_seen 1712323232 ip 10.1.2.3
EXPIRE session:web:abcd1234 1800
```

Read session:

```text
HGETALL session:web:abcd1234
```

Update one field:

```text
HSET session:web:abcd1234 last_seen 1712323299
```

### Design Notes

- Hashes are efficient for grouped attributes.
  Example target: Small to medium related fields, such as session or profile metadata, are usually better in a hash than split across many separate top-level keys.
- Apply TTL to the whole key when the full object should expire.
- Keep field names consistent across similar object types.

### Common Caution

Do not store unbounded historical activity inside one hash. Use streams or separate keys for history.

## 6. Rate Limiting with Counters and Expiry

### When to Use

Use counters with expiry for request limiting over a time window.

### Example Use Case

Limit login attempts per user per minute.

### Data Model

Key:

- `ratelimit:login:user:1001:2026-04-02T10:31`

Value:

- Incrementing request count

TTL:

- Match the rate-limit window

### Common Operations

Increment and expire:

```text
INCR ratelimit:login:user:1001:2026-04-02T10:31
EXPIRE ratelimit:login:user:1001:2026-04-02T10:31 60
```

Read count:

```text
GET ratelimit:login:user:1001:2026-04-02T10:31
```

### Design Notes

- Fixed-window limits are simple but can burst at boundaries.
- Sliding-window designs may need sorted sets or more advanced logic.

### Common Caution

If rate limiting is security-sensitive, be careful about race conditions and distributed edge cases.

## 7. Trending Topics with Sorted Sets

### When to Use

Use sorted sets when you need top-N retrieval by score and frequent score updates.

### Example Use Case

Trending hashtags for the last day.

### Data Model

Key:

- `trending:hashtags:daily`

Member:

- Hashtag text or ID

Score:

- Popularity score, weighted count, or time-decayed score

### Common Operations

Increase popularity:

```text
ZINCRBY trending:hashtags:daily 1 "#redis"
```

Fetch top 20:

```text
ZREVRANGE trending:hashtags:daily 0 19 WITHSCORES
```

### Design Notes

- Rotate keys by time period if trending is time-bounded.
- Use separate processing logic if scores require decay over time.

## 8. Device State Snapshot with Hashes

### When to Use

Use hashes for the latest known state of a device or service instance.

### Example Use Case

IoT device heartbeat and state snapshot.

### Data Model

Key:

- `device:1001:state`

Fields:

- `status`
- `battery`
- `temperature`
- `last_seen`

### Common Operations

Update device state:

```text
HSET device:1001:state status online battery 87 temperature 24.6 last_seen 1712323232
```

Read current state:

```text
HGETALL device:1001:state
```

### Design Notes

- Use hashes for current state.
- Use streams separately if you also need full event history.

## 9. Delayed or Time-Priority Work with Sorted Sets

### When to Use

Use sorted sets when items must be processed in time order.

### Example Use Case

Retry failed webhooks after a delay.

### Data Model

Key:

- `queue:webhook:retry`

Member:

- Retry job ID

Score:

- Unix timestamp for next eligible processing time

### Common Operations

Schedule retry:

```text
ZADD queue:webhook:retry 1712323600 retry:job:9001
```

Fetch due jobs:

```text
ZRANGEBYSCORE queue:webhook:retry -inf 1712323600 LIMIT 0 100
```

Remove claimed job:

```text
ZREM queue:webhook:retry retry:job:9001
```

### Design Notes

- Use the score as the scheduled timestamp.
- Pair with a durable detail record if the job payload is large.
  Example target: If the payload grows into the hundreds of KB or more, keep only an ID in the sorted set and store the job detail separately.

## 10. OTP or Verification Codes with Expiring Keys

### When to Use

Use expiring keys when tokens must be valid only for a short time.

### Example Use Case

One-time password for login verification.

### Data Model

Key:

- `otp:user:1001`

Value:

- Verification code such as `483921`

TTL:

- Commonly 60 to 300 seconds

### Common Operations

Create code:

```text
SET otp:user:1001 483921 EX 120
```

Validate code:

```text
GET otp:user:1001
DEL otp:user:1001
```

### Design Notes

- Delete the key after successful verification.
- Combine with rate limiting to reduce brute-force attempts.

## 11. Developer Design Checklist

Before choosing a Redis pattern, ask:

1. Does the data need to be durable?
2. Does the consumer need replay?
3. Is ordering important?
4. Does the object need TTL?
5. Is the state current-only or historical?
6. Will one key or channel become a hotspot?
7. How will memory be bounded?

## 12. Common Mistakes

- Using Pub/Sub when reliable delivery is required
- Storing history in one growing hash or string
- Forgetting TTL on temporary keys
  Example warning sign: Sessions, OTPs, or presence keys accumulate without expiry and memory keeps growing.
- Using one global hot leaderboard without thinking about scale
- Not separating current state from event history
- Allowing stream retention to grow without control

## Summary

Redis works best when the data model matches the access pattern. Good Redis design is less about using every feature and more about choosing the smallest correct structure for the requirement.
