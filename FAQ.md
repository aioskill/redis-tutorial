# Redis FAQ

This document answers common questions that learners, administrators, and developers often have when getting started with Redis or operating it in production.

## Learner FAQ

## 1. What is Redis?

Redis is an in-memory data platform commonly used for caching, session storage, real-time applications, messaging, and fast key-value access patterns.

## 2. Is Redis only a cache?

No. Redis is often used as a cache, but it is also used for queues, leaderboards, rate limiting, streams, real-time analytics, and other low-latency workloads.

## 3. Why is Redis fast?

Redis is fast because active data is stored in memory and many operations are designed to be simple and low-overhead. In many local-network deployments, teams expect Redis response times in sub-millisecond to low-millisecond ranges for common operations.

## 4. Does Redis store data permanently?

It can. Redis supports persistence through RDB snapshots and AOF logging, depending on how it is configured.

## 5. What is the difference between RDB and AOF?

- `RDB` stores point-in-time snapshots.
- `AOF` records write operations for replay.

RDB is often simpler for backup and faster restores. AOF can provide stronger durability depending on configuration.

## 6. What happens if Redis runs out of memory?

That depends on configuration. Redis may reject writes, evict keys, or degrade under pressure. Proper `maxmemory` settings and eviction policies are important. In many production environments, teams try to stay below about 70 to 80 percent of safe usable memory during normal operation.

## 7. What is a Redis cluster?

A Redis cluster is a distributed Redis deployment where data is split across multiple nodes using hash slots for horizontal scaling and availability.

## 8. What is the difference between replication and clustering?

- Replication copies data from a primary to one or more replicas for availability and read scaling.
- Clustering distributes data across multiple shards for horizontal scale.

## 9. Can Redis be highly available?

Yes. High availability can be achieved using replication with automatic failover or by using Redis Cluster with replicas and failover behavior.

## 10. What is a shard?

A shard is a subset of the total dataset stored on one primary node in a cluster, usually with one or more replicas.

## 11. What is a hot key?

A hot key is a key that receives much more traffic than others. It can create performance bottlenecks and uneven load.

## 12. What are TTL and expiration used for?

`TTL` controls how long a key should live. It is commonly used for cache entries, sessions, presence markers, and temporary data. Practical examples include presence keys with TTLs of tens of seconds and verification codes with TTLs of a few minutes.

## 13. Which Redis data type should I use?

It depends on the problem:

- `String` for simple values
- `Hash` for grouped attributes
- `List` for queue-like ordering
- `Set` for unique values
- `Sorted Set` for ranking
- `Stream` for durable event processing

## 14. Is Redis secure by default?

Redis should not be assumed secure by default for production use. Authentication, ACLs, network controls, TLS, and operational hardening should be configured.

## 15. What are ACLs in Redis?

ACLs allow administrators to create different users with different command and key access permissions.

## 16. Should Redis traffic be encrypted?

Yes, especially in production. TLS should be used for client connections, administrative access, and replication where supported.

## 17. Can Redis integrate with LDAP?

In many enterprise environments, yes, either directly or through a Redis platform or access layer that supports LDAP-backed authentication workflows.

## Admin FAQ

## 18. How do I back up Redis?

Common methods include RDB snapshots, AOF files, or platform-managed backups. Backups should be stored securely and tested through restore drills on a defined schedule, such as monthly or quarterly depending on policy and system criticality.

## 19. Why is restore testing important?

A backup is only useful if it can be restored correctly within the required recovery window.

## 20. How do I monitor Redis?

Monitor availability, latency, memory, connections, persistence, replication lag, cluster health, and supporting host metrics such as CPU and disk usage.

## 21. What should I alert on first?

Start with:

- Node availability
- Cluster state
- Replication health
- High memory usage
- Latency spikes
- Persistence failures

## 22. How do I improve Redis performance?

Common improvements include:

- Better key design
- Right-sized memory
- Correct eviction policy
- Pipelining
- Avoiding hot keys
- Benchmarking changes before production rollout

## 23. What is Redis Insight used for?

Redis Insight is a graphical tool used to connect to Redis, inspect keys, run commands, review memory usage, and analyze performance.

## 24. Can I upgrade Redis with no downtime?

In highly available environments, rolling upgrade patterns can reduce or avoid downtime, but this depends on topology, client behavior, and upgrade compatibility.

## 25. What is the safest way to patch Redis nodes?

Patch replicas first, validate health after each step, and avoid patching all members of the same shard at the same time.

## 26. When should I add memory versus add shards?

- Add memory when the main issue is capacity on existing nodes.
- Add shards when the issue is distribution, per-shard pressure, or long-term horizontal growth.

## 27. Can Redis be used for real-time applications?

Yes. Redis is commonly used for chat presence, notifications, leaderboards, streaming, and low-latency dashboards.

## 28. What are Redis modules?

Redis modules extend Redis with additional capabilities such as search, JSON handling, time-series support, or probabilistic data structures.

## 29. Are Redis modules always safe to enable?

No. Modules should be checked for version compatibility, supportability, memory impact, and operational risk before enabling them in production. A practical warning sign is any module rollout that pushes steady-state memory above roughly 80 percent of safe capacity or causes persistent p95 latency regression.

## 30. What is the best way to learn Redis operations?

Start with concepts and architecture, then practice installation, inspection, tuning, backup, scaling, security, and upgrade workflows in a non-production lab.
