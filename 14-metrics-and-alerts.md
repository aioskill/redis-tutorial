# Chapter 14 Lab: Metrics and Alerts

## Objective

Set up Redis Enterprise monitoring and alerting, then verify metrics collection and alert routing end to end.

## Prerequisites

- A Redis Enterprise cluster that is already installed and healthy
- `rladmin` on a cluster node, typically `ca01`
- Browser access to the Cluster Manager UI at `https://ca01:8443`
- A monitoring host with Docker and browser access
- If you use Prometheus scraping, the Redis Enterprise metrics endpoint required by your version

In the classroom layout, the Redis Enterprise nodes are typically `ca01`, `ca02`, `ca03`, and `ca04`.

## Service Summary

| Service | Endpoint | How to reach it | Description |
| --- | --- | --- | --- |
| Redis Enterprise metrics endpoint | `https://<node>:8070/v2/redis` | From Prometheus or `curl -k https://127.0.0.1:8070/v2/redis` on `ca01` | Exposes Redis Enterprise metrics for scraping. |
| Prometheus | `http://<monitoring-host>:9090` | Browser UI or `curl` to the Prometheus API | Scrapes metrics, evaluates alert rules, and stores time series data. |
| Alertmanager | `http://<monitoring-host>:9093` | Browser UI | Receives firing alerts from Prometheus and routes notifications. |
| Grafana | `http://<monitoring-host>:3001` | Browser UI | Visualizes Prometheus data in dashboards and panels. |
| RedisInsight | `http://<monitoring-host>:5540` | Browser UI | Optional Redis inspection and query tool for the lab. |

## Fetch Metrics via REST API

Redis Enterprise also exposes metrics through its secure REST API on the management port. These endpoints return interval-based statistics or the most recent sample, depending on the path you use.

| REST API endpoint | What it returns | Notes |
| --- | --- | --- |
| `GET /v1/cluster/stats` | Cluster statistics | Use `interval`, `stime`, and `etime` to choose the time window. |
| `GET /v1/cluster/stats/last` | Most recent cluster statistics | Good for quick checks and automation. |
| `GET /v1/nodes/stats` | Statistics for all nodes | Returns node-level metrics for the selected interval. |
| `GET /v1/nodes/stats/{uid}` | Statistics for one node | Replace `{uid}` with the node UID. |
| `GET /v1/nodes/stats/last` | Most recent statistics for all nodes | Useful when you only want the latest sample. |
| `GET /v1/nodes/stats/last/{uid}` | Most recent statistics for one node | Replace `{uid}` with the node UID. |
| `GET /v1/bdbs/stats` | Statistics for all databases | Returns database-level metrics for the selected interval. |
| `GET /v1/bdbs/stats/{uid}` | Statistics for one database | Replace `{uid}` with the database UID. |
| `GET /v1/bdbs/stats/last` | Most recent statistics for all databases | Useful for one-shot polling. |
| `GET /v1/bdbs/stats/last/{uid}` | Most recent statistics for one database | Replace `{uid}` with the database UID. |
| `GET /v1/shards/stats` | Statistics for all shards | Optional `parent_uid` filters the shard list to one database. |
| `GET /v1/shards/stats/{uid}` | Statistics for one shard | Replace `{uid}` with the shard UID. |
| `GET /v1/endpoints/stats` | Statistics for endpoint-proxy links | Returns both endpoints and listeners for backward compatibility. |

The REST API uses HTTPS and Basic Auth. In this lab, the management endpoint is typically `https://ca01:9443`.


Create env variable for credentials

```bash
ADMIN_CREDENTIALS=admin@example.com:password123
```

Use the same credentials that you use to login to the https://ca01:8443

ADMIN_CREDENTIALS={username}:{password}

Example requests:

```bash
curl -k -u "$ADMIN_CREDENTIALS" \
  "https://ca01:9443/v1/cluster/stats/last?interval=1sec"
```

```bash
curl -k -u "$ADMIN_CREDENTIALS" \
  "https://ca01:9443/v1/bdbs/stats/last/4?metrics=used_memory,no_of_keys"
```

```bash
curl -k -u "$ADMIN_CREDENTIALS" \
  "https://ca01:9443/v1/shards/stats?parent_uid=4&interval=1hour"
```

Use these endpoints when you want:
- a one-time JSON snapshot for scripting or troubleshooting
- cluster, node, database, shard, or endpoint statistics outside Prometheus
- exact values by interval instead of Prometheus time-series queries

### Prometheus vs REST API

| Method | Best for | Output | Typical use |
| --- | --- | --- | --- |
| Prometheus scrape endpoint | Continuous monitoring and alerting | Time series | Dashboards, alert rules, trending, SRE monitoring |
| REST API stats endpoints | Point-in-time or interval-based retrieval | JSON | Scripts, troubleshooting, automation, ad hoc checks |

Practical rule:
- use Prometheus when you want charts and alerts over time
- use the REST API when you want a JSON response for a specific object or interval

## Setup

### 1. Verify Cluster Health

From `ca01`, confirm the cluster is healthy:

```bash
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
```

Expected result:

- the cluster is healthy
- nodes are online
- databases and shards are visible

### 2. Review Built-In Metrics

Open the Cluster Manager UI at:

```text
https://ca01:8443
```

Review:

- `Cluster > Metrics`
- `Node > Metrics`
- `Database > Metrics`
- `Cluster > Alert Settings`

Record one metric for each category:

- availability
- performance
- persistence or data safety
- capacity

### 3. Enable One Alert

In the Cluster Manager UI:

1. Open `Cluster > Alert Settings`.
2. Enable a warning alert for a resource that matters in your lab, such as memory or throughput.
3. Set a critical threshold for the same signal.
4. Save the settings.

Practical note:

- use separate warning and critical thresholds

### 4. Configure Prometheus Scraping

If your environment uses Prometheus and Grafana, point Prometheus at the Redis Enterprise metrics endpoint for your version.

Example scrape configuration:

```yaml
scrape_configs:
  - job_name: redis-enterprise
    scheme: https
    metrics_path: /v2/redis
    scrape_interval: 15s
    tls_config:
      insecure_skip_verify: true
    static_configs:
      - targets:
          - ca01:8070
        labels:
          cluster: redis-enterprise-lab
          environment: classroom
```

If Prometheus supports live reload in your deployment, apply the updated scrape configuration and trigger a reload:

```bash
curl -X POST http://<prometheus-host>:9090/-/reload
```

If your Prometheus deployment does not expose the reload endpoint, restart the Prometheus service after updating the configuration file.

### 5. Start The Monitoring Stack

The monitoring stack files are in:

```bash
examples/docker-compose/ch09-monitoring/
```

Start Prometheus, Alertmanager, Grafana, and RedisInsight:

```bash
docker compose -f examples/docker-compose/ch09-monitoring/docker-compose.yml up -d
```

## Verification

### 6. Verify The Metrics Endpoint

From `ca01`, check that the metrics endpoint is reachable:

```bash
curl -k https://127.0.0.1:8070/v2/redis | head
```

`ca01:8070` is the node-level listener for the metrics service. When Prometheus runs on another host, use the node hostname only if that host can resolve and reach the node on port `8070`. The scrape path is `/v2/redis` over HTTPS.

### 7. Verify Prometheus Targets

Open Prometheus and confirm the target is `UP`:

```text
http://<monitoring-host>:9090/targets
```

You should see the Redis Enterprise target listed.

### 7a. Verify PromQL Data

Use these PromQL queries to confirm that Prometheus is receiving per-node Redis Enterprise metrics:

```promql
up{job="redis"}
```

Expected result:

- one series per Redis node target

```promql
count by (instance) (up{job="redis"})
```

Expected result:

- one count per Redis node instance

```promql
redis_server_allocator_allocated{job="redis"}
```

Expected result:

- one time series per Redis node with the `instance` label showing `192.168.123.11:8070`, `192.168.123.12:8070`, `192.168.123.13:8070`, and `192.168.123.14:8070`

If you only see one series, check the `instance` label and confirm the target list in Prometheus. A per-node metric should show one series per scraped node.

Note:

- the Prometheus `Table` tab usually shows an instant query result at one timestamp
- the `Graph` tab shows samples over the selected time range
- if the `Table` tab shows fewer rows than the `Graph` tab, the metric is still present; you are just viewing a single instant rather than the full range
- for `up{job="redis"}`, `1` means the target is currently reachable and `0` means the scrape failed
- for per-node metrics, more than one series means Prometheus is scraping more than one node or shard for that metric
- for counters and rates, a value of `0` can still be valid if the workload is idle during the selected time range
- use the `instance` label to see which node or shard produced each series
- in the current lab environment, one Redis target may show `up = 0`; that is a real scrape failure and is useful for understanding how Prometheus reports an unhealthy endpoint

### 7b. Starter SRE Metrics

Use these as a compact dashboard and alert starting point. Tune thresholds to your workload and baseline.

| Metric | Why it matters | Example PromQL |
| --- | --- | --- |
| Availability | Detect a shard or database outage quickly. | `min by (db, instance) (redis_server_up{job="redis"})` |
| Used memory | Tracks actual data growth on primary shards. | `sum by (db, instance) (redis_server_used_memory{job="redis",role="master"})` |
| Resident memory | Helps catch RSS pressure and node memory risk. | `sum by (db, instance) (redis_server_allocator_resident{job="redis"})` |
| Fragmentation | Shows allocator overhead that can lead to inefficiency. | `avg by (db, instance) (redis_server_mem_fragmentation_ratio{job="redis"})` |
| Connected clients | Reveals connection growth or client pressure. | `sum by (db, instance) (redis_server_connected_clients{job="redis"})` |
| Blocked clients | Highlights blocking commands or stuck consumers. | `sum by (db, instance) (redis_server_blocked_clients{job="redis"})` |
| Command throughput | Shows load changes and traffic spikes. | `sum by (db) (rate(redis_server_total_commands_processed{job="redis"}[5m]))` |
| Network throughput | Detects bandwidth growth or hot-key traffic. | `sum by (db) (rate(redis_server_total_net_input_bytes{job="redis"}[5m]))` |
| Cache hit ratio | A falling ratio often means the cache is no longer absorbing traffic well. | `sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) / clamp_min(sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) + sum by (db) (redis_server_keyspace_read_misses{job="redis",role="master"}), 1)` |
| Evictions | Indicates memory pressure or an eviction policy actively removing keys. | `sum by (db) (redis_server_evicted_keys{job="redis"}) - sum by (db) (redis_server_evicted_keys{job="redis"} offset 15m)` |
| Replication health | Confirms the replica link is still healthy. | `min by (db, instance) (redis_server_master_link_status{job="redis"})` |

Useful follow-up signals for persistence work:

```promql
max by (db) (redis_server_rdb_bgsave_in_progress{job="redis"})
max by (db) (redis_server_aof_rewrite_in_progress{job="redis"})
```

Use node-level grouping with `by (instance)` when you want to see which scraped node is affected, and database-level grouping with `by (db)` when you want to summarize one database across its shards.

Note:

- the hit-ratio example uses `role="master"` so it tracks the serving shard
- Prometheus may show a naming hint for `redis_server_keyspace_read_hits` because the metric name does not end in `_total`
- the lab uses the raw cumulative counters here to keep the example warning-free in the UI
- `clamp_min(..., 1)` avoids divide-by-zero when the miss count is temporarily zero
- if you want a cluster-wide ratio, remove the `by (db)` grouping and keep the same numerator and denominator structure

### 7c. Starter Alert Rules

These are conservative starting points. Tune the thresholds to your normal workload and traffic pattern.

The `for:` field delays firing until the condition has stayed true for the stated time, which helps filter out short spikes and scrape glitches.

| Alert | Example PromQL | Suggested `for:` | Why it matters |
| --- | --- | --- | --- |
| Shard or database down | `min by (db, instance) (redis_server_up{job="redis"}) < 1` | `2m` | Catches a hard outage quickly. |
| Replication link down | `min by (db, instance) (redis_server_master_link_status{job="redis"}) < 1` | `2m` | A replica is no longer healthy. |
| Evictions happening | `sum by (db) (redis_server_evicted_keys{job="redis"}) - sum by (db) (redis_server_evicted_keys{job="redis"} offset 15m) > 0` | `0m` | Keys are being removed because memory pressure is real. |
| Fragmentation high | `avg by (db) (redis_server_mem_fragmentation_ratio{job="redis"}) > 1.5` | `10m` | Fragmentation may be wasting memory or causing pressure. |
| Blocked clients | `sum by (db) (redis_server_blocked_clients{job="redis"}) > 0` | `5m` | Blocking calls may be stalling requests. |
| Low hit ratio | `(sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) / clamp_min(sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) + sum by (db) (redis_server_keyspace_read_misses{job="redis",role="master"}), 1)) < 0.90` | `10m` | The cache is missing too often. |
| BGSAVE in progress too long | `max by (db) (redis_server_rdb_bgsave_in_progress{job="redis"}) == 1` | `15m` | Persistence work is still running. |
| AOF rewrite in progress too long | `max by (db) (redis_server_aof_rewrite_in_progress{job="redis"}) == 1` | `15m` | AOF rewrite is still running. |
| Connection surge | `sum by (db) (redis_server_connected_clients{job="redis"}) > 1000` | `5m` | Sudden growth may mean a client leak or load spike. |

For rate-based capacity tracking, add a dashboard panel for:

```promql
sum by (db) (rate(redis_server_total_commands_processed{job="redis"}[5m]))
sum by (db) (rate(redis_server_total_net_input_bytes{job="redis"}[5m]))
sum by (db) (rate(redis_server_total_net_output_bytes{job="redis"}[5m]))
```

Use `instance` labels when you need node-specific alerts, and `db` labels when you want one alert per database.

If you want to copy the starter rules directly into Prometheus, use this `alert.rules.yml` example:

```yaml
groups:
  - name: redis-enterprise-starter
    rules:
      - alert: RedisShardOrDatabaseDown
        expr: min by (db, instance) (redis_server_up{job="redis"}) < 1
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: Redis shard or database is down
          description: A Redis Enterprise shard or database is no longer reporting as up.

      - alert: RedisReplicationLinkDown
        expr: min by (db, instance) (redis_server_master_link_status{job="redis"}) < 1
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: Redis replication link is down
          description: A replica is no longer connected to its master.

      - alert: RedisEvictionsDetected
        expr: sum by (db) (redis_server_evicted_keys{job="redis"}) - sum by (db) (redis_server_evicted_keys{job="redis"} offset 15m) > 0
        for: 0m
        labels:
          severity: warning
        annotations:
          summary: Redis evictions are happening
          description: Keys are being evicted, usually because the database is under memory pressure.

      - alert: RedisFragmentationHigh
        expr: avg by (db) (redis_server_mem_fragmentation_ratio{job="redis"}) > 1.5
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: Redis memory fragmentation is high
          description: Memory fragmentation is above the recommended threshold for a sustained period.

      - alert: RedisBlockedClients
        expr: sum by (db) (redis_server_blocked_clients{job="redis"}) > 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: Redis blocked clients detected
          description: One or more clients are blocked and may be waiting on a slow or blocking command.

      - alert: RedisLowHitRatio
        expr: (sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) / clamp_min(sum by (db) (redis_server_keyspace_read_hits{job="redis",role="master"}) + sum by (db) (redis_server_keyspace_read_misses{job="redis",role="master"}), 1)) < 0.90
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: Redis cache hit ratio is low
          description: The cache is missing too often and may need tuning or a larger working set.

      - alert: RedisBGSAVERunningTooLong
        expr: max by (db) (redis_server_rdb_bgsave_in_progress{job="redis"}) == 1
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: Redis background save is still running
          description: Snapshot persistence is still in progress after the expected window.

      - alert: RedisAOFRewriteRunningTooLong
        expr: max by (db) (redis_server_aof_rewrite_in_progress{job="redis"}) == 1
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: Redis AOF rewrite is still running
          description: The AOF rewrite process has remained active for longer than expected.
```

To send email notifications, update [examples/docker-compose/alertmanager.yml](/home/aio/training/redisdocs/examples/docker-compose/alertmanager.yml) with your SMTP host, sender, username, password, and recipient, then restart Alertmanager.

### 8. Verify Grafana And Alertmanager

Open the services in a browser:

```text
http://<monitoring-host>:3000
http://<monitoring-host>:9093
```

Confirm:

- Grafana opens successfully
- Alertmanager opens successfully
- Prometheus can reach the Redis Enterprise metrics endpoint

## Diagnostics

If metrics are missing:

- confirm the Redis Enterprise metrics endpoint is reachable
- confirm authentication and TLS settings if required
- confirm the monitoring host can reach the cluster
- confirm Prometheus has the correct target name

If dashboards do not load:

- verify Grafana is running on port `3000`
- verify the browser can reach the monitoring host

If alerts do not appear:

- verify the alert rule file was mounted correctly
- verify the rule syntax in Prometheus
- verify Alertmanager is reachable from Prometheus

## Tasks

Complete the following tasks and record your observations.

1. Open the Cluster Manager UI and note one cluster metric, one node metric, and one database metric.
2. Enable one warning alert and one critical alert in `Cluster > Alert Settings`.
3. Add the Redis Enterprise metrics endpoint to the Prometheus scrape list.
4. Verify that Prometheus shows the Redis Enterprise target as `UP`.
5. Confirm that Alertmanager is reachable and ready to receive alerts.
6. Open Grafana and confirm the monitoring UI is available.
7. Explain which alert is best used as a smoke test before simulating a database memory or replication issue.






# Memory Fragmentation 

Redis memory fragmentation occurs when the underlying memory allocator (typically jemalloc) releases memory pages back from deleted data, but the operating system cannot fully reclaim them because small, active data points remain scattered within those same memory blocks. Over time, this leaves non-contiguous gaps of unusable memory, forcing Redis to consume more physical RAM than its actual data requires.

```
fragmentation = used_memory_rss / used_memory
used_memory_rss: The total physical memory allocated to Redis as reported by the Operating System.
used_memory: The actual memory used by Redis to store your data and keys.
```

Check fragmentation 
```
redis-cli INFO memory
```

Understanding the Ratio 
Scale1.0 to 1.2: Healthy. Memory allocation is efficient and tightly packed.Above 1.5: Excessive fragmentation. Redis is consuming 150% or more of the physical memory it actually needs, increasing the risk of Out-Of-Memory (OOM) crashes. 
Below 1.0: The system is swapping memory to the disk. This will drastically drop Redis performance and increase latency.

How to Fix and Manage Fragmentation

Enable automatic background defragmenter. It shifts data to contiguous blocks on the fly, freeing empty memory chunks back to the OS. Turn it on dynamically. It increases CPU usage.
```
redis-cli CONFIG SET activedefrag yes
```

Manual purging after heavy deletion operation
```
redis-cli MEMORY PURGE
```

If a long-running Redis instance refuses to reduce its fragmentation ratio via active defragmentation or manual purging, a rolling restart of the service will force the OS to completely reclaim the scattered memory layout.
