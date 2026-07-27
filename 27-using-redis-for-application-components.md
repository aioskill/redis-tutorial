# Using Redis for Application Components

## Scope

This chapter covers Redis patterns that act as building blocks inside applications:

- autocomplete
- distributed locks
- counting semaphores
- task queues
- delayed tasks
- pull messaging
- file distribution helpers

The emphasis is on practical application behavior rather than Redis internals.

## Why Redis Fits Application Components

Redis is often used for application components because it gives:

- low latency
- atomic operations
- simple data structures
- TTL support
- fast coordination between multiple workers or services

These properties make Redis useful when application logic needs:

- coordination
- temporary reservations
- ordered work processing
- lightweight message fan-out
- incremental user-facing suggestions

## Autocomplete

Autocomplete usually means keeping a small ordered list of recent or popular entries.

### Recent Contacts Example

Use a sorted set or a list of recent items.

Example with a sorted set:

```text
ZADD app:ac:recent 1716710001 "alice@example.com"
ZADD app:ac:recent 1716710002 "bob@example.com"
ZREVRANGE app:ac:recent 0 9
```

### Address Book Example

For prefix-style suggestion lists, store entries in a set or sorted set and read back the candidates your application needs to rank.

Why this fits:

- autocomplete needs fast retrieval of likely matches
- Redis can keep the small hot set close to the application
- recent or popular items are easy to rank with a sorted set

Example target:

- The application should return a small ranked list of likely matches without scanning a large primary database on every keystroke.

## Distributed Locking

Locks prevent multiple workers from updating the same resource at the same time.

### Simple Lock

Use `SET` with `NX` and `EX` for an atomic lock claim:

```text
SET lock:invoice:1001 worker-1 NX EX 30
```

If the command succeeds, the lock is acquired.

If the command fails, another worker already holds the lock.

### Safe Release

Only release the lock if the owner matches the current token.

Typical pattern:

- store a unique token as the lock value
- release with a Lua script that checks the token first

Example release logic:

```text
EVAL "
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
" 1 lock:invoice:1001 worker-1
```

Why this fits:

- lock acquisition needs to be atomic
- TTL prevents dead locks from hanging forever
- token-based release prevents one worker from deleting another worker’s lock

Example target:

- A lock should prevent concurrent updates for the same resource while still expiring automatically if the holder crashes.

## Counting Semaphores

Semaphores limit how many workers or users can enter a shared resource at the same time.

### Basic Pattern

Use a counter key and a maximum limit.

Example commands:

```text
INCR sem:uploads
TTL sem:uploads
DECR sem:uploads
```

More robust pattern:

- use a sorted set or a list of holders
- add the worker only if capacity remains
- remove the worker when done

Why this fits:

- semaphores are a coordination problem
- Redis can track the current holder count quickly
- TTL or cleanup logic can recover from abandoned claims

Example target:

- The application should cap concurrent access to a limited resource such as upload slots or batch workers.

## Task Queues

Redis lists can work as simple FIFO queues.

### Queue Example

Producer:

```text
RPUSH queue:jobs job-1
RPUSH queue:jobs job-2
```

Consumer:

```text
LPOP queue:jobs
```

Blocking consumer:

```text
BLPOP queue:jobs 0
```

Why this fits:

- lists support FIFO behavior naturally
- blocking pops let workers wait efficiently for new work
- simple queues are easy to understand and implement

Example target:

- A worker should consume tasks in enqueue order without constantly polling the database.

## Delayed Tasks

Use sorted sets or TTL-based keys to schedule work for later execution.

### Sorted Set Delay Pattern

Store the due time as the score:

```text
ZADD delay:jobs 1716713600 job-1
ZRANGEBYSCORE delay:jobs -inf 1716713600
```

Workers poll for due jobs, claim them, and remove them after processing.

### TTL-Based Delay Pattern

For one-off reminders, store a key with an expiry and have a worker or timer react when it becomes due.

Why this fits:

- delayed work needs a future execution time
- sorted sets make due-time lookup straightforward
- the application can scan for due jobs without storing a separate scheduler

Example target:

- The system should be able to wake up work later without blocking the request path.

## Pull Messaging

Pull messaging means the consumer asks for work when it is ready.

Common Redis pattern:

- producer writes to a list or stream
- consumer pulls when it has capacity

### Example with Lists

```text
RPUSH messages:user:1001 "msg-1"
RPUSH messages:user:1001 "msg-2"
LPOP messages:user:1001
```

### Example with Streams

```text
XADD messages:user:1001 * body "msg-1"
XREAD COUNT 10 STREAMS messages:user:1001 0
```

Why this fits:

- the receiver controls pacing
- the sender does not need to wait for every consumer
- streams are better when the consumer must not miss messages

Example target:

- A consumer should be able to fetch work when it is available instead of relying on immediate push delivery.

## File Distribution Helpers

Redis can assist with file distribution metadata even if the file content itself lives elsewhere.

Typical use:

- store file IDs
- store recipient lists
- track progress
- coordinate who has received which file

Example model:

- `file:share:<id>` as a hash for metadata
- `file:share:<id>:recipients` as a set of users or workers

Example commands:

```text
HSET file:share:1001 name "quarterly-report.pdf" size 2048576 status "ready"
SADD file:share:1001:recipients alice bob carol
SMEMBERS file:share:1001:recipients
```

Why this fits:

- Redis keeps the coordination state fast and compact
- the actual file can stay in object storage or another file system
- the app can track distribution progress without a database round-trip on every step

Example target:

- The application should know who should receive a file and whether the distribution is complete.

## Operational Notes

- Use TTLs for locks, temporary tasks, and temporary coordination keys.
- Prefer Streams when message replay or consumer-group tracking matters.
- Keep queue payloads small.
- Use unique lock tokens and safe release logic.
- Monitor queue depth, lock contention, and delayed-task backlog.

## Common Mistakes

- using Pub/Sub for work that must not be lost
- forgetting TTLs on locks
- not using owner tokens when releasing locks
- using a list when delayed due-time ordering would be better in a sorted set
- letting queue depth grow without backpressure or alerting

## Summary

Redis is a practical tool for application components that need coordination and fast state transitions.

Good fits include:

- autocomplete
- distributed locks
- semaphores
- FIFO queues
- delayed tasks
- pull messaging
- file-distribution metadata

