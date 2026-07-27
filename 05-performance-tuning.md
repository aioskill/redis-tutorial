# Performance Tuning

## Objective

| Goal | What it means |
| --- | --- |
| Benchmarking | Measure how Redis behaves under expected and peak load |
| Fine-tuning | Improve throughput, latency, and stability without breaking data safety |

## Define Test Goals

| Goal | What to define | Example target |
| --- | --- | --- |
| Throughput | Target operations per second | Peak workload plus 20 to 30 percent headroom |
| Latency | Acceptable latency thresholds | Avg under 1 ms, p95 under 3 to 5 ms for many interactive workloads |
| Mix | Read/write ratio | Use the same mix as the application if possible |
| Data shape | Key and value size assumptions | Match production-like sizes |
| Durability | Persistence and replication settings during the test | Test with the same durability mode used in production |

## Benchmark Inputs

### Benchmarking Loop

```mermaid
flowchart LR
    A[Define workload] --> B[Run baseline benchmark]
    B --> C[Capture throughput and latency]
    C --> D[Change one variable]
    D --> E[Re-run test]
    E --> F[Compare results]
    F --> G[Keep or discard tuning change]
```

| Input | Why it matters |
| --- | --- |
| Concurrent clients | Changes queueing and concurrency |
| Data set size | Affects memory footprint and cache behavior |
| Command mix | Different commands stress different paths |
| Pipeline depth | Can raise throughput or increase queueing |
| Network distance | Affects round-trip time and variability |
| Cluster vs standalone | Changes routing and shard behavior |

## Example Benchmark Areas

| Example area | Why test it |
| --- | --- |
| String reads and writes | Baseline command throughput |
| Hash updates | Common application data pattern |
| Sorted set operations | Useful for ranking and leaderboards |
| Stream ingestion | Tests append-heavy workloads |
| Expiring keys | Tests TTL and cleanup behavior |

## What to Measure

| Metric | What to watch | Example target |
| --- | --- | --- |
| Average latency | General response time | Below 1 ms for many healthy local tests |
| Tail latency (p95/p99) | Slow outliers | p95 below 3 to 5 ms, p99 below 10 ms |
| Throughput | Requests or ops per second | Sustain peak load plus safety margin |
| CPU usage | Sustained processor pressure | Below about 70 to 75 percent in normal peak load |
| Memory usage | Headroom for failover and background tasks | Below about 70 to 80 percent of safe capacity |
| Replication lag | Replica freshness | Often under 100 ms in stable same-datacenter deployments |
| Persistence impact | Save/rewrite overhead | Should not push p95/p99 beyond the service target for long |

## Benchmark Utilities

| Utility | What it is |
| --- | --- |
| `redis-benchmark` | Simple baseline benchmark for Redis command throughput and latency |
| `redis-cli --latency` | Live latency probe during load |
| `memtier_benchmark` | Mixed workload benchmark for more realistic traffic |
| `vmstat`, `iostat`, `sar`, `top` | Host-level tools for CPU, memory, disk, and process checks |

### `redis-benchmark` vs `memtier_benchmark`

| Tool | Best for | Strength | Limitation |
| --- | --- | --- | --- |
| `redis-benchmark` | Quick baseline and simple command tests | Easy to run and included with Redis tooling | Less representative of a real application workload |
| `memtier_benchmark` | Mixed workloads and realistic traffic patterns | Closer to actual read/write ratios and multi-threaded clients | May need separate installation and more setup |

| Rule | Recommendation |
| --- | --- |
| Fast baseline | Run `redis-benchmark` first |
| Realistic workload | Run `memtier_benchmark` next if available |

### `redis-benchmark`

The standard Redis benchmark tool for command throughput and latency testing.

### `redis-cli --latency`

Measures observed latency over time and is useful during load or after configuration changes.

### `memtier_benchmark`

More advanced benchmark tool for realistic mixed workloads.

### Host-Level Tools

Redis tools alone do not identify hardware bottlenecks.

| Tool | Purpose |
| --- | --- |
| `vmstat` | CPU, memory pressure, and run queue visibility |
| `iostat` | Storage latency and disk saturation |
| `sar` | Historical CPU, memory, and network trends |
| `top` / `htop` | Quick process-level CPU and memory checks |

## How to Run the Benchmark Utilities

### Basic `redis-benchmark`

```text
redis-benchmark -h <host> -p <port>
```

This is the baseline benchmark run against the target instance.

### Benchmark With Concurrency and Pipelining

```text
redis-benchmark -h <host> -p <port> -c 100 -P 16 -n 100000
```

| Option | Meaning |
| --- | --- |
| `-c 100` | 100 concurrent clients |
| `-P 16` | Pipeline depth of 16 |
| `-n 100000` | Total number of requests |

### Benchmark Specific Commands

```text
redis-benchmark -h <host> -p <port> -t set,get -n 50000 -c 50
```

Use this when you want to test only selected command types instead of the full default set.

### Add Authentication or TLS if Required

```text
redis-benchmark -h <host> -p <port> -a <password>
```

Use the same authentication settings that production clients use. If your build supports TLS, use the same TLS path you expect in production.

### Continuous Latency Check

```text
redis-cli -h <host> -p <port> --latency
```

This is useful while another load test is running so you can observe live latency behavior.

### Example `memtier_benchmark`

```text
memtier_benchmark --server=<host> --port=<port> --protocol=redis --clients=50 --threads=4 --ratio=1:1 --test-time=60
```

This gives a more workload-shaped benchmark than the simplest Redis benchmark runs.

## How to Interpret the Output

### Throughput

| Signal | Interpretation |
| --- | --- |
| Requests/sec or ops/sec | Primary throughput measure |
| Higher throughput | Useful only if latency stays acceptable |
| Throughput gain with bad p95/p99 | May still be a poor production result |
| Good result | Meets planned peak plus reserve while staying inside latency goals |

### Average Latency

| Signal | Interpretation |
| --- | --- |
| Average latency | General response time |
| Warning | A good average can hide serious spikes |
| Rule | Compare average latency with tail latency |
| Useful target | Below 1 ms for many healthy local workloads |

### Tail Latency

| Signal | Interpretation |
| --- | --- |
| p95 / p99 | Slow outliers |
| High tail latency | Some requests are much slower than others |
| Best use | User-facing and real-time workloads |
| Starting target | p95 under 3 to 5 ms, p99 under 10 ms |

### CPU Behavior

If throughput is flat but CPU is already high, the workload may be CPU-bound.

| Observation | Meaning |
| --- | --- |
| High Redis CPU + rising latency | Command execution saturation |
| High system CPU | Host contention outside Redis |
| Sustained >85% Redis CPU | Node is likely too close to saturation |

### Memory Behavior

Watch memory growth, fragmentation, and evictions during the test.

| Observation | Meaning |
| --- | --- |
| Rising evictions | Insufficient headroom or wrong eviction policy |
| High fragmentation | Wasted memory or allocator pressure |
| Fragmentation near 1.0 to 1.5 | Often manageable |
| Sustained evictions | Normally should be zero unless eviction is intentional |

### Storage and Persistence Behavior

If latency spikes appear during RDB saves or AOF rewrites, the bottleneck may be persistence overhead rather than command execution.

| Observation | Meaning |
| --- | --- |
| Short-lived overhead | May be acceptable |
| Repeated spikes during save/rewrite | Storage path or persistence config needs review |

### Network Behavior

If benchmark throughput drops or latency rises sharply when clients are remote, network round-trip time or packet loss may be the limiting factor.

| Observation | Meaning |
| --- | --- |
| Same-host / same-LAN | Usually faster than cross-region |
| Remote much slower than local | Network distance is likely the main constraint |

## How to Read a Simple Benchmark Result

| Step | What to do |
| --- | --- |
| 1 | Check throughput against the target workload |
| 2 | Review average and tail latency together |
| 3 | Confirm pipelining, concurrency, TLS, and authentication settings |
| 4 | Compare host CPU, memory, network, and disk metrics |
| 5 | Decide whether the bottleneck is CPU, memory, storage, or network |

## Recommendations

### If Throughput Is Low but CPU Is Low

| Check | Why |
| --- | --- |
| Client concurrency / pipeline | May be too low for the target workload |
| Network distance / DNS | May be adding latency |
| TLS / auth overhead | May be affecting the measurement |

### If Throughput Is Low and CPU Is High

| Action | Why |
| --- | --- |
| Reduce expensive commands | Command cost may be too high |
| Revisit data model and key size | Data shape may be inefficient |
| Scale up or out | The workload may need more CPU or more shards |

### If Latency Is High During Writes

| Action | Why |
| --- | --- |
| Check AOF fsync mode | Persistence may be adding latency |
| Check storage performance | Disk may be the bottleneck |
| Check save/rewrite overlap | Background activity may coincide with peak load |

### If Tail Latency Is High

| Action | Why |
| --- | --- |
| Look for hot keys | Uneven load can create slow outliers |
| Check oversized values | Large payloads raise tail latency |
| Review slow commands and blocked clients | Command behavior may be the cause |
| Compare local vs remote results | Network effects may be causing the tail |

## Performance Best Practices

Benchmarking tells you what happened. Best practices tell you what to change before the next test.

### Data Modeling

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Keep keys compact | Reduces memory waste at scale | Key names in the tens of bytes are usually easier to manage than very long names |
| Use UUIDs carefully | Preserves uniqueness without unnecessary bloat | UUIDs are fine, but repeating them everywhere adds overhead |
| Avoid very large values | Reduces memory and latency pressure | Low-KB values are simpler to manage than MB-sized blobs |
| Use hashes for grouped fields | Packs related attributes efficiently | User profiles and session metadata often fit better in one hash |

### Memory Control

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Set realistic `maxmemory` | Leaves room for fragmentation, replication, persistence, and failover | Do not size to 100 percent of available RAM |
| Use the right eviction policy | Makes eviction intentional instead of accidental | Use eviction only when caching is the design goal |
| Review oversized keys first | Finds obvious memory offenders quickly | Keys in the hundreds of KB to MB should be inspected early |

### Latency Reduction

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Use pipelining | Reduces client-server round trips | Useful when clients send many small commands |
| Minimize cross-region calls | Avoids network distance penalties | Same-region or same-LAN traffic should be much faster |
| Avoid heavy blocking operations at peak | Prevents long request queues | Large scans or expensive processing should be scheduled carefully |

### Persistence Tuning

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Match RDB/AOF to durability needs | Balances recovery and latency | Choose a mode that meets the RPO without breaking service targets |
| Measure write amplification | Surfaces persistence overhead before production | Tightening AOF should not cause sustained write-latency regression |

### Application Behavior

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Avoid hot keys | Prevents traffic concentration on one key | No single key should dominate traffic unless designed that way |
| Batch related operations | Reduces overhead | Many small sequential operations should often be grouped |
| Use TTLs intentionally | Controls retention and memory growth | Sessions, presence markers, and caches should usually expire |
| Pick the right data type | Improves fit and efficiency | Strings, hashes, sorted sets, streams, and TTL-based data each have a role |

### Operational Discipline

| Practice | Why it helps | Example target |
| --- | --- | --- |
| Benchmark before and after changes | Proves whether tuning helped | Capture throughput, latency, CPU, and memory on both runs |
| Monitor p95 and p99 | Exposes tail behavior | p95 below 3 to 5 ms and p99 below 10 ms is a practical starting point |
| Keep config under version control | Makes behavior reproducible | Store approved settings in code or automation |
| Test failover regularly | Verifies recovery works | Recovery should meet the operational objective without excessive lag |
| Maintain runbooks | Speeds up incident response | Every common incident should have first-step checks and validation actions |

## Common Anti-Patterns

- Using Redis as a dumping ground for unbounded data
  Example warning sign: Key count and memory keep growing without TTL, retention, or archival strategy.
- Storing large blobs without retention policy
  Example warning sign: Values in the MB range are accumulating without a clear expiration or offload model.
- Enabling persistence without measuring overhead
  Example warning sign: Snapshot or AOF activity causes recurring latency spikes in production that were never tested beforehand.
- Ignoring client-side retry storms during failures
  Example warning sign: During an outage or failover, client connection attempts and retries surge enough to worsen CPU or connection pressure.

## Best-Practice Summary

| Theme | Summary |
| --- | --- |
| Data model | Keep keys, values, and data types efficient |
| Memory | Leave headroom and use eviction intentionally |
| Latency | Reduce round trips and avoid expensive peak-time work |
| Persistence | Match durability settings to the recovery requirement |
| Operations | Benchmark, version control, failover test, and document |

### If Memory Pressure Is High

| Action | Why |
| --- | --- |
| Add memory or rebalance shards | Increase available headroom |
| Remove oversized keys | Eliminate obvious memory pressure |
| Revisit TTL and retention | Reduce unnecessary data growth |
| Validate eviction policy | Ensure the policy matches workload expectations |

### If Results Look Good Only in Synthetic Tests

| Action | Why |
| --- | --- |
| Re-run with realistic command mix | Synthetic tests may hide real behavior |
| Include auth, TLS, and persistence | Production settings often change performance |
| Use `memtier_benchmark` | Closer to a real workload model |

## Important Cautions

- Never run aggressive benchmarks against production without approval.
- Benchmark with production-like configuration, not only defaults.
- Change one variable at a time so the result is explainable.
- Record exact command lines and environment details for every benchmark run.

## Fine-Tuning Areas

### Main Tuning Domains

```mermaid
mindmap
  root((Redis Tuning))
    Memory
      maxmemory
      eviction policy
      key size
    Persistence
      RDB intervals
      AOF fsync
    Networking
      pipelining
      connection behavior
    Application Design
      hot keys
      TTL usage
      batching
```

### Memory

- Set `maxmemory` appropriately
- Use efficient data structures
- Remove oversized keys
- Choose the right eviction policy

### Persistence

- Tune RDB save intervals
- Evaluate AOF fsync mode
- Measure persistence overhead under load

### Networking

- Reduce unnecessary cross-region traffic
- Tune connection counts and client behavior
- Use pipelining where supported

### Application Design

- Avoid hot keys
- Batch small operations
- Use TTL intentionally
- Reduce needless large object rewrites

## Benchmarking Process

1. Capture a baseline.
2. Change one variable at a time.
3. Re-run the benchmark.
4. Compare latency and throughput.
5. Keep documented results for future capacity planning.

## Summary

Useful benchmarking is workload-specific. The best tuning decisions come from controlled tests that mirror production behavior as closely as possible.
