# Chapter 12 Exercise: Redis Real-Time Use Cases

## Objective

Practice implementing common real-time application patterns with Redis data structures and commands.

## Prerequisites

- Access to a test Redis instance
- `redis-cli`
- If you completed [Chapter 10 Lab](./10-understanding-essential-redis-concepts-exercise.md), you may reuse the same non-production Redis endpoint; otherwise prepare a separate test instance

## Setup

1. Confirm the Redis endpoint is reachable.
2. Confirm you can safely create temporary keys and delete them afterward.
3. Prepare a key prefix such as `lab:rt:` so all test data is easy to identify and clean up.

## Verification

Run a quick readiness check:

```text
redis-cli -h <host> -p <port> PING
redis-cli -h <host> -p <port> INFO server
```

## Diagnostics

If a pattern does not behave as expected:

- verify the correct Redis data type was used
- verify TTLs were applied where needed
- verify the score, stream ID, or subscriber behavior is correct for the pattern
- verify you are reading from the same key namespace you wrote to

## Tasks

Complete each use case below. For each one, write the commands used and explain why the Redis structure fits the requirement.

### 1. Live Notifications

Create a simple live notification flow using Pub/Sub.

Steps:

1. Subscribe to a notification channel.
2. Publish at least two messages to the channel.
3. Observe that subscribers receive the messages immediately.
4. Explain why Pub/Sub is appropriate for transient live notifications.

Example commands:

```text
SUBSCRIBE lab:rt:notify
PUBLISH lab:rt:notify "Order 1001 is ready"
PUBLISH lab:rt:notify "Order 1002 is ready"
```

### 2. Leaderboards

Create a sorted-set leaderboard for three users.

Steps:

1. Add three members with scores.
2. Read the ranking in descending order.
3. Update one score.
4. Read the ranking again and confirm the order changed.

Example commands:

```text
ZADD lab:rt:leaderboard 1200 user1 980 user2 1500 user3
ZREVRANGE lab:rt:leaderboard 0 2 WITHSCORES
ZINCRBY lab:rt:leaderboard 50 user2
ZREVRANGE lab:rt:leaderboard 0 2 WITHSCORES
```

### 3. Recommendation Systems

Create a simple ranked recommendation list for one user.

Steps:

1. Store item metadata in hashes.
2. Store recommendation scores in a sorted set for one user.
3. Read the top-N recommended items in descending score order.
4. Update one score and confirm the ranking changes.
5. Explain how the application would fetch item details after reading the ranked IDs.

Example commands:

```text
HSET lab:rt:item:1001 title "Redis Patterns" category "databases"
HSET lab:rt:item:1002 title "Real-Time Systems" category "architecture"
HSET lab:rt:item:1003 title "Python Caching" category "applications"

ZADD lab:rt:reco:user:1001 0.94 lab:rt:item:1001 0.89 lab:rt:item:1002 0.76 lab:rt:item:1003
ZREVRANGE lab:rt:reco:user:1001 0 2 WITHSCORES
ZINCRBY lab:rt:reco:user:1001 0.05 lab:rt:item:1003
ZREVRANGE lab:rt:reco:user:1001 0 2 WITHSCORES
HGETALL lab:rt:item:1001
```

How this works:

- the sorted set stores the ranked recommendation candidates
- the hash stores the display metadata for each item
- the application reads the top IDs first and then loads the item details

Why this fits:

- recommendation systems often need a quick top-N list
- Redis can keep the ranked set close to the application
- the score can represent affinity, popularity, or a combined relevance value

If the use case needs semantic similarity over large unstructured content, a vector index or search engine may be a better fit than a score-only approach.

### 4. Chat Systems

Implement a simple chat-room message log using Streams.

Steps:

1. Append chat messages to a stream.
2. Read the latest messages.
3. Create a consumer group for chat processors.
4. Read messages through the consumer group.
5. Acknowledge the messages after processing.

Example commands:

```text
XADD lab:rt:chat * user Alice msg "Hello team"
XADD lab:rt:chat * user Bob msg "Standup starts now"
XRANGE lab:rt:chat - +
XGROUP CREATE lab:rt:chat lab-chat-workers 0 MKSTREAM
XREADGROUP GROUP lab-chat-workers worker-1 COUNT 10 STREAMS lab:rt:chat >
XACK lab:rt:chat lab-chat-workers <stream-id>
```

How this works:

- `XADD` appends each chat message to the stream and assigns a stream ID.
- `XRANGE` reads the chat history in arrival order so you can inspect the log.
- `XGROUP CREATE` turns the stream into a consumer-group stream so worker processes can share the backlog.
- `XREADGROUP ... >` delivers messages that have not yet been delivered to any consumer in the group.
- `XACK` acknowledges the exact stream IDs that were returned by `XREADGROUP`; replace `<stream-id>` with the real ID from the read result.

Important note:

- If you want a one-time backlog read in the lab, create the group at `0` as shown and read the output from `XREADGROUP`.
- If you want a live chat processor, keep the group open and publish new messages after the group is created.
- `XACK` does not delete the stream entry; it only removes the message from the pending list for that consumer group.

### 5. Presence Tracking

Implement a presence key that expires automatically.

Steps:

1. Create a presence key with a short TTL.
2. Refresh it before expiration.
3. Confirm the TTL resets.
4. Stop refreshing and confirm the key disappears.

Example commands:

```text
SET lab:rt:presence:user:1001 "online" EX 30
TTL lab:rt:presence:user:1001
SET lab:rt:presence:user:1001 "online" XX EX 30
TTL lab:rt:presence:user:1001
EXISTS lab:rt:presence:user:1001
```

### 6. Rate Limiting: Tumbling Window and Sliding Window

Implement and compare two rate-limit models:

- a tumbling-window counter
- a sliding-window counter

Steps:

1. Define a limit, such as `5 requests per 60 seconds` for one client IP.
2. Implement the tumbling-window version with a counter key and TTL.
3. Implement the sliding-window version with a sorted set of request timestamps.
4. Simulate repeated requests and compare how each model behaves near the boundary.
5. Explain which model is easier to implement and which model is stricter.

#### A. Tumbling Window Rate Limit

In a tumbling window, all requests share the same fixed time bucket until the TTL expires.

Example commands:

```text
INCR lab:rt:rate:login:192.168.1.10
EXPIRE lab:rt:rate:login:192.168.1.10 60
TTL lab:rt:rate:login:192.168.1.10
GET lab:rt:rate:login:192.168.1.10
```

How the tumbling limit works:

- If the counter is `1` through `5`, the request is allowed.
- If the counter becomes `6` or higher within the same 60-second window, the request is rejected.
- When the TTL expires, the counter disappears and the next request starts a fresh window.

Sample interpretation:

```text
Request 1 -> count = 1  -> allow
Request 2 -> count = 2  -> allow
Request 5 -> count = 5  -> allow
Request 6 -> count = 6  -> reject
```

Atomic version:

```text
EVAL "
local value = redis.call('INCR', KEYS[1])
if value == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
if value > tonumber(ARGV[2]) then
  return {0, value}
end
return {1, value}
" 1 lab:rt:rate:login:192.168.1.10 60 5
```

This Lua form makes the check atomic:

- the counter increments
- the TTL is set on the first request
- the script returns whether the request should be allowed (`1`) or rejected (`0`)

#### B. Sliding Window Rate Limit

In a sliding window, Redis tracks the last 60 seconds continuously instead of using one fixed bucket.

Refresher on the commands:

- `ZADD` adds a request entry to a sorted set and uses the timestamp as the score.
- `ZREMRANGEBYSCORE` removes entries whose scores fall outside the active time window.
- `ZCARD` returns the number of remaining entries, which becomes the current request count.

Timestamp note:

- `1716374400` and `1716374340` are Unix epoch values in seconds.
- The second value is calculated as `current_timestamp - 60` for a 60-second sliding window.
- In a real implementation, the application usually generates the current epoch time dynamically instead of hardcoding it.

Batching recommendation:

- If the three commands are only for a learning demo, you can run them one by one.
- If they are part of real rate-limit enforcement, they should be treated as one atomic flow so the count cannot change between cleanup and counting.
- The safest approach is to batch them in a Lua script, or use `MULTI` / `EXEC` when the workflow does not need conditional logic inside the batch.
- Without batching, another request can arrive between `ZREMRANGEBYSCORE` and `ZCARD`, which can produce a stale count.

Example commands:

```text
ZADD lab:rt:rate:login:192.168.1.10 1716374400 req-1
ZREMRANGEBYSCORE lab:rt:rate:login:192.168.1.10 0 1716374340
ZCARD lab:rt:rate:login:192.168.1.10
```

How the sliding limit works:

- Each request is stored with a timestamp score in a sorted set.
- Old requests outside the last 60 seconds are removed.
- The number of remaining timestamps is the current request count inside the active window.
- If the count is greater than the limit, the request is rejected.

Sample interpretation:

```text
Requests in last 60 seconds = 3  -> allow
Requests in last 60 seconds = 5  -> allow
Requests in last 60 seconds = 6  -> reject
```

Why the sliding window is different:

- It is stricter near the boundary because it always looks back over the last 60 seconds.
- It usually needs a sorted set or a Lua script to keep cleanup and counting consistent.

### 7. Real-Time Dashboards

Implement a dashboard-friendly metric pattern using hashes and sorted sets.

Steps:

1. Store counters in a hash.
2. Store ordered metric trends in a sorted set.
3. Update values several times.
4. Read the current state and explain how a dashboard could use it.

Example commands:

```text
HINCRBY lab:rt:dashboard stats:requests 1
HINCRBY lab:rt:dashboard stats:errors 1
ZADD lab:rt:dashboard:trend 1000 t1 1500 t2 900 t3
HGETALL lab:rt:dashboard
ZREVRANGE lab:rt:dashboard:trend 0 2 WITHSCORES
```

## Deliverable

For each of the seven use cases, submit:

- the commands used
- a short description of the data model
- a one-sentence explanation of why the Redis structure fits the use case
- one validation result or observation

## Success Criteria

The learner can map a real-time application need to the right Redis data structure and demonstrate the basic command flow for that pattern.
