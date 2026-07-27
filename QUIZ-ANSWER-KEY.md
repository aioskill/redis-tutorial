# Quiz Answer Key

This document provides instructor-reference answers for the quiz-based exercises in this Redis training set. The answers are intentionally concise and should be treated as expected response points rather than the only valid wording.

## Chapter 1 Exercise: Introduction

1. Redis is an in-memory data platform used for low-latency caching, data access, messaging, and real-time application support.
2. Typical users include system administrators, platform or reliability engineers, developers, and support teams.
3. Redis is often chosen for low-latency workloads because active data is served from memory and operations are optimized for speed.
4. Examples include installation, upgrade, backup, restore, monitoring, scaling, and access control.
5. Persistence and replication affect durability, recovery, and availability, which are critical in production environments.

## Chapter 2 Exercise: Overview of Redis

1. Redis is memory-first and optimized for very fast data access, unlike traditional disk-first databases.
2. Common use cases include caching, session storage, queues or messaging, leaderboards, and real-time analytics.
3. Two benefits are reduced application response time and reduced load on backend databases.
4. Memory sizing is critical because the working data set is primarily held in RAM.
5. A key risk is running out of memory or designing inefficient key patterns that cause instability or poor performance.

## Chapter 9 Upgrade Exercise

1. Check node reachability, version consistency, swap status, install package readiness, and network access to the management port.
2. `rlec_supervisor`, `rladmin status`, `rladmin info cluster`, and `rlcheck` should confirm the platform is healthy after install.
3. Redis Software binaries normally live under `/opt/redislabs/bin`.
4. `rladmin status` confirms the cluster state after installation, and `rladmin info cluster` gives the detailed cluster view.
5. A rolling upgrade upgrades one node at a time while keeping the cluster available; it is a cluster-aware process, not a single-host package update.
6. After each node upgrade, repeat `systemctl status rlec_supervisor`, `rladmin status`, `rlcheck`, and a database endpoint smoke test.
7. `rladmin upgrade db <db-name-or-id> preserve_roles` upgrades a database compatibility version after the platform upgrade when needed.

## Chapter 6 Quiz: Configuration of Alerts in Redis Enterprise

1. Availability, performance, persistence or data safety, and capacity are the main alert categories.
2. Warning and critical thresholds should differ so teams can react early without treating every issue as an emergency.
3. Noisy alerts cause alert fatigue and reduce the likelihood that operators respond quickly to real incidents.
4. Examples include cluster not healthy, node failure, database endpoint unavailable, or replica link failure.
5. Runbooks make alerts actionable by telling responders what to check and what action to take next.

## Chapter 15 Quiz: Usage of Modules

1. A Redis module is an extension that adds new capabilities or commands to Redis.
2. Reasons include adding search, JSON, time-series, probabilistic structures, or other specialized features.
3. Compatibility must be checked because mismatched versions can cause startup issues, runtime problems, or unsupported states.
4. Modules can increase memory usage, change resource consumption, and affect performance characteristics.
5. Staging tests reduce production risk by validating compatibility, functionality, and performance impact first.

## Chapter 16 Quiz: LDAP Setup and Authentication in Redis

1. Organizations use LDAP to centralize identity management and align Redis access with enterprise authentication controls.
2. LDAP traffic should use secure transport so credentials and directory queries are not exposed in transit.
3. Group-to-role mapping controls what authenticated users are allowed to do after login.
4. Break-glass access is needed in case the directory service is unavailable or integration fails during an incident.
5. Common failure points include bad bind credentials, TLS trust issues, incorrect group mappings, or connectivity problems.

## Chapter 5 Lab: Performance Tuning

1. Oversized keys consume excess memory, increase latency, and make persistence or migration operations heavier.
2. Hot keys can create uneven load, latency spikes, and localized bottlenecks on specific shards or nodes.
3. p95 and p99 latency reveal tail-performance problems that averages can hide.
4. TTLs help control memory by removing temporary data automatically when it is no longer needed.
5. Benchmarking before and after tuning proves whether the change improved behavior or introduced regressions.

## Chapter 21: Scaling Redis

1. Scaling memory increases capacity on existing nodes, while scaling shards distributes data and workload across more nodes.
2. Vertical scaling is reasonable when the current topology is acceptable and the main issue is memory headroom on existing nodes.
3. Adding shards is better when workload distribution, per-shard pressure, or long-term scale requires horizontal expansion.
4. Per-shard analysis is more useful because one overloaded shard can cause problems even if total cluster memory still looks acceptable.
5. Headroom is needed for failover, replication, background tasks, and short-term traffic spikes.

## Chapter 22 Quiz: Data Encryption in Redis Enterprise

1. Encryption in transit protects data moving across the network, while encryption at rest protects stored data such as disks and backups.
2. Replication traffic should be encrypted because it may contain sensitive data moving between nodes.
3. Certificate expiration can break client or node connectivity and cause service disruption.
4. Client compatibility must be checked because all clients need to support the selected TLS settings and certificates.
5. Examples include network traffic, backup files, disks or volumes, private keys, and certificates.

## Chapter 7 Quiz: Top Monitoring Metrics

1. Availability health metrics include instance up or down, cluster state, replica link status, and failover events.
2. Latency is often more important than raw throughput because user experience and application correctness depend on timely responses.
3. Evicted keys usually indicate memory pressure and insufficient capacity or an unsuitable eviction policy.
4. Replication lag matters because large lag increases failover risk and can expose stale data or recovery gaps.
5. A combined view is useful because Redis issues can be caused by host-level CPU, disk, or network problems outside Redis itself.

## Chapter 24: Redis Configurations

1. Controlled infrastructure management keeps Redis configuration reviewed, repeatable, auditable, and recoverable, which is safer than ad hoc production edits.
2. `maxmemory` limits Redis memory consumption. Leaving it undefined in some environments can allow Redis to consume too much RAM and destabilize the host or service.
3. Persistence settings must be validated against storage performance because snapshot and AOF activity can introduce latency, I/O pressure, and operational instability.
4. Network configuration controls where and how Redis listens, while security configuration controls authentication, encryption, and access restrictions.
5. `CONFIG SET` changes can alter live server behavior immediately and may not be persisted or tracked properly unless handled through a controlled process.
6. Example answers include persistence, replication, cluster configuration, memory configuration, and security settings affecting recovery access.
