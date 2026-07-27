# Lab Solutions

This document provides instructor-reference guidance for the hands-on labs in this Redis training set. The examples are intentionally generic so they can be adapted to different Redis versions, deployment models, and lab environments.

## Chapter 3 Lab: Understanding the Redis Architecture

### Expected Approach

1. Connect to the Redis node using `redis-cli` or Redis Insight.
2. Run:

```text
INFO server
INFO replication
INFO persistence
```

3. If the environment is clustered, also run:

```text
INFO server
```

### Expected Observations

- `INFO replication` shows whether the node is `master` or `slave` or `replica`, depending on version terminology.
- `INFO persistence` shows whether RDB and AOF are enabled.
- `INFO server` should report the node version and runtime details.

### Sample Summary

- Node role: Primary
- Persistence: RDB enabled, AOF disabled
- Replication: One replica connected
- Cluster status: `cluster_state:ok`

## Chapter 4 Lab: Redis Insight Tool

### Expected Approach

1. Add a connection with host, port, credentials, and TLS settings if required.
2. Open the key browser.
3. Use the workbench to run:

```text
PING
INFO
DBSIZE
```

### Expected Observations

- `PING` returns `PONG`
- `DBSIZE` returns the number of keys in the selected database
- Redis Insight shows visible keys and their data types

### Sample Operational Observation

- A small number of keys have much larger value sizes than the rest of the dataset.

## Chapter 10 Lab: Redis Data Types and Operations

### Expected Approach

Run commands such as:

```text
SET lab:string "hello"
HSET lab:user:1001 name "Asha" role "admin"
LPUSH lab:queue "job1" "job2"
SADD lab:tags "redis" "cache" "ops"
SET lab:session "active" EX 60
TTL lab:session
TYPE lab:string
TYPE lab:user:1001
TYPE lab:queue
TYPE lab:tags
```

### Expected Observations

- `TYPE lab:string` returns `string`
- `TYPE lab:user:1001` returns `hash`
- `TYPE lab:queue` returns `list`
- `TYPE lab:tags` returns `set`
- `TTL lab:session` returns a positive number close to 60

## Chapter 5 Lab: Performance Tuning

### Expected Approach

1. Run a baseline test:

```text
redis-benchmark
```

2. Record throughput and latency.
3. Change one test parameter, for example:

```text
redis-benchmark -c 100 -P 16
```

4. During the test, also observe the host using one or more utilities such as:

```text
vmstat 1
iostat -x 1
top
```

### Expected Observations

- Higher client count may increase throughput but also increase latency.
- Pipelining often raises throughput significantly for simple operations.
- Results vary based on CPU, network, persistence, and host contention.
- High CPU with flat throughput suggests CPU saturation.
- High disk wait during write-heavy tests suggests persistence or storage bottlenecks.
- Good local results but weaker remote results suggest network sensitivity.

### Sample Interpretation

- Baseline throughput was lower but latency was stable.
- Increased pipelining improved throughput, but tail latency also rose under heavier concurrency.
- `vmstat` showed CPU utilization rising sharply while memory remained stable, suggesting the test became CPU-bound rather than memory-bound.

## Chapter 15 Lab: Usage of Modules

### Expected Approach

1. Identify whether the time-series module is available from an official Redis source or platform-approved catalog.
2. Locate the module `.so` file on the host.
3. Copy the module binary to a stable, readable location.
4. Configure `loadmodule` for persistent loading or use `MODULE LOAD` for a runtime test if permitted.
5. Verify the module with `MODULE LIST`.
6. Run a small time-series command sequence to prove the module works.

### Expected Solution Pattern

- Module artifact discovery:
  - `find /usr /opt -name '*timeseries*.so'`
- Module copy step:
  - copy the `.so` to a directory such as `/opt/redis/modules`
- Persistent load:
  - `loadmodule /opt/redis/modules/redistimeseries.so` in `redis.conf`
- Runtime load:
  - `MODULE LOAD /opt/redis/modules/redistimeseries.so`
- Verification:
  - `MODULE LIST`
  - `TS.CREATE`
  - `TS.ADD`
  - `TS.RANGE`

### Expected Observations

- The module should appear in `MODULE LIST` after it is loaded.
- `TS.CREATE` should succeed without errors.
- `TS.ADD` should append samples.
- `TS.RANGE` should return ordered timestamped values for the time-series key.

### Common Mistakes to Watch For

- locating the `.so` file but not copying it to a path Redis can read
- adding `loadmodule` to the wrong configuration file
- forgetting to restart Redis after a persistent module change
- checking `MODULE LIST` against the wrong Redis instance
- treating a package on disk as proof that the module is loaded

### Sample Conclusion

- The learner can explain how to obtain the module binary, place it in a stable module directory, load it safely, and verify it with both `MODULE LIST` and a functional time-series read/write check.

## Chapter 11 Lab: Creating Real-Time Applications

### Option A: Presence Tracking

#### Example Commands

```text
SET presence:user:1001 "online" EX 30
TTL presence:user:1001
EXPIRE presence:user:1001 30
TTL presence:user:1001
```

#### Expected Observations

- The key expires automatically if not refreshed.
- The TTL increases again after refresh.

### Option B: Leaderboard

#### Example Commands

```text
ZADD leaderboard 1200 alice 900 bob 1400 carol
ZREVRANGE leaderboard 0 -1 WITHSCORES
ZINCRBY leaderboard 600 bob
ZREVRANGE leaderboard 0 -1 WITHSCORES
```

#### Expected Observations

- Initial ranking is based on score.
- After increasing Bob's score, the ranking order changes.

## Chapter 13 Exercise: Fraud and Anomaly Detection

### Expected Approach

1. Store baseline user profile data in a hash.
2. Store trusted IPs or trusted locations in a set.
3. Record security events in a stream.
4. Maintain a rolling failed-login counter with TTL.
5. Track login velocity with a sorted set.
6. Use Lua to combine the signals into a single decision.

### Expected Solution Pattern

- Profile:
  - `HSET lab:fraud:user:1001 ...`
- Trusted IPs:
  - `SADD lab:fraud:trusted_ips:1001 ...`
- Event history:
  - `XADD lab:fraud:events ...`
- Failure counter:
  - `INCR lab:fraud:fail:1001` with `EXPIRE`
- Velocity window:
  - `ZADD`, `ZREMRANGEBYSCORE`, `ZCARD`
- Decision:
  - Lua script returning `allow`, `review`, or `block`

### Expected Observations

- The hash returns the stored profile fields.
- The set returns the trusted IP members.
- The stream preserves event order.
- The TTL-backed counter resets after the window.
- The sorted set count reflects recent activity only.
- The Lua script returns a clear decision string.

### Common Mistakes to Watch For

- using only one structure for all fraud signals
- forgetting to set TTL on the repeated-failure counter
- failing to trim old timestamps from the rolling window
- using Pub/Sub for audit history instead of a stream
- not separating the baseline profile from the event history

### Sample Conclusion

- The fraud workflow combines hashes, sets, streams, counters, and sorted sets to classify suspicious activity and return a decision that can be acted on by the application or analyst workflow.

## Chapter 27 Exercise: Semantic Search, RAG, and Support Assistance

### Expected Approach

1. Choose a small corpus of documents such as policies, support notes, or runbooks.
2. Split documents into chunks before indexing.
3. Store the chunk text and metadata separately from the retrieval index.
4. Keep source identifiers so answers can cite the origin.
5. Design the retrieval flow so the application returns the top matching chunks first.
6. For the public dataset workflow, generate embeddings to a JSONL file first, then run local similarity search, and only then ingest the same file into Redis.

### Expected Solution Pattern

- Document record:
  - `lab:rag:doc:<id>` hash for source metadata
- Chunk record:
  - `lab:rag:doc:<id>:chunk:<n>` hash for chunk text and metadata
- Public dataset workflow:
  - `examples/python/ch34_generate_embeddings.py` writes `data/ch34_embeddings.jsonl`
  - `examples/python/ch34_similarity_search.py` validates ranking locally with Python
  - `examples/python/ch34_ingest_embeddings.py` ingests the same JSONL file into Redis
- Retrieval flow:
  - embedding generation in the application
  - similarity search in Redis where vector support exists
  - metadata filtering for document class, product, or access scope

### Expected Observations

- Smaller chunks should produce more focused retrieval results.
- Metadata improves filtering and makes the output easier to explain.
- RAG should return a small number of chunks that can be passed to an LLM prompt.
- Support-assistance queries should surface similar cases or articles rather than unrelated documents.
- The file-first workflow keeps embedding generation independent from Redis ingestion, which makes model changes easier later.

### Common Mistakes to Watch For

- storing the whole corpus as one giant chunk
- omitting metadata such as document type or source
- returning results without source references
- confusing semantic search with exact keyword search
- ignoring access scope when documents are restricted
- treating embedding generation and Redis ingestion as one coupled step instead of two separate phases

### Sample Conclusion

- The learner can explain how Redis stores chunk metadata, supports similarity retrieval, and returns the top matches for semantic search, RAG, enterprise QA, and support-assistance workflows, while also describing the file-first generation and later Redis ingestion flow for the public dataset example.

## Chapter 28 Exercise: Image Similarity and Deduplication

### Expected Approach

1. Choose a small set of media or content items.
2. Store item metadata separately from the similarity index.
3. Define a similarity threshold for similar versus duplicate matches.
4. Decide whether the workflow is automatic or manual review.
5. Explain how a candidate item is selected and how the final decision is stored.

### Expected Solution Pattern

- Media record:
  - `lab:img:media:<id>` hash for metadata
- Similarity index:
  - vector index for embeddings
- Decision:
  - application or reviewer uses threshold-based logic to mark items as `new`, `similar`, or `duplicate`

### Expected Observations

- Near-identical images or content should return high-similarity matches.
- Metadata should make it easy to understand the candidate item.
- A threshold should prevent every loose match from being treated as a duplicate.
- The final action should be based on business rules, not similarity alone.

### Common Mistakes to Watch For

- confusing exact binary duplicates with near-duplicates
- storing only the vector and not the source metadata
- forgetting to define a threshold
- automatically rejecting all similar items without a review path
- not reindexing after content changes

### Sample Conclusion

- The learner can explain how Redis helps compare image or media embeddings, rank similar candidates, and make a threshold-based deduplication decision.

## Chapter 29 Exercise: Scraper Job Queue

### Expected Approach

1. Treat the API server as the job producer.
2. Store job metadata in a hash.
3. Push job IDs or URLs into a Redis list queue.
4. Have workers consume jobs with `BLPOP` or a similar pull mechanism.
5. Store results in Redis, Postgres, or files depending on the use case.
6. Track failures and retry count in the job metadata.

### Expected Solution Pattern

- Queue:
  - `RPUSH lab:scrape:jobs <job-id>`
- Job metadata:
  - `HSET lab:scrape:job:<id> ...`
- Worker:
  - `BLPOP lab:scrape:jobs 0`
- Result:
  - `HSET lab:scrape:result:<id> ...` or external store
- Failure tracking:
  - `HSET lab:scrape:job:<id> status failed last_error ... attempts ...`

### Expected Observations

- Jobs appear in the Redis queue when the API accepts them.
- Workers pull jobs in FIFO order.
- Job metadata reflects the current status.
- The result store is separate from the queue.
- Failed jobs are visible for retry or inspection.

### Common Mistakes to Watch For

- storing the whole result in the queue item
- using Pub/Sub for scrape jobs that must not be lost
- not tracking job status separately
- not defining a result store
- not keeping a retry or failure path

### Sample Conclusion

- The learner can explain how Redis functions as the queue and coordination layer while the worker and result store handle the actual scraping output and persistence.

## Chapter 9 Lab: Patching Procedure for Multi Datacenter Cluster

### Expected Approach

1. Map shards, primaries, replicas, and datacenter locations.
2. Patch replicas first.
3. Validate health after each node.
4. Perform controlled failover only when planned and necessary.
5. Patch former primaries after role movement if required.

### Expected Validation Checks

- Node rejoins successfully
- Replica sync resumes
- Cluster state remains healthy
- No slot coverage issue appears

### Acceptable Rollback Triggers

- Node does not rejoin
- Replication remains down
- Cluster state becomes unstable
- Application latency or errors rise sharply

## Chapter 17 Lab: Backup and Restore

### Expected Approach

1. Identify the Redis Enterprise backup artifact or recovery workflow.
2. Restore the backup into a non-production environment.
3. Validate key presence and critical data through the restored database endpoint.
4. Measure restore duration.

### Expected Observations

- Restored instance starts successfully
- Key count is in the expected range
- Business-critical sample records are present
- Restore time can be compared against the recovery objective

### Sample Conclusion

- Backup creation alone is not sufficient; restore testing proved the Redis Enterprise database was usable and the recovery window was acceptable.

## Chapter 18 Lab: Import and Export

### Expected Approach

1. Record source and target versions.
2. Choose an export and import method.
3. Confirm TTL preservation strategy.
4. Validate capacity on the target database or cluster.
5. Define post-import checks.

### Expected Observations

- Version mismatch may affect tool or file compatibility.
- TTL handling must be verified explicitly.
- Target database capacity must support both data size and growth headroom.

### Sample Validation List

- Compare approximate key counts
- Validate a sample of business keys
- Confirm TTLs still exist where expected
- Check database health, shard placement, and latency after import

## Chapter 3 Lab: Understanding the Redis Architecture and Redis Software Cluster Extension

### Expected Approach

1. Decide whether the new node is a primary or replica.
2. Confirm connectivity and configuration.
3. For removal, move slot ownership or replica responsibilities first.
4. Validate cluster state after the change.

### Expected Observations

- New nodes should join cleanly and appear in cluster membership.
- Removed nodes should no longer own slots or required replica duties before final deletion.
- Rebalance may briefly affect latency.

## Supplemental Lab: Cluster Sizing and Planning

### Expected Approach

1. Start with the current logical dataset size.
2. Add the growth forecast.
3. Add explicit reserve for memory overhead and operational failover headroom.
4. Choose a shard count that keeps both memory and traffic per shard at a safe level.
5. Explain how the plan will be validated with benchmark and capacity review.

### Sample Walkthrough

Given:

- Current dataset: 250 GB
- Growth: 40 percent

Step 1:

```text
250 GB + 100 GB = 350 GB projected dataset
```

Step 2:

Add reserve for overhead and failover. For a simple planning example, assume:

- 20 percent memory overhead reserve
- 20 percent operational and failover reserve

```text
350 GB + 70 GB + 70 GB = 490 GB target primary capacity
```

Step 3:

If the learner proposes 6 primary shards:

```text
490 GB / 6 = about 82 GB target per primary shard
```

This is a reasonable example if the expected operations per second and hot key risk also support that shard count.

### Expected Reasoning

- More shards may be justified because 180,000 operations per second and hot key risk can overload fewer large primaries.
- TLS and persistence increase operational cost and should be included in benchmark validation.
- Replica nodes must be included in total hardware planning even though the sizing calculation above is focused on primary capacity.

### Acceptable Risks Identified by Learners

- Growth estimate too low
- Hot key concentration worse than expected
- Persistence overhead not included properly
- TLS overhead ignored
- Per-shard traffic assumptions too optimistic

### Good Validation Plan

- Run benchmark tests with realistic read/write mix
- Include TLS and persistence in the test setup
- Measure CPU, latency, and per-shard behavior
- Revisit shard count if one shard becomes a hotspot in testing

## Supplemental Lab: Multi-Datacenter Cluster Sizing

### Expected Approach

1. Start with current logical dataset size and apply the growth forecast.
2. Add reserve for overhead and failover conditions.
3. Choose a shard count that keeps both memory and throughput per shard within safe bounds.
4. Distribute replicas so a local node or datacenter failure does not remove all protection for a shard.
5. Validate the design with realistic benchmark and failover assumptions.

### Sample Walkthrough

Given:

- Current dataset: 1.2 TB
- Growth: 35 percent

Step 1:

```text
1.2 TB + 0.42 TB = 1.62 TB projected dataset
```

Step 2:

Add reserve for overhead and failover. For a planning example, assume:

- 20 percent memory overhead reserve
- 20 percent failover and operational reserve

```text
1.62 TB + 0.324 TB + 0.324 TB = 2.268 TB target primary capacity
```

Step 3:

If the learner proposes 16 primary shards:

```text
2.268 TB / 16 = about 142 GB target per primary shard
```

That may be reasonable if benchmark results support the expected operations per second and if per-shard CPU remains safe under peak load.

### Expected Reasoning

- A larger shard count may be justified because 650,000 operations per second across two datacenters can create hot shards even when memory looks acceptable.
- Replicas should be distributed so that each shard still has protection if one node fails, and ideally so the failure domain for primary and replica is separated.
- TLS, persistence, and write-heavy background jobs must be included in benchmark tests because they materially affect resource usage.
- The design should leave enough headroom so a failover does not immediately push the surviving path into saturation.

### Acceptable Topology Thinking

- Primaries distributed across both datacenters with replicas placed to avoid sharing the same local failure domain when possible
- At least one healthy replica path for each shard during normal operation
- Clear validation of what happens if one datacenter becomes impaired

### Acceptable Risks Identified by Learners

- Cross-datacenter replication lag higher than planned
- Underestimating CPU demand during write-heavy peaks
- Uneven key or traffic distribution across shards
- TLS overhead ignored during planning
- Failover headroom too small
- Background persistence activity overlapping with peak traffic

### Good Validation Plan

- Run realistic read/write benchmarks at expected peak and failover load
- Include TLS, persistence, and replica traffic
- Measure per-shard CPU, memory, latency, and replication lag
- Simulate failover conditions or reduced-capacity scenarios
- Reassess shard count if any shard becomes a hotspot

## Chapter 9 Upgrade Exercise

### Expected Approach

1. Record current and target versions.
2. Review release notes and compatibility.
3. Upgrade replicas first in HA environments.
4. Run smoke tests after each stage.
5. Keep rollback artifacts and steps ready.

### Expected Validation Checks

- Redis reports the target version
- Replication or cluster membership is healthy
- Application read and write tests pass
- No unexpected errors appear in logs

### Sample Rollback Conditions

- Target version fails startup
- Replication does not recover
- Application compatibility issues appear
- Performance degrades beyond the accepted threshold

## Chapter 23 Lab: Handling Database ACLs in Redis Enterprise

### Expected Approach

1. Create separate users for application, read-only, and operations access.
2. Limit commands by role.
3. Test allowed and denied commands.

### Example Pattern

- Application user: read and write only to its expected keys
- Read-only user: read commands only
- Operations user: broader maintenance access

### Expected Observations

- Authorized actions succeed
- Restricted commands fail with access errors
- Users are separated by least-privilege intent

### Sample Conclusion

- ACL testing confirms that Redis access can be segmented safely by role instead of sharing one broad credential.

## Chapter 25 Lab: Java with Spring Boot

### Expected Approach

1. Add `spring-boot-starter-data-redis` and the web starter.
2. Configure Redis host, port, and timeout in `application.yml`.
3. Use `StringRedisTemplate` for simple string and TTL-based keys.
4. Use `RedisTemplate` hash and sorted-set operations for structured data and rankings.
5. Use `convertAndSend` and a message listener for Pub/Sub.
6. Enable caching when demonstrating `@Cacheable`.

### Expected Solution Pattern

- Product cache:
  - `opsForValue().set(...)` with a TTL
- User profile:
  - `opsForHash().putAll(...)` and `entries(...)`
- Login token:
  - `opsForValue().set(...)` with `Duration.ofMinutes(15)`
- Leaderboard:
  - `opsForZSet().add(...)` and `reverseRange(...)`
- Notifications:
  - `convertAndSend("notifications", message)`
- Spring Cache:
  - `@Cacheable(value = "customers", key = "#customerId")`

### Expected Observations

- Redis keys appear with the expected prefixes
- TTL counts down and keys disappear automatically
- Hash updates change only the intended field
- Leaderboard ordering changes when scores change
- Pub/Sub reaches connected subscribers only
- Cached method calls should avoid repeating the slow path after the first call

### Common Mistakes to Watch For

- using one Redis structure for every use case
- omitting TTL on temporary state
- using Pub/Sub for messages that need replay
- forgetting that Java object serialization can affect compatibility
- not verifying the Redis connection before debugging application code

### Sample Conclusion

- The Spring Boot application uses the right Redis structure for each pattern: strings for cache and token data, hashes for grouped attributes, sorted sets for ranking, and Pub/Sub for live notifications.

## Chapter 26 Lab: Python with Redis

### Expected Approach

1. Create a Python virtual environment.
2. Install the `redis` package.
3. Connect with `redis.Redis(...)`.
4. Use `set` / `get` for string cache entries.
5. Use `hset` / `hgetall` for grouped data.
6. Use `zadd` / `zrevrange` for leaderboards.
7. Use `publish` / `pubsub` for notifications.
8. Use a counter plus `expire` for a simple rate limit.

### Expected Solution Pattern

- Product cache:
  - `set(key, value, ex=600)`
- User profile:
  - `hset(key, mapping=profile)`
- Login token:
  - `set(key, token, ex=900)`
- Leaderboard:
  - `zadd("game:leaderboard", {user_id: score})`
- Notifications:
  - `publish("notifications", message)`
- Rate limit:
  - `incr(key)` and `expire(key, window_seconds)` on first hit

### Expected Observations

- Redis keys appear with the expected prefixes
- TTL counts down and keys disappear automatically
- Hash updates change only the intended field
- Leaderboard ordering changes when scores change
- Pub/Sub reaches connected subscribers only
- The counter-based rate limit resets when the TTL expires

### Common Mistakes to Watch For

- forgetting to install the Python Redis client
- not enabling `decode_responses=True` when string results are expected
- using Pub/Sub for messages that need replay
- omitting TTL on temporary state
- storing large or complex Python objects without thinking about serialization

### Sample Conclusion

- The Python application uses the right Redis structure for each pattern: strings for cache and token data, hashes for grouped attributes, sorted sets for ranking, Pub/Sub for live notifications, and counters with TTL for a simple rate limit.

## Redis CLI Commands Lab

### Expected Approach

1. Connect successfully with the correct connection method for the environment.
2. Run basic read and write commands against common Redis data types.
3. Inspect TTL, key type, and key existence.
4. Use `SCAN` rather than `KEYS *` for key discovery.
5. Retrieve operational information for memory, persistence, replication, ACLs, and modules.
6. If the environment is clustered, run basic cluster inspection commands.

### Expected Successful Command Patterns

- connectivity:
  - `PING`
  - `INFO server`
- strings and TTL:
  - `SET`, `GET`, `EX`, `TTL`, `DEL`
- data types:
  - `HSET`, `HGETALL`
  - `LPUSH`, `LRANGE`
  - `SADD`, `SMEMBERS`
  - `ZADD`, `ZREVRANGE WITHSCORES`
- safe key inspection:
  - `TYPE`
  - `EXISTS`
  - `SCAN`
- admin inspection:
  - `INFO memory`
  - `INFO persistence`
  - `INFO replication`
  - `ACL USERS`
  - `MODULE LIST`

### Expected Observations

- `PING` returns `PONG`
- `GET` returns the stored string value
- `TTL` returns a positive number for expiring keys
- `HGETALL` returns the inserted hash fields
- `LRANGE` returns list contents in the expected order
- `SMEMBERS` returns the set members
- `ZREVRANGE ... WITHSCORES` returns members ordered by score
- `SCAN` returns keys in batches rather than blocking the whole keyspace
- `INFO replication` and `ROLE` reveal whether the instance is primary or replica

### Expected Admin Interpretation

- `INFO memory` is used first when learners need to inspect memory pressure
- `INFO replication` or `ROLE` is used first when learners need to inspect replication health
- `ACL WHOAMI` confirms which authenticated user is active
- `INFO server` is the basic node-level identity check; cluster health requires separate cluster-aware inspection commands

### Common Mistakes to Watch For

- using `KEYS *` instead of `SCAN`
- forgetting that missing keys return null-style responses rather than command failures
- assuming cluster commands apply to the wrong deployment type
- confusing key absence with ACL denial

### Sample Conclusion

- The learner can use `redis-cli` for both application-level testing and operational inspection, and understands the difference between developer-focused commands and admin-focused commands.
