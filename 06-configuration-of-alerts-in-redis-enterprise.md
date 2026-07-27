# Configuration of Alerts in Redis Enterprise

## Purpose

Alerting helps operations teams detect cluster, node, database, shard, and proxy problems before they become outages.

Redis Enterprise exposes metrics and alert controls through the Cluster Manager UI, the REST API, and monitoring integrations such as Prometheus and Grafana.

## What To Alert On

### Alerting Model

```mermaid
flowchart LR
    Metrics[Cluster, node, database, shard, proxy metrics] --> Rules[Alert rules]
    Rules --> Warn[Warning alerts]
    Rules --> Crit[Critical alerts]
    Warn --> Ops[Operations team]
    Crit --> OnCall[On-call escalation]
    Ops --> Runbook[Runbook actions]
    OnCall --> Runbook
```

### Alert Categories

| Category | Alert condition | Recommendation |
|---|---|---|
| Availability | Node down | Trigger a critical alert if a cluster node becomes unreachable. |
| Availability | Cluster not healthy | Treat any unhealthy cluster state as urgent because it can indicate placement, failover, or capacity problems. |
| Availability | Database endpoint unavailable | Alert when the database endpoint stops responding or starts rejecting connections. |
| Availability | Replica disconnected | Alert when a replica link stays down beyond a short grace period. |
| Availability | Failed failover event | Escalate immediately because a failed failover can leave the database exposed to a larger outage. |
| Performance | High latency | Use warning and critical thresholds based on p95 and p99 latency, not only average response time. |
| Performance | High CPU | Alert when CPU remains elevated long enough to affect command execution, persistence, or failover responsiveness. |
| Performance | High memory utilization | Warn before a node reaches eviction or write-rejection territory. |
| Performance | Increased command rejection | Treat sustained command rejection or connection refusal as a high-priority signal. |
| Persistence and data safety | RDB failures | Alert immediately because failed snapshots weaken restore readiness. |
| Persistence and data safety | AOF rewrite failures | Investigate quickly because repeated rewrite failures affect durability and disk utilization. |
| Persistence and data safety | Persistence disabled unexpectedly | Treat unplanned persistence changes as a configuration drift issue. |
| Persistence and data safety | Replication lag above threshold | Base the threshold on your recovery objective and on the distance between nodes or regions. |
| Capacity | Memory above safe operating limit | Set warnings before eviction begins and critical alerts before the node approaches unsafe headroom. |
| Capacity | Connection count near maximum | Alert early enough to investigate client leaks, retry storms, or configuration limits. |
| Capacity | Disk usage near limit | Reserve enough disk for snapshots, AOF rewrites, logs, and temporary files. |

## Common Alert Thresholds

Thresholds vary by environment, but useful starting points are:

| Signal | Starting point |
|---|---|
| Memory usage | Above 80 to 85 percent |
| Replication lag | Above agreed SLA |
| Error rate | Above baseline |
| Shard placement | Not healthy |
| Database endpoint | Not responding |

Treat these as starting points only. Final values should be adjusted using production baselines, region latency, and business tolerance for delay or loss.

## Alert Sources

| Source | Best use |
|---|---|
| Cluster Manager UI metrics and alert settings | Use the UI to review live cluster, node, database, shard, and proxy metrics. |
| REST API | Use the API when you need automation or configuration as code. |
| Prometheus metrics endpoint | Use Prometheus for scraping, storage, and alert rules. |
| Redis Enterprise logs | Use logs to capture failover events, persistence errors, and authentication issues. |
| Infrastructure monitoring platforms | Correlate Redis Enterprise metrics with host CPU, disk, and network behavior. |

## Monitoring Systems Used In Practice

### 1. Built-In Redis Enterprise Monitoring

Redis Enterprise provides real-time metrics in the Cluster Manager UI for:

- cluster
- node
- database
- shard
- proxy

Use the UI when you want:

- quick troubleshooting
- visibility into node and database health
- a direct view of alert state and recent events

Practical workflow:

1. Open `https://ca01:8443`.
2. Check `Cluster > Metrics`.
3. Check `Node > Metrics` for each node.
4. Check `Database > Metrics` for the affected database.
5. Review `Cluster > Alert Settings` for alert configuration and current state.

### 2. Prometheus, Grafana, and Alertmanager

Prometheus and Grafana are common integrations for Redis Enterprise monitoring.

| Component | Role |
|---|---|
| Prometheus | Collects and stores metrics. |
| Grafana | Visualizes dashboards. |
| Alertmanager | Routes alerts to email, Slack, PagerDuty, or similar systems. |

Why teams choose this stack:

- it is common in infrastructure and Kubernetes environments
- it provides long-term metric retention and flexible alert routing
- it can combine Redis Enterprise metrics with host and application metrics

### 3. Datadog and Other Enterprise Observability Platforms

Enterprise teams often use Datadog, New Relic, Dynatrace, or an internal observability platform when Redis Enterprise is part of a larger monitoring standard.

Why teams choose them:

- central governance
- unified alert routing
- standard dashboards across multiple systems

## Sample Admin Procedure

Use the following repeatable checklist when enabling a new Redis Enterprise alert:

1. Confirm the source metric exists.
2. Confirm labels identify cluster, node, database, shard, and proxy.
3. Set warning and critical thresholds.
4. Add a duration to avoid alert flapping.
5. Define alert title and description.
6. Define routing target.
7. Link the correct runbook.
8. Test in non-production.
9. Enable in production.
10. Review after one week and tune if needed.

## Example Alert Implementation Matrix

| Alert | Warning | Critical | Suggested Duration | First Admin Action |
|---|---|---|---|---|
| High memory usage | 75 to 80 percent | 85 to 90 percent | 5 min | Check evictions, fragmentation, and database size |
| High CPU | 75 percent | 85 to 90 percent | 5 min | Check command load, slowlog, and persistence activity |
| High p95 latency | 3 to 5 ms | 10 ms or higher | 5 min | Compare with CPU, network, and persistence events |
| Replica disconnected | 1 to 2 min disconnected | Multiple replicas affected or long disconnect | 1 to 2 min | Check replication link and network path |
| Replication lag | Above local baseline or 100 ms | 500 ms or above, or policy threshold | 2 to 5 min | Check network path, primary load, and replica health |
| Disk usage | 70 to 75 percent | 85 percent or higher | 5 min | Check persistence files, logs, and free space |
| Cluster not healthy | Not usually needed | Immediate critical | Short debounce | Check cluster state and failed nodes immediately |

## Day-2 Operations Guidance

After alerts are in place, the administration team should review:

- which alerts fired this week
- which alerts were actionable
- which alerts were noisy
- which thresholds were too strict or too loose
- whether runbooks actually helped responders

## Summary

Redis Enterprise alerting is about cluster, node, database, shard, and proxy health. Use the Cluster Manager UI for built-in metrics and alerts, and use Prometheus or another observability stack when you need dashboarding, alert routing, and long-term trend analysis.

## Source Note

This chapter is based on the official Redis documentation for:

- [Monitoring with metrics and alerts](https://redis.io/docs/latest/operate/rs/7.4/clusters/monitoring/)
- [Get started with monitoring Redis Enterprise Software](https://redis.io/docs/latest/operate/rs/7.22/monitoring/prometheus_and_grafana/)
- [Redis Software observability and monitoring guidance](https://redis.io/docs/latest/operate/rs/monitoring/observability/)
- [Alerts and events](https://redis.io/docs/latest/operate/rs/clusters/logging/alerts-events/)
