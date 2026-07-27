# Top Monitoring Metrics for Redis Enterprise

## Why Metrics Matter

Redis Enterprise monitoring should provide enough visibility to detect performance degradation, capacity issues, replication problems, database health issues, and data protection risks early.

## Top Metrics to Monitor

### Monitoring Layers

```mermaid
flowchart TD
    A[Redis Enterprise Monitoring] --> B[Availability]
    A --> C[Performance]
    A --> D[Memory]
    A --> E[Persistence]
    A --> F[Replication and Cluster]
    A --> G[System Metrics]
```

| Layer | Watch for |
|---|---|
| Availability | Node loss, cluster health changes, replica disconnects, failover events |
| Performance | Latency, throughput changes, slowlog growth, CPU saturation |
| Memory | Used memory, fragmentation, evictions, expired keys, large-key trends |
| Connections and clients | Client growth, rejected connections, blocked clients |
| Persistence | Snapshot health, AOF rewrites, AOF write errors |
| Replication and cluster | Lag, sync backlog, shard placement, shard balance |
| System metrics | Disk usage, network throughput, load average, I/O wait |

### Availability

| Metric | Why it matters | Practical note |
|---|---|---|
| Node up or down | Treat node loss as critical. | Verify the monitoring system catches both hard failure and unreachable states. |
| Cluster health | Alert when the cluster leaves a healthy state or placement degrades. | This is often the first sign of a broader availability issue. |
| Replica link status | Detect lost shard redundancy before a second failure creates a bigger outage. | A disconnected replica means failover protection is already weakened. |
| Failover events | Log and alert on every failover. | Confirm whether the failover was expected and healthy. |

### Performance

| Metric | Why it matters | Example target |
|---|---|---|
| Command latency | Track average, p95, and p99 because tail latency reveals problems hidden by averages. | Average below 1 ms, p95 below 3 to 5 ms, p99 below 10 ms is a practical starting point for many general workloads. |
| Operations per second | Use throughput trends to understand workload shape, but do not treat high OPS alone as success. | Sustained OPS should cover peak workload plus 20 to 30 percent headroom. |
| Slowlog activity | Review slow commands regularly to catch inefficient patterns or oversized operations. | Near zero for healthy workloads, except during intentional maintenance. |
| CPU usage | Correlate CPU with latency and persistence activity before drawing conclusions. | Sustained CPU below about 70 to 75 percent during normal peak traffic leaves room for failover and background tasks. |

### Memory

| Metric | Why it matters | Example target |
|---|---|---|
| Used memory | Watch total usage and headroom against configured memory limits. | Keep normal memory usage below about 70 to 80 percent of safe usable capacity. |
| Memory fragmentation ratio | Sustained high fragmentation can waste RAM and affect stability. | Around 1.0 to 1.5 is often acceptable; sustained values above that range deserve investigation. |
| Evicted keys | Rising evictions usually indicate memory pressure or an eviction policy mismatch. | Zero unexpected evictions unless eviction is intentional cache behavior. |
| Expired keys | Helps explain how much temporary data is naturally aging out. | No fixed target; look for a stable expiry pattern that matches the TTL design. |
| Largest key trends | Oversized keys often drive latency, replication cost, and operational pain. | No single universal limit; rapidly growing large keys should be reviewed early. |

### Connections and Clients

| Metric | Why it matters | Example target |
|---|---|---|
| Connected clients | Abnormal growth may indicate connection leaks or retry storms. | Stay well below `maxclients`, commonly under 70 to 80 percent in stable environments. |
| Rejected connections | Often means clients are being denied service at the endpoint or proxy layer. | Zero is the desired steady-state value. |
| Blocked clients | Persistent blocking can indicate slow operations or queueing issues. | Temporary blocking can happen; sustained growth is abnormal. |

### Persistence

| Metric | Why it matters | Example target |
|---|---|---|
| Last successful save time | Confirms snapshots or persistence events are happening often enough for recovery requirements. | The last successful save should fall within the configured persistence interval. |
| RDB save failures | Backup readiness is degraded when saves fail. | Zero failures is the desired value. |
| AOF rewrite status | Long or failed rewrites can affect disk and latency. | Rewrites should complete successfully and should not repeatedly exceed the service target. |
| AOF write errors | Write errors threaten durability directly. | Zero errors is the desired value. |

### Replication and Cluster

| Metric | Why it matters | Example target |
|---|---|---|
| Replication lag | Set thresholds based on tolerance for stale replicas and failover exposure. | Same-datacenter lag often stays under 100 ms in healthy conditions; cross-region thresholds are usually higher. |
| Sync backlog status | Tells you whether replicas can reconnect efficiently after brief interruptions. | Backlog should support short disconnect recovery without full resynchronization when that is expected. |
| Shard placement | Unexpected shard placement or replica imbalance should be investigated immediately. | Primaries and replicas should follow the cluster’s availability and rack-awareness rules. |
| Shard balance | One shard can be hotter even when the database is healthy. | No shard should stay materially hotter than others without a clear business reason. |

### System Metrics

| Metric | Why it matters | Example target |
|---|---|---|
| Disk usage | Reserve space for snapshots, AOF rewrites, logs, and temporary files. | Keep normal disk usage below about 70 to 75 percent when persistence is active. |
| Network throughput | Watch for saturation during replication, migration, backup, or failover events. | Stay comfortably below link saturation so spikes still fit. |
| Load average | Use it together with CPU and I/O to understand host pressure more accurately. | No universal number, but sustained load much higher than the available CPU cores deserves investigation. |
| I/O wait | High I/O wait often points to storage bottlenecks that affect persistence and recovery. | Keep it low during normal operations; sustained double-digit I/O wait is often a warning sign on busy Redis hosts. |

## Dashboard Guidance

### Metrics to Alerts to Action

```mermaid
flowchart LR
    A[Metrics Collection] --> B[Dashboard Views]
    A --> C[Alert Rules]
    C --> D[Notifications]
    D --> E[Operational Response]
    B --> E
```

| Dashboard practice | Why it helps |
|---|---|
| Show current health and trend views | Operators need both the immediate state and recent history to interpret an incident correctly. |
| Separate node-level and cluster-level views | This helps identify whether the issue is local to one host or systemic across the deployment. |
| Highlight p95 and p99 latency, not only averages | Tail latency should be a first-class dashboard signal for user-facing systems. |
| Link metrics to alert thresholds | Dashboards should make it obvious which metrics are near or beyond the configured response limits. |

## Administrative Guide: Common Redis Alerts, Remediation, and Verification

This section connects monitoring metrics to the kinds of tickets an SRE or operations team commonly receives.

Practical runbook flow:

1. identify the symptom from the alert
2. confirm whether the problem is local or cluster-wide
3. check the most relevant Redis and host metrics
4. apply the least risky remediation first
5. verify the service has actually recovered before closing the incident

| Incident type | First check | Primary command set |
|---|---|---|
| High latency | Expensive commands, CPU saturation, active persistence, large key or batch operations | `INFO commandstats`, `INFO stats`, `INFO cpu`, `SLOWLOG`, `LATENCY` |
| High memory usage or evictions | Dataset growth, eviction policy, TTL behavior, oversized keys | `INFO memory`, `INFO stats`, `MEMORY STATS`, `CONFIG GET maxmemory`, `CONFIG GET maxmemory-policy` |
| Replica lag or disconnected replica | Network issues, primary overload, full resync in progress | `INFO replication`, `INFO stats`, `rladmin status shards`, `rladmin status databases` |
| Cluster not healthy or shard placement degraded | Unreachable node, failover event, unhealthy database, shard-specific versus cluster-wide issue | `rladmin status`, `rladmin info cluster`, `rladmin status databases`, `rladmin status shards` |
| Persistence failure | Disk space, permissions, storage performance, persistence path | `INFO persistence`, `CONFIG GET dir`, `CONFIG GET dbfilename` |
| Too many connections or rejected connections | Connection leak, retry storm, undersized `maxclients` | `INFO clients`, `CLIENT LIST`, `CONFIG GET maxclients` |
| High CPU or host pressure | Redis command load, background persistence, hot shard or key pattern | `INFO cpu`, `INFO commandstats`, `INFO memory`, `SLOWLOG GET 10` |
| Disk usage or I/O wait too high | Full disk, active AOF rewrite or snapshot, storage latency | `INFO persistence`, `CONFIG GET appendonly`, `CONFIG GET dir`, `df -h`, `iostat`, `sar -d` |

### Common Ticket 1: High Latency

| Field | Details |
|---|---|
| Typical symptoms | p95 or p99 latency above normal threshold; application timeout increase; slowlog growth |
| First checks | Look for one expensive command pattern, CPU saturation, active persistence, or a large key/batch operation causing pauses. |
| Remediation | Stop or reduce expensive maintenance traffic; optimize the slow command pattern; reduce oversized payload or key operations; redistribute load if one shard is much hotter; scale out or resize the node if CPU saturation is sustained. |
| Verification | p95 and p99 latency return near baseline; slowlog stops growing abnormally; application timeout rate returns to normal. |

Administrative commands:

```text
redis-cli INFO commandstats
redis-cli INFO stats
redis-cli INFO cpu
redis-cli SLOWLOG LEN
redis-cli SLOWLOG GET 10
redis-cli LATENCY LATEST
redis-cli LATENCY DOCTOR
```

### Common Ticket 2: High Memory Usage or Evictions

| Field | Details |
|---|---|
| Typical symptoms | Memory usage above threshold; eviction counter increasing; application cache misses or write failures increase |
| First checks | Check whether the dataset has grown beyond the safe operating band, the eviction policy matches the workload, a recent deployment changed TTL behavior, or one tenant/key pattern is responsible. |
| Remediation | Remove or expire obsolete data if approved; correct missing TTL logic; review oversized keys; increase memory if valid; add shards if scale-out is the right long-term fix. |
| Verification | Memory usage returns to target band; unexpected evictions stop; client errors or cache-quality issues stabilize. |

Administrative commands:

```text
redis-cli INFO memory
redis-cli INFO stats
redis-cli MEMORY STATS
redis-cli CONFIG GET maxmemory
redis-cli CONFIG GET maxmemory-policy
```

### Common Ticket 3: Replica Lag or Replica Disconnected

| Field | Details |
|---|---|
| Typical symptoms | Replication lag above threshold; replica link down; failover protection degraded |
| First checks | Determine whether the replica is disconnected or behind, network issues are affecting node-to-node traffic, the primary shard is overloaded, or a full resync is in progress. |
| Remediation | Restore network connectivity; reduce primary shard pressure if possible; allow the replica to finish synchronization; replace the replica if it is unhealthy or lost. |
| Verification | Replica status returns healthy; lag returns within expected range; redundancy is restored. |

Administrative commands:

```text
redis-cli INFO replication
redis-cli INFO stats
rladmin status shards db <db-name-or-id>
rladmin status databases
```

### Common Ticket 4: Cluster Not Healthy or Shard Placement Degraded

| Field | Details |
|---|---|
| Typical symptoms | Cluster not healthy; shard placement degraded; one or more nodes marked failed |
| First checks | Check whether a node is unreachable, a failover occurred, a database is not fully healthy, or the issue is isolated to one shard versus multiple shards. |
| Remediation | Recover or replace the failed node; restore shard placement and cluster membership; if a primary failed and no replica was promoted, start service recovery; avoid unrelated topology changes until health returns. |
| Verification | Cluster healthy again; all databases and shards are placed correctly and reachable; applications can read and write normally again. |

Administrative commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
```

### Common Ticket 5: Persistence Failure

| Field | Details |
|---|---|
| Typical symptoms | `rdb_last_bgsave_status` failed; AOF write or rewrite errors; backup readiness degraded |
| First checks | Check for low disk space, changed file permissions, degraded storage performance, or an unavailable persistence path. |
| Remediation | Free or expand disk space; correct directory permissions; resolve storage or mount issues; rerun persistence after the cause is fixed. |
| Verification | The next save or rewrite succeeds; persistence errors stop repeating; backup readiness returns to normal. |

Administrative commands:

```text
redis-cli INFO persistence
redis-cli CONFIG GET dir
redis-cli CONFIG GET dbfilename
```

### Common Ticket 6: Too Many Connections or Rejected Connections

| Field | Details |
|---|---|
| Typical symptoms | Connected clients growing rapidly; rejected connections above zero; application connection errors |
| First checks | Check for a connection leak, retry storms, or an undersized `maxclients` value. |
| Remediation | Fix the leaking/storming client behavior; restart or drain the offending client tier if safe; increase `maxclients` only if memory and file descriptors support it. |
| Verification | Connected client count returns to range; rejected connections return to zero; application connection failures stop. |

Administrative commands:

```text
redis-cli INFO clients
redis-cli CLIENT LIST
redis-cli CONFIG GET maxclients
```

### Common Ticket 7: High CPU or Host Pressure

| Field | Details |
|---|---|
| Typical symptoms | Sustained Redis CPU saturation; high host load; rising latency during peak traffic |
| First checks | Determine whether the pressure comes from Redis command load, background persistence, or one hot shard/key pattern. |
| Remediation | Reduce unnecessary load; optimize the hot command pattern; add shards if one primary is overloaded; resize the node if the workload is valid and persistent. |
| Verification | CPU returns below warning band; latency improves; host pressure indicators normalize. |

Administrative commands:

```text
redis-cli INFO cpu
redis-cli INFO commandstats
redis-cli INFO memory
redis-cli SLOWLOG GET 10
```

Host checks commonly used:

```text
top
vmstat 1 5
sar -u 1 5
```

### Common Ticket 8: Disk Usage or I/O Wait Too High

| Field | Details |
|---|---|
| Typical symptoms | Disk usage above threshold; persistence latency increase; high host I/O wait |
| First checks | Check whether the disk is nearly full, AOF rewrite or snapshot creation is active, or storage latency is affecting background work. |
| Remediation | Free space or increase storage; reduce unnecessary persistence pressure where policy allows; move Redis to faster storage if the bottleneck is structural. |
| Verification | Disk usage returns to the safe band; I/O wait decreases; persistence operations complete successfully. |

Administrative commands:

```text
redis-cli INFO persistence
redis-cli CONFIG GET appendonly
redis-cli CONFIG GET dir
```

Host checks commonly used:

```text
df -h
iostat -xz 1 5
sar -d 1 5
```

## Incident Closeout Checklist

| Check | What to confirm |
|---|---|
| Alert cleared safely | The alerting metric returned to an acceptable range. |
| Cause understood | The underlying cause is understood or a follow-up action exists. |
| Cluster health | Replication and cluster state are healthy if availability was affected. |
| User impact stopped | Application impact has stopped. |
| Change documented | The remediation or change performed during the incident is recorded. |

Practical recommendation:

- Do not close Redis incidents only because the alert cleared briefly. Confirm the metric stays stable for a reasonable observation window.

## Summary

The most useful Redis monitoring combines service health, latency, memory, persistence, and replication views into one operational picture.
