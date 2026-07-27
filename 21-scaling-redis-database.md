# Scaling Redis Database

## Why Scale

Redis environments are commonly scaled when memory pressure, throughput demand, or shard imbalance begins to affect stability or latency.

## Two Main Scaling Paths

### Scaling Decision

```mermaid
flowchart TD
    A[Capacity pressure detected] --> B{Main problem}
    B -->|Memory headroom on current nodes| C[Vertical scaling]
    B -->|Shard overload or uneven distribution| D[Horizontal scaling]
    C --> E[Increase RAM or CPU]
    D --> F[Add shards and rebalance shard placement]
```

### Vertical Scaling

Increase memory or CPU on existing nodes. This is simpler but has hardware and restart limits.

### Horizontal Scaling

Add shards to distribute keys and workload across more nodes.

## When to Add Memory

| Signal | Why add memory | Rule of thumb |
| --- | --- | --- |
| Memory use is consistently near threshold | The problem is capacity pressure, not shard distribution | If steady-state use is about 75 to 80 percent of safe usable capacity, more memory may be justified |
| Evictions are increasing | The node needs more headroom or a policy change | Unexpected evictions should normally be zero for non-eviction workloads |
| The dataset still fits the current shard count | Keep the shard count if latency and distribution stay acceptable | Per-shard latency should stay near target and no shard should be much hotter than the others |

## When to Add Shards

| Signal | Why add shards | Rule of thumb |
| --- | --- | --- |
| Single shards are overloaded | One or more primaries are saturated even if the whole database still looks fine | If one shard stays hotter in CPU, latency, or memory than the rest, redistribute or add shards |
| Hot partition patterns are observed | One key range or shard set is getting disproportionate traffic | Add shards when the load is uneven rather than uniformly high |
| Memory headroom is still insufficient after cleanup | Scaling up did not create durable operating room | If normal memory stays above about 80 percent after cleanup or tuning, scaling out becomes more urgent |
| Future growth needs better distribution | Avoid a crisis by spreading load earlier | Add shards before the forecasted growth creates a bottleneck |

## Planning Steps

1. Review current memory, key distribution, and latency.
2. Estimate future growth.
3. Choose vertical or horizontal scaling.
4. Schedule rebalance activity if adding shards.
5. Validate application awareness of database behavior.

## Practical Guide to Cluster Sizing and Planning

Cluster sizing should be based on usable capacity, not raw installed memory alone. A practical plan considers dataset size, growth, replica count, persistence overhead, failover headroom, and per-shard traffic distribution.

### Sizing Workflow

```mermaid
flowchart LR
    A[Estimate dataset size] --> B[Add growth forecast]
    B --> C[Add memory overhead and failover headroom]
    C --> D[Estimate per-shard load]
    D --> E[Choose shard count]
    E --> F[Choose node memory and CPU]
    F --> G[Validate with benchmark and rebalance plan]
```

## What to Collect Before Sizing

| Item | Why it matters | Rule of thumb |
| --- | --- | --- |
| Current dataset size | Use real usage, not a rough guess | Measure used memory, key count, large keys, and per-shard spread |
| Growth forecast | Plan beyond today's footprint | Use the next 6 to 12 months of key, value, and traffic growth |
| Peak throughput and latency targets | Sizing must survive spikes | Plan for peak load plus about 20 to 30 percent reserve |
| Replica and availability model | Non-primary nodes consume real capacity | Include replica count and failover expectations |
| Persistence settings | RDB and AOF add background cost | Include memory, CPU, disk, and I/O overhead |
| Hot key or uneven access patterns | One shard can be overloaded even when totals look fine | Check whether load is evenly distributed |

## Memory Planning Rule of Thumb

For planning purposes, start with:

```text
Required usable dataset
+ growth headroom
+ memory overhead
+ failover and operational headroom
= target primary memory footprint
```

Then divide by the number of primary shards you expect to run.

| Recommendation | Why it matters |
| --- | --- |
| Do not plan to run each primary at 100 percent of installed RAM | You need room for bursts and background operations |
| Reserve headroom for fragmentation, replication buffers, client buffers, snapshots, AOF rewrite activity, and failover | These costs still consume real memory |
| Keep normal operating usage well below total available memory | Maximizing utilization usually reduces safety |
| Aim for around 70 to 80 percent of safe usable capacity | This leaves practical operating room |

## CPU Planning Guidance

| Signal | Why it matters | Rule of thumb |
| --- | --- | --- |
| Small dataset but high command volume | CPU can be the limit even when memory is fine | Size CPU based on concurrency and command cost |
| Expensive commands or hot keys | One shard can saturate while others stay idle | Check whether the shard needs more CPU or better distribution |
| TLS, modules, and persistence are enabled | These features increase CPU demand | Include them in benchmark tests before final hardware choice |
| Sustained CPU above normal peak | The shard has too little production headroom | About 80 to 85 percent at peak is usually too high |

## Shard Count Planning

| Factor | Why it matters | Rule of thumb |
| --- | --- | --- |
| Memory per shard | Each primary needs burst and failover headroom | Keep free memory on every primary |
| Traffic per shard | One shard can become the bottleneck | Check ops/sec and latency targets per shard |
| Rebalance complexity | More shards improve distribution but add overhead | Use only as many shards as the workload needs |
| Future expansion | Avoid another urgent rebalance later | Choose a shard count that supports near-term growth |

Example target:

- No shard should remain the clear sustained hotspot at peak load.
- Each shard should keep memory and CPU headroom after growth and failover assumptions.

## Simple Worked Example

| Assumption | Value |
| --- | --- |
| Current logical dataset | 300 GB |
| Expected 12-month growth | 30 percent |
| Persistence and memory overhead reserve | 20 percent |
| Failover and operational headroom reserve | 20 percent |

Step 1:

```text
300 GB dataset
+ 90 GB growth
= 390 GB
```

Step 2:

```text
390 GB
+ 78 GB overhead reserve
+ 78 GB failover reserve
= 546 GB target primary capacity
```

Step 3:

If you choose 6 primary shards:

```text
546 GB / 6 = 91 GB per primary shard target
```

This means each primary should be sized comfortably above 91 GB usable operational capacity, not exactly at 91 GB installed memory.

## Choosing Between Fewer Large Shards and More Small Shards

| Option | Benefit | Tradeoff |
| --- | --- | --- |
| Fewer large shards | Simpler to manage | Higher per-shard risk and harder rebalance |
| More small shards | Better distribution and growth flexibility | More topology complexity and coordination |

## Practical Sizing Recommendations

| Recommendation | Why it matters |
| --- | --- |
| Benchmark before finalizing the hardware plan | Synthetic estimates are not enough; test realistic traffic |
| Size for failure, not only steady state | The cluster must stay safe when a node fails |
| Review per-shard metrics regularly | Cluster averages can hide one overloaded shard |
| Revisit sizing after major workload changes | New features or encryption can change requirements materially |

## Common Planning Mistakes

| Mistake | Why it hurts |
| --- | --- |
| Sizing only by total memory | You miss CPU, traffic, and per-shard imbalance |
| Ignoring headroom | Failover and persistence become unstable |
| Assuming even key distribution | Hot keys can overload one shard |
| Forgetting persistence overhead | Background save and rewrite activity needs resources |
| Treating replica nodes as free capacity | Replicas consume real hardware |

## Post-Scale Checks

| Check | Why it matters | Rule of thumb |
| --- | --- | --- |
| Memory headroom improves | Each primary needs safe margin for failover and background tasks | Return to a safer operating band, often below 70 to 80 percent of safe capacity |
| Shard placement is balanced | Even shard counts do not always mean even load | Review both placement and actual workload distribution |
| Latency returns to expected range | Compare against the baseline, not just current snapshots | Latency should return close to benchmarked expectations |
| Replication remains healthy | Replicas must catch up after rebalance or expansion | Replication lag should settle back to normal |

## Best Practices

| Practice | Why it matters |
| --- | --- |
| Do not scale only on total memory | Per-shard metrics reveal bottlenecks that cluster-wide averages can hide |
| Leave operational headroom for failover and background tasks | Plan for replica promotion, rewrites, snapshots, and temporary bursts |
| Re-test backup and restore timing after scale changes | Larger datasets or more shards can change recovery behavior materially |

## Summary

| Memory scaling | Shard scaling |
| --- | --- |
| Solves capacity pressure quickly | Fixes capacity and distribution together |
| Best when the problem is mostly headroom | Best when one shard or key range is hot |
| Keeps the shard count unchanged | Changes how work is spread across the cluster |

Choose the option that matches the bottleneck, not the one that looks simpler on paper.

## Exercise

Use the following exercises to apply the chapter to a real sizing decision.

### Scenario 1: Cluster Sizing and Planning

| Item | Detail |
| --- | --- |
| Goal | Build a practical sizing plan from a single-site workload |
| Inputs | Current dataset size, growth rate, peak ops/sec, read/write mix, HA, persistence, TLS, hot-key risk |
| Deliverable | Growth calculation, headroom assumptions, proposed shard count, node memory approach, validation plan |
| Success criteria | The plan accounts for growth, failover, and realistic benchmark validation |

Tasks:

| # | Task |
| --- | --- |
| 1 | Calculate projected dataset size after growth |
| 2 | Add headroom for overhead, persistence, and failover |
| 3 | Propose a primary shard count |
| 4 | Estimate the usable memory target per shard |
| 5 | Decide whether fewer large shards or more small shards fits the scenario better |
| 6 | List at least three risks that could invalidate the sizing |
| 7 | Define the benchmark or validation you would run before approval |

### Scenario 2: Multi-Datacenter Cluster Sizing

| Item | Detail |
| --- | --- |
| Goal | Design a multi-datacenter Redis layout with resilience |
| Inputs | Current dataset size, growth rate, peak ops/sec, read/write mix, replica placement, failover expectations, TLS, background peaks |
| Deliverable | Growth calculation, headroom assumptions, primary/replica layout, per-shard memory target, validation plan |
| Success criteria | The plan accounts for growth, failover, cross-datacenter resilience, and per-shard limits |

Tasks:

| # | Task |
| --- | --- |
| 1 | Calculate projected dataset size after growth |
| 2 | Add reserve for memory overhead and failover headroom |
| 3 | Propose the number of primary shards |
| 4 | Propose replica distribution across datacenters |
| 5 | Explain how the design handles node and datacenter failure |
| 6 | Identify whether memory, CPU, or shard distribution is the likely limit |
| 7 | List at least four risks to review before approval |
| 8 | Define the benchmark and validation plan before go-live |

### Practical Resize Guide

Use this guide when you need to change a Redis Enterprise database after it has already been created.

#### 1. Review the Current Database State

| What to check | Why it matters |
| --- | --- |
| `rladmin status databases` | Shows current database status |
| `rladmin info db <db-name-or-id>` | Shows current memory, shard count, endpoint, and policy |
| `rladmin status shards db <db-name-or-id>` | Shows shard layout and placement |

Record:

- current database name or ID
- current memory limit
- current shard count
- current placement policy
- current endpoint

#### 2. Increase or Decrease Memory

| Action | How to do it | What to verify |
| --- | --- | --- |
| Increase memory | Use the Cluster Manager UI or REST API `PUT /v1/bdbs/{uid}` | The database remains healthy and the endpoint still works |
| Decrease memory | Lower the memory limit after confirming the live dataset fits | The database stays healthy and does not enter eviction pressure |

Practical notes:

- a lower limit is only safe if the live dataset, replicas, and overhead still fit
- if the new limit is too low, expect eviction pressure or a failed configuration change

#### 3. Increase the Number of Shards

| Step | Action |
| --- | --- |
| 1 | Open the Cluster Manager UI |
| 2 | Go to `Databases` and select the database |
| 3 | Choose `Edit` |
| 4 | Increase the shard count in the sharding settings |
| 5 | Save the change |
| 6 | Recheck `rladmin status shards db <db-name-or-id>` |

Meaning:

- in-place resharding increases shard count
- the database stays available through the endpoint while Redis Enterprise redistributes the shards

#### 4. Decrease the Number of Shards

Redis Enterprise does not reduce shard count in place.

| Step | Action |
| --- | --- |
| 1 | Create a new database with the smaller shard count |
| 2 | Copy or synchronize the data to the new database |
| 3 | Cut application traffic over to the new endpoint |
| 4 | Verify health with `rladmin status databases` and `rladmin status shards db <db-name-or-id>` |
| 5 | Remove the old database after cutover |

Helpful migration options:

- ReplicaOf for live synchronization
- RIOT for export/import style migration

#### 5. Adjust Shard Placement with `rladmin`

| Command | Meaning |
| --- | --- |
| `rladmin tune db db:<id> shards_placement sparse` | Spread shards across more nodes |
| `rladmin tune db db:<id> shards_placement dense` | Pack shards more tightly on fewer nodes |

Use placement tuning when you want to change distribution behavior after a resize, not when you are trying to change the database's total shard count.

#### 6. Verify the Result

| Command | What to confirm |
| --- | --- |
| `rladmin status databases` | Database is `active` |
| `rladmin status shards db <db-name-or-id>` | New shard layout matches the design |
| `rladmin info db <db-name-or-id>` | New memory limit and placement policy are reflected |

Check that:

- the endpoint still responds
- replicas remain healthy
- the new memory limit is reflected in the UI or database settings
