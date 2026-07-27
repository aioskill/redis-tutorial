# Creating Real-Time Applications

## Why Redis Fits Real-Time Workloads

Redis is well suited for real-time systems because it offers low latency, atomic operations, and data structures that map directly to common event-driven patterns.

## Typical Real-Time Use Cases

- Live notifications
- Leaderboards
- Chat systems
- Presence tracking
- Rate limiting
- Event streaming
- Real-time dashboards
- Recommendation systems

## Recommended Building Blocks

### Real-Time Pattern Selection

```mermaid
flowchart TD
    A[Real-time requirement] --> B{Need message durability?}
    B -->|No| C[Pub/Sub]
    B -->|Yes| D[Streams]
    A --> E{Need ranking?}
    E -->|Yes| F[Sorted Sets]
    A --> G{Need temporary presence or session state?}
    G -->|Yes| H[Expiring Keys]
    A --> I{Need compact object storage?}
    I -->|Yes| J[Hashes]
```

## Practical Examples for Pattern Selection

### When to Choose Pub/Sub

Use Pub/Sub when messages are short-lived and subscribers only need to receive them while they are connected.

Example target:

- Pub/Sub is a good fit when losing a message during subscriber disconnect is acceptable.

Pub/Sub fan-out behavior:

- One channel can have multiple active subscribers.
- When a message is published to that channel, Redis fans it out to all connected subscribers on that channel.
- Pub/Sub does not store the message for later replay, so an offline subscriber does not receive missed messages after reconnect.
- Delivery guarantee is best effort to active subscribers only, so Pub/Sub should be treated as at-most-once and transient.
- There is no small fixed per-channel subscriber cap; practical scale depends on server memory, network throughput, client drain speed, and message rate.

Practical examples:

- Live sports score push to connected web clients
- In-app notification popups
- Real-time dashboard refresh signals
- Chat room typing indicators
- Temporary status broadcasts such as `service-online` or `service-busy`

Do not prefer Pub/Sub when:

- Messages must be replayed later
- Consumers may disconnect and still need missed events
- Delivery tracking is required

### Pub/Sub Versus Kafka

Redis Pub/Sub and Kafka both broadcast messages, but they solve different problems.

| Aspect | Redis Pub/Sub | Kafka |
|---|---|---|
| Delivery model | Fan-out to active subscribers on a channel | Durable topic-based log with consumers reading records |
| Message retention | No replay after disconnect | Retained for replay and reprocessing |
| Subscriber groups | Simple subscriber fan-out | Consumer groups with offset tracking |
| Typical fit | Live notifications, transient UI updates, presence signals | Event pipelines, durable processing, audit trails |
| Operational weight | Lightweight and low latency | Heavier, but built for durable stream processing |

### When to Choose Streams

Use streams when events must be retained, replayed, or processed by consumer groups.

Example target:

- Streams are a better fit when consumers may disconnect and still need to process missed events later.

Practical examples:

- Order event processing pipeline
- Payment event handoff between services
- Audit event collection
- IoT telemetry ingestion
- Background job queue with worker groups
- Reliable notification processing where missed messages are unacceptable

Do not prefer streams when:

- You only need lightweight fire-and-forget broadcasting
- The operational overhead of retention and consumer tracking is unnecessary

### When to Choose Sorted Sets

Use sorted sets when ranking or ordered retrieval is important.

Example target:

- Sorted sets are a strong fit when the application frequently needs top-N queries, rank lookups, or score-based ordering.

Practical examples:

- Gaming leaderboards
- Top-selling products
- Trending hashtags
- Top users by activity score
- Rate-limited ranking by score or time
- Time-priority queues where the score is a timestamp

Do not prefer sorted sets when:

- You only need a simple unordered collection
- Ranking and ordering are not part of the use case

### When to Choose Recommendation Systems

Use Redis to support recommendation systems when the application needs to rank or retrieve the most relevant items quickly.

Example target:

- Recommendation systems are a strong fit when the application needs to return similar products, articles, songs, or users based on score or affinity.

Practical examples:

- Similar products on an e-commerce page
- Related articles in a knowledge base
- Suggested songs or movies
- “People you may know” suggestions
- Top items for a user segment based on score or interest

Common Redis building blocks:

- `SORTED SET` for ranked candidate lists
- `HASH` for item metadata
- `SET` for membership or audience grouping
- `STREAM` when recommendations are generated from a live event pipeline

Why this fits:

- the application can precompute or maintain a scored candidate set
- top-N recommendations are fast to retrieve
- the result can be updated incrementally as user behavior changes

Do not prefer this model when:

- you need full semantic search across large document collections and a dedicated search or vector engine is a better fit
- the ranking model must be recalculated from scratch for every request

### When to Choose Expiring Keys

Use expiring keys when the value is temporary and should disappear automatically.

Example target:

- TTLs for presence or short-lived state are often in the range of 15 to 60 seconds, while verification codes are often minutes rather than hours.

Practical examples:

- User presence markers
- Session tokens
- Short-lived verification codes
- Rate-limit counters with rolling expiry
- Distributed lock keys with timeout
- Temporary shopping cart reservations

Do not prefer expiring keys when:

- State must be retained for auditing or replay
- The application cannot tolerate automatic expiry

### When to Choose Hashes

Use hashes when you need compact storage for grouped attributes of one object.

Example target:

- Hashes are often a better fit than many separate top-level keys when storing small to medium groups of related fields such as profile or session metadata.

Practical examples:

- User profile state
- Session metadata
- Device metadata
- Order summary fields
- Per-user preference settings
- Real-time scoreboard metadata separate from ranking score

Do not prefer hashes when:

- You need ordering between records
- You need durable event history rather than object state

### Quick Mapping Guide

| Use Case | Recommended Pattern | Why |
|---|---|---|
| Typing indicator | Pub/Sub | Very fast and transient |
| Reliable event queue | Streams | Supports retention and consumers |
| Player ranking | Sorted Set | Built for score-based order |
| Recommendation systems | Sorted Set or Vector-backed ranking | Returns ranked similar items quickly |
| Online user marker | Expiring Key | Automatically disappears when stale |
| User session details | Hash | Compact field-value storage |
| Fraud event pipeline | Streams | Durable and replayable |
| Trending topic list | Sorted Set | Easy top-N retrieval |
| One-time OTP code | Expiring Key | Short-lived by design |
| Live market ticker push | Pub/Sub | Broadcast to active clients |
| Device state snapshot | Hash | Structured current state |



## Design Considerations

- Keep payloads compact
  Example target: Payloads in the low KB range are usually easier to handle than repeatedly sending large multi-hundred-KB or MB-scale messages.
- Use predictable key naming
- Set TTLs for transient state
  Example target: Temporary keys should usually have explicit expiration from creation time, not be left to manual cleanup.
- Plan for backpressure in event consumers
  Example target: Consumer lag should be monitored so a slow worker does not let stream or queue backlog grow without control.
- Decide whether message durability is required

## Example Patterns

### Chat Presence

- Set `presence:user:<id>` with a short TTL
- Refresh it periodically while the user is online

### Leaderboard

- Use a sorted set with player score as the sort value

### Notification Queue

- Publish instant notifications with Pub/Sub
- Use streams when messages must be retained and processed reliably

### Stock Ticker Over WebSocket

Use Redis Pub/Sub as the backend broadcast bus when a market-data service needs to push live price updates to many browser clients through a WebSocket server.

Typical flow:

1. A market-price service publishes price updates to a Redis channel such as `ticker:stocks`.
2. A WebSocket server subscribes to that Redis channel.
3. The WebSocket server fan-outs each received update to all connected browser clients watching that symbol or market.
4. If a client disconnects, it stops receiving updates until it reconnects.

Why this pattern works:

- Redis Pub/Sub handles low-latency broadcast from the producer to the WebSocket tier.
- The WebSocket server handles client fan-out at the application layer.
- Multiple browser sessions can subscribe to the same stock feed at the same time.
- The pattern is appropriate when the latest price matters more than replaying missed ticks.

Operational note:

- This is a live feed pattern, not a historical market-data archive.
- If the application must replay missed prices or audit every tick, use Streams or another durable event store in addition to Pub/Sub.

### Recommendation Systems

Use Redis-backed ranking when the application wants to surface the most relevant items first.

Typical flow:

1. Gather candidate items from user behavior, category, or vector similarity.
2. Assign a score or relevance weight.
3. Store the candidates in a sorted set or equivalent ranked structure.
4. Fetch the top-N results for display.

Why this pattern works:

- Redis can keep the ranked candidate set close to the application.
- The application can update relevance incrementally as user behavior changes.
- Top recommendations can be returned with one fast read path.

Operational note:

- If the recommendation problem is full semantic similarity over large unstructured content, a vector index or search module may be a better fit than a simple score-only model.

## Lab

### Objective

Build one simple real-time pattern with Redis and explain why the chosen data type fits the use case.

### Prerequisites

| Requirement | Notes |
| --- | --- |
| Redis endpoint | Use a non-production instance for temporary test data |
| `redis-cli` | Required for the command examples |
| Key namespace | Use a lab prefix so cleanup is easy |

### Task

Choose one pattern and implement it end to end.

| Option | Pattern | What it demonstrates |
| --- | --- | --- |
| A | Presence tracking | Short-lived state with TTL refresh and expiry |
| B | Leaderboard | Ranking, score updates, and ordered retrieval |

### Option A: Presence Tracking

Use this pattern when you need to know whether a user, device, or session is currently active. The key should expire automatically if the client stops refreshing it.

1. Create a presence key with a short TTL.

   ```text
   SET lab:presence:user:1001 "online" EX 30
   TTL lab:presence:user:1001
   ```

2. Refresh the key before it expires.

   ```text
   SET lab:presence:user:1001 "online" XX EX 30
   TTL lab:presence:user:1001
   ```

3. Stop refreshing the key and let it expire.

   ```text
   TTL lab:presence:user:1001
   EXISTS lab:presence:user:1001
   ```

4. Record the point at which the key disappears.

### Option B: Leaderboard

Use this pattern when you need ranking, scoring, or ordered results. A sorted set keeps members unique and orders them by score.

1. Add three users to a sorted set with scores.

   ```text
   ZADD lab:leaderboard 1200 user1 980 user2 1500 user3
   ```

2. Retrieve the ranking in descending order.

   ```text
   ZREVRANGE lab:leaderboard 0 2 WITHSCORES
   ```

3. Update one score and check the new ranking.

   ```text
   ZINCRBY lab:leaderboard 50 user2
   ZREVRANGE lab:leaderboard 0 2 WITHSCORES
   ```

4. Check the exact rank for one member.

   ```text
   ZRANK lab:leaderboard user2
   ZSCORE lab:leaderboard user2
   ```

5. Add a new player and confirm the order changes as expected.

   ```text
   ZADD lab:leaderboard 1400 user4
   ZREVRANGE lab:leaderboard 0 3 WITHSCORES
   ```

### Deliverable

| Item | What to report |
| --- | --- |
| Commands used | The exact Redis commands you ran |
| Pattern chosen | Presence tracking or leaderboard |
| Final behavior | What changed after refresh or score updates |
| Why it fits | One sentence explaining the data type choice |

### Success Criteria

| Check | Expectation |
| --- | --- |
| Data type choice | The Redis structure matches the real-time pattern |
| Read/write flow | The data can be created, read, and updated correctly |
| Time or score effect | TTL expiry or ranking changes behave as expected |
| Explanation | The learner can explain why the pattern is real-time |

## Operational Concerns

- Monitor latency during traffic spikes
  Example target: Average latency should remain low and p95 should stay within the service objective even during expected peak events.
- Protect against hot channels or hot keys
  Example warning sign: One channel, stream, or key consistently receives a large share of total traffic.
- Validate persistence settings if data loss is unacceptable
- Test failover behavior for real-time consumers

## Summary

Redis supports several real-time design patterns, but the right structure depends on whether your workload prioritizes speed, durability, ordering, or replay.
