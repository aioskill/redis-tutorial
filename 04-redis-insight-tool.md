# Redis Insight Tool

## What Redis Insight Provides

Redis Insight is a graphical tool used to connect to Redis deployments, browse keys, run commands, inspect memory usage, and view performance data.

## Prerequisites

- A running Redis instance or cluster
- Network access to the Redis endpoint
- Authentication details if security is enabled
- Redis Insight installed on your workstation or administration server

## Initial Setup

### Redis Insight Connection Flow

```mermaid
flowchart LR
    A[Open Redis Insight] --> B[Add Database Connection]
    B --> C[Enter Host Port and Credentials]
    C --> D[Enable TLS if Required]
    D --> E[Test Connection]
    E --> F[Browse Keys and Run Commands]
```

1. Open Redis Insight.
2. Choose to add a new database connection.
3. Enter host, port, database name, and credentials.
4. Enable TLS if the target deployment requires encryption.
5. Test the connection and save it.

## Basic Tasks

#### Start docker

```sh
cd ~/redisdocs/examples/docker-compose
docker compose up -d
docker compose ps
```

Open browser 
http://localhost:5540

Select connect existing database. (same information that you use for the connecting through redis cli)
Add URI: redis://default@ca01:10000
![image](./assets/images/redis_insight.png)

### Browse Keys

Use the browser to inspect keys, TTL values, data types, and size characteristics.

### Run Commands

Use the workbench to issue commands such as:

```text
PING
INFO
SET demo:key "hello"
GET demo:key
```

### Review Memory Usage

Inspect large keys, memory distribution, and possible optimization areas.

Example target:

- For many production environments, normal used memory should stay below about 70 to 80 percent of safe usable capacity.
- Unexpected evictions should normally remain at zero unless the deployment is intentionally using eviction as part of a cache design.

### Examine Performance

Use dashboards and statistics views to identify high command volume, latency, or resource bottlenecks.

Example target:

- Average latency below 1 ms and p95 below 3 to 5 ms is a practical starting expectation for many local-network Redis workloads.
- Sustained CPU below about 70 to 75 percent during normal peak activity usually leaves healthier operational headroom.

## Quick Validation Checklist

- Confirm the server responds to `PING`.
- Verify visible keys and expected data types.
- Review `INFO` output for memory, persistence, and replication state.
- Confirm alerts or warnings in the UI.
- Example target: `PING` should return immediately, replication should show healthy links, and no unexpected warning state should be visible for a stable environment.

## Best Practices

- Restrict access to Redis Insight to authorized administrators.
- Avoid editing production keys without change approval.
- Use the tool for inspection first and destructive actions only when necessary.
- Prefer maintenance windows for large-scale manual operations.

## Summary

Redis Insight provides a low-friction way to connect, inspect, and validate Redis environments, especially during onboarding, troubleshooting, and operational reviews.

## Lab

Use Redis Insight to connect to a Redis deployment and perform basic inspection tasks.

### Objective

| Goal | Meaning |
| --- | --- |
| Connect | Add a Redis database connection in Redis Insight |
| Inspect | Browse keys, run commands, and check memory |
| Validate | Confirm the endpoint is healthy and reachable |

### Prerequisites

| Item | Requirement |
| --- | --- |
| Redis Insight | Installed on the classroom workstation or available via Docker |
| Redis endpoint | A non-production Redis instance or cluster |
| Network access | Reachable host and port |
| Security details | TLS and authentication info if required |

If you completed the Redis architecture chapter, you may reuse the same endpoint.

### Setup

1. Open Redis Insight on the classroom workstation or use the Docker alternative.
2. Confirm the Redis endpoint is reachable from the Redis Insight host.
3. Note whether the endpoint requires TLS or authentication.

If you use Docker, connect with the Redis server IP address when hostname resolution is not available inside the container.

### Verification

Before starting, verify the endpoint with `redis-cli` if possible:

```text
redis-cli -h <host> -p <port> PING
redis-cli -h <host> -p <port> -a <password> PING
```

### Tasks

| # | Task |
| --- | --- |
| 1 | Add a new Redis database connection in Redis Insight |
| 2 | Test connectivity and save the connection |
| 3 | Browse the keyspace and identify at least three keys |
| 4 | Run `PING`, `INFO`, and `DBSIZE` in the workbench |
| 5 | Capture one observation about memory usage or key distribution |

### Deliverable

| Item | What to submit |
| --- | --- |
| Connection result | Successful connection screenshot or confirmation |
| Commands executed | The commands you ran in the workbench |
| Observation | One note about memory or key distribution |

### Success Criteria

- The learner can connect, browse, and inspect a Redis environment using Redis Insight.
