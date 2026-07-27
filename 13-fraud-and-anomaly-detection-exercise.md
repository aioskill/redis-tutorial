# Chapter 13 Exercise: Fraud and Anomaly Detection with Redis

## Objective

Build a simple fraud and anomaly detection workflow with Redis using hashes, sets, sorted sets, streams, and a Lua-based decision step.

## Prerequisites

- Access to a test Redis instance
- `redis-cli`
- If you completed [Chapter 10 Lab](./10-understanding-essential-redis-concepts-exercise.md), you may reuse the same non-production Redis endpoint; otherwise prepare a separate test instance

## Setup

1. Confirm the Redis endpoint is reachable.
2. Confirm you can safely create temporary keys and delete them afterward.
3. Prepare a key prefix such as `lab:fraud:` so all test data is easy to identify and clean up.

## Verification

Run a quick readiness check:

```text
redis-cli -h <host> -p <port> PING
redis-cli -h <host> -p <port> INFO server
```

## Diagnostics

If the pattern does not behave as expected:

- verify the correct Redis data type was used
- verify the rolling counter or TTL was applied where needed
- verify the time window values are in the correct order
- verify you are reading from the same key namespace you wrote to
- verify the trusted IP or profile data matches the scenario you are testing

## Tasks

Complete the workflow below. For each step, write the commands used and explain why the Redis structure fits the requirement.

### 1. Create a Baseline User Profile

Store a simple profile for one user.

Steps:

1. Store the user’s home country and risk label in a hash.
2. Store the user’s trusted IP addresses in a set.
3. Verify that the baseline profile is readable.

Example commands:

```text
HSET lab:fraud:user:1001 country IN risk_level low status verified
SADD lab:fraud:trusted_ips:1001 192.168.1.10 192.168.1.11
HGETALL lab:fraud:user:1001
SMEMBERS lab:fraud:trusted_ips:1001
```

Why this fits:

- the hash stores structured profile data
- the set stores exact membership for trusted IPs

### 2. Record a Stream of Security Events

Capture security-related events in a stream.

Steps:

1. Append login and transaction events to a stream.
2. Read the most recent events.
3. Explain why a stream is useful for audit and investigation.

Example commands:

```text
XADD lab:fraud:events * user 1001 action login ip 192.168.1.10 status success amount 0
XADD lab:fraud:events * user 1001 action login ip 203.0.113.50 status failed amount 0
XADD lab:fraud:events * user 1001 action purchase ip 203.0.113.50 status success amount 12000
XRANGE lab:fraud:events - +
```

Why this fits:

- streams keep an ordered event history
- the application can audit what happened before and after an alert

### 3. Track Failed Logins in a Rolling Window

Implement a rolling failed-login counter with TTL.

Steps:

1. Increment a failed-login counter when a login fails.
2. Set a TTL so the count represents a time window.
3. Simulate repeated failures.
4. Explain when the user should be reviewed or blocked.

Example commands:

```text
INCR lab:fraud:fail:1001
EXPIRE lab:fraud:fail:1001 300
TTL lab:fraud:fail:1001
GET lab:fraud:fail:1001
```

Sample interpretation:

```text
Failure count = 1 -> normal
Failure count = 2 -> monitor
Failure count = 3 -> review
Failure count = 4 -> block or escalate
```

Why this fits:

- a counter is a fast way to record repeated suspicious activity
- TTL turns the counter into a rolling time window

### 4. Track Login Velocity with a Sorted Set

Use a sorted set to store recent login timestamps.

Steps:

1. Add each login event with a Unix timestamp score.
2. Remove entries older than 10 minutes.
3. Count the remaining logins.
4. Explain how this helps detect a burst of unusual activity.

Example commands:

```text
ZADD lab:fraud:logins:1001 1716717000 login-1
ZADD lab:fraud:logins:1001 1716717060 login-2
ZADD lab:fraud:logins:1001 1716717120 login-3
ZREMRANGEBYSCORE lab:fraud:logins:1001 0 1716716400
ZCARD lab:fraud:logins:1001
```

Why this fits:

- the sorted set keeps the recent activity in time order
- `ZREMRANGEBYSCORE` removes stale events from the rolling window
- `ZCARD` shows the current activity volume inside the window

### 5. Apply a Simple Risk Score

Build a small Lua script that returns a fraud decision.

Steps:

1. Read the failed-login count.
2. Check whether the IP is trusted.
3. Check whether the purchase amount is above a threshold.
4. Return `allow`, `review`, or `block`.

Example script:

```text
EVAL "
local fail_count = tonumber(redis.call('GET', KEYS[1]) or '0')
local trusted_ip = redis.call('SISMEMBER', KEYS[2], ARGV[1])
local amount = tonumber(ARGV[2])

if fail_count >= 4 then
  return 'block'
end

if trusted_ip == 0 and amount >= 5000 then
  return 'review'
end

if fail_count >= 3 then
  return 'review'
end

return 'allow'
" 2 lab:fraud:fail:1001 lab:fraud:trusted_ips:1001 203.0.113.50 12000
```

How to interpret the result:

- `allow` means the activity looks normal enough for now
- `review` means the record should be checked by an analyst or rule engine
- `block` means the activity is suspicious enough to stop immediately

Why this fits:

- Lua keeps the decision atomic
- the application can combine multiple signals without race conditions
- Redis remains the fast decision layer while the application handles deeper investigation

### 6. Compare the Decision to the Event History

After the Lua decision, read back the event stream and the current counters.

Example commands:

```text
XRANGE lab:fraud:events - +
GET lab:fraud:fail:1001
SMEMBERS lab:fraud:trusted_ips:1001
ZCARD lab:fraud:logins:1001
```

Explain:

- which event triggered the decision
- which Redis structure was used for each signal
- how the application would escalate the `review` or `block` result

## Deliverable

Submit:

- the commands or Lua script used
- the Redis key names used for profile, event, counter, and velocity tracking
- one explanation of how the system would classify `allow`, `review`, or `block`
- one validation result for each Redis structure used

## Success Criteria

The learner can combine Redis hashes, sets, streams, counters, and sorted sets into a simple fraud and anomaly detection workflow and explain how the decision logic works.
