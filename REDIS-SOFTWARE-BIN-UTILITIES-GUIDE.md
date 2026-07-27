# Redis Enterprise Utilities Under `/opt/redislabs/bin`

## Objective

Understand the most important administrative utilities installed under `/opt/redislabs/bin`, what each one is for, and when an administrator should use it.

## Scope

This guide focuses on the Redis Enterprise / Redis Software tools that are useful for day-to-day administration, validation, troubleshooting, and support. It does not document every internal helper binary in depth.

## Abbreviations

- `ACL` - Access Control List
- `API` - Application Programming Interface
- `BDB` - Database object in Redis Enterprise documentation and tooling
- `CCS` - Cluster Configuration Store
- `CLI` - Command-Line Interface
- `CRDB` - Conflict-Free Replicated Database, the older name for an Active-Active database
- `DMC` - Internal Redis Enterprise data-path/proxy component name used by some tools
- `RDB` - Redis Database dump file format
- `TLS` - Transport Layer Security
- `UI` - User Interface

## How To Read This Directory

The `/opt/redislabs/bin` directory contains:

- primary administrative tools
- Redis command-line tools
- cluster and database management utilities
- maintenance and support helpers
- internal daemons and wrappers used by the platform itself

For most operators, the first tools to learn are `rladmin`, `redis-cli`, and `redis-benchmark`.

If a utility behaves like an internal service or versioned helper, the safest first step is usually to run `--help` or to inspect it only under a support procedure.

## Quick Cheat Sheet

| Command family | Use it for |
| --- | --- |
| `rladmin cluster` | Create, join, and inspect cluster-wide settings |
| `rladmin node` | Node status, maintenance, and removal |
| `rladmin recover` | Recovery-mode workflows for databases |
| `rladmin restart` | Restart database processes |
| `rladmin verify` | Cluster balance and rack-awareness checks |
| `rladmin bind` | Endpoint binding and proxy placement |
| `rladmin migrate` | Move shards, endpoints, or all shard members |
| `redis-cli` | Client connectivity and command verification |
| `redis-benchmark` | Performance testing |
| `bdb-cli` / `shard-cli` | Database-object and shard-level troubleshooting |

## Happy Path Workflow

When you are working on a healthy Redis Enterprise cluster, a typical operator flow looks like this:

1. Run `rladmin status` to confirm the cluster is healthy.
2. Run `rladmin status databases` to find the database ID and endpoint.
3. Run `rladmin info db <db-id>` to inspect the database settings.
4. Use `redis-cli -h <db-endpoint> -p <db-port> PING` to confirm client connectivity.
5. If you need shard-level detail, run `rladmin status shards db <db-id>` and then `shard-cli --master bdb:<id> INFO replication`.
6. If you are planning a move or maintenance event, use `rladmin migrate`, `rladmin node maintenance_mode`, or `rladmin node remove` as appropriate.

## Core Administrative Tools

### `rladmin`

Use `rladmin` to inspect and manage the Redis Enterprise cluster.

How it works:

- connects to the local cluster management context on the node
- reads cluster, database object, shard, and node state from Redis Enterprise metadata
- applies administrative actions such as tuning or failover only after validation
- is the main day-to-day Command-Line Interface (CLI) tool for node, database, and shard operations

Common tasks:

- check cluster health with `rladmin status`
- inspect database and shard placement
- tune database and cluster settings
- trigger controlled failover with `rladmin failover`
- inspect tunable settings with `rladmin info`

Examples:

```bash
rladmin status
rladmin status databases
rladmin info db <db-name-or-id>
rladmin tune db <db-name-or-id> slave_ha enabled
rladmin failover db <db-name-or-id> shard <shard-id>
```

#### Cluster Management Examples

`rladmin cluster` is used for cluster-level actions such as creating a cluster, joining a node to an existing cluster, or checking the current cluster master.

Examples:

```bash
# Create a new cluster on the current node
rladmin cluster create lab.cluster.local admin@example.com 'StrongPassword123'

# Join this node to an existing cluster
rladmin cluster join lab.cluster.local admin@example.com 'StrongPassword123' addr 192.168.123.12

# Show the current cluster master
rladmin cluster master
```

What to look for:

- `cluster create` is used on the first node when forming a new cluster
- `cluster join` is used on additional nodes that are joining the existing cluster
- `cluster master` shows which node currently owns the cluster master role

#### Cluster Configuration Examples

`rladmin cluster config` changes cluster-wide settings such as UI ports, redirect handling, and TLS policy.

Examples:

```bash
# Show or set the management UI port
rladmin cluster config cm_port 8443

# Enable internal redirect handling
rladmin cluster config handle_redirects enabled

# Set a reserved port range to avoid for database endpoints
rladmin cluster config reserved_ports 12000 12005
```

What to look for:

- use `cluster config` when you need to adjust a cluster-wide policy or port
- confirm the change with `rladmin info cluster` after updating settings

#### Node Management Examples

`rladmin node` is used for node-level operations such as status checks, maintenance mode, and removal from the cluster.

Examples:

```bash
# Show the status of a node
rladmin node 1 status

# Put a node into maintenance mode
rladmin node 1 maintenance_mode on

# Take a node out of maintenance mode
rladmin node 1 maintenance_mode off

# Remove a node from the cluster
rladmin node 4 remove
```

What to look for:

- `node status` shows whether the node is healthy and available
- `maintenance_mode on` migrates workloads away before maintenance work
- `maintenance_mode off` brings the node back after maintenance
- `node remove` removes the node from cluster membership after workloads have been evacuated

#### Recovery Examples

`rladmin recover` is used when you want to bring databases back into recovery mode or list what is available to recover.

Examples:

```bash
# Show recoverable databases
rladmin recover list

# Recover a specific database
rladmin recover db db:2

# Recover all databases in configuration-only mode
rladmin recover all only_configuration
```

What to look for:

- `recover list` helps you confirm what the platform can recover
- `only_configuration` restores metadata without restoring data
- use recovery carefully in a lab or support scenario because it changes database state

#### Restart Examples

`rladmin restart` is used to restart the Redis software processes for a database.

Examples:

```bash
# Restart a specific database
rladmin restart db db:2

# Restart while preserving roles
rladmin restart db db:2 preserve_roles

# Restart and discard data when the procedure explicitly allows it
rladmin restart db db:2 discard_data
```

What to look for:

- use `preserve_roles` when you want master and slave roles to remain aligned after the restart
- use `discard_data` only when the workflow explicitly permits data loss

#### Verification Examples

`rladmin verify` produces cluster verification reports that help validate balance and rack-awareness settings.

Examples:

```bash
# Check shard balance
rladmin verify balance

# Check shard balance for a specific node
rladmin verify balance node 1

# Check rack awareness
rladmin verify rack_aware
```

What to look for:

- `verify balance` helps you determine whether shards are evenly distributed
- `verify rack_aware` checks whether rack placement rules are satisfied

#### Information And Status Examples

`rladmin info` and `rladmin status` are the first commands to use when you need to inspect the current state before making a change.

Examples:

```bash
# Inspect cluster-wide settings
rladmin info cluster

# Inspect one database
rladmin info db db:2

# Show all databases
rladmin status databases

# Show endpoint details
rladmin status endpoints db db:2

# Show shard placement for a database
rladmin status shards db db:2
```

What to look for:

- `info cluster` shows cluster-level configuration values
- `info db` shows database settings such as `slave_ha`, memory, and placement
- `status databases` is the quickest way to confirm whether a database is active
- `status endpoints` and `status shards` help you find endpoint and shard IDs before you run `bdb-cli` or `shard-cli`

#### Endpoint Binding Examples

`rladmin bind` changes which proxies or policy an endpoint uses.

Examples:

```bash
# Bind an endpoint to specific nodes
rladmin bind db db:2 endpoint 1 include 1 2

# Exclude a node from an endpoint binding
rladmin bind db db:2 endpoint 1 exclude 4

# Apply a binding policy
rladmin bind db db:2 endpoint 1 policy all-master-shards
```

What to look for:

- use endpoint binding when you need to control proxy placement or endpoint routing
- check the database and endpoint IDs with `rladmin status endpoints` before changing bindings

### `redis-cli`

Use `redis-cli` to connect to a database endpoint and verify client access.

How it works:

- opens a client connection to the host and port you specify
- sends Redis protocol commands directly to the database endpoint
- can run interactively or execute a single command from the shell
- supports Transport Layer Security (TLS), Access Control List (ACL) authentication, cluster redirects, and JSON output in newer builds

Common tasks:

- test `PING`
- read and write sample data
- inspect selected server info
- confirm client authentication or TLS behavior

Examples:

```bash
redis-cli -h <db-endpoint> -p <db-port> PING
redis-cli -h <db-endpoint> -p <db-port> INFO replication
redis-cli --tls -h <db-endpoint> -p <db-port> PING
```

Important:

- `redis-cli` with no host or port defaults to `127.0.0.1:6379`
- that default is often not the Redis Enterprise database endpoint

### `redis-benchmark`

Use `redis-benchmark` to generate simple performance load against a Redis endpoint.

How it works:

- creates many client connections to the target endpoint
- sends a chosen mix of commands at a chosen request volume
- reports throughput and latency so you can compare settings before and after a change
- can run in cluster mode when the database or deployment requires it

Common tasks:

- quick latency and throughput checks
- comparing configuration changes
- validating a lab environment before and after tuning

Example:

```bash
redis-benchmark -h <db-endpoint> -p <db-port>
redis-benchmark -h <db-endpoint> -p <db-port> -t set,get -n 100000 -c 20
```

### `rladmin migrate`

Use `rladmin migrate` when you need to move shards, endpoints, or all shard members to a different node.

How it works:

- can move a specific shard or a set of shards to another node
- can move all slave shards or all master shards for a database
- supports endpoint migration and slot migration in advanced cases
- is typically used during maintenance, rebalancing, or node evacuation

Examples:

```bash
# Move a specific shard to a target node
rladmin migrate db db:2 shard 1 target_node 3 commit

# Move all slave shards of a database to a target node
rladmin migrate db db:2 all_slave_shards target_node 3 commit

# Move all master shards of a database to a target node
rladmin migrate db db:2 all_master_shards target_node 3 commit

# Move every shard from one node to another
rladmin migrate node 1 all_shards target_node 3 commit

# Dry-run endpoint migration for a database
rladmin migrate db db:2 endpoint_to_shards
```

Important:

- omit `commit` to do a dry run
- use `commit` only when you are ready to perform the move

## Common Error Patterns

### `BDB not found in CCS`

This usually means the `bdb:<id>` value is wrong or the database has a different ID than the one you used.

What to do:

- run `rladmin status databases`
- copy the `db:<id>` value for the database you want
- use that ID in `bdb-cli` or `shard-cli` as `bdb:<id>`

### `getcwd: cannot access parent directories`

This means your current directory was deleted or is not accessible.

What to do:

```bash
cd ~
```

Then rerun the command from a valid directory.

### `Could not connect to Redis at 127.0.0.1:6379`

This usually means `redis-cli` was run without a database endpoint.

What to do:

- use `rladmin status databases` to find the endpoint
- pass `-h <db-endpoint> -p <db-port>` explicitly

## Cluster And Database Utilities

These tools are useful when you need deeper platform visibility or when working with support-oriented workflows.

For the internal service-oriented tools in this section, the code examples are for discovery and support-context use, not day-to-day manual operation.

### `bdb-cli`

Utility for interacting with a database object inside the Redis Enterprise platform. It is primarily useful for advanced administrative workflows.

How it works:

- attaches to a specific database object context
- forwards Redis commands to the selected database or proxy path
- is useful when you need to test against a database object from the platform side rather than by endpoint alone

Example:

```bash
bdb-cli bdb:1 PING
```

Tip:

- use `rladmin status databases` first to find the correct `bdb:<id>` value
- the database ID shown by `rladmin` is the one you pass to `bdb-cli`

### `shard-cli`

Utility for shard-level inspection or control in advanced troubleshooting scenarios.

How it works:

- targets a specific shard or all shards belonging to a database object
- can narrow execution to master shards or slave shards
- is useful when you need to inspect shard behavior during migration or troubleshooting

Example:

```bash
shard-cli --master bdb:1 INFO replication
```

Tip:

- use `rladmin status databases` or `rladmin status shards db <db-name-or-id>` to find the correct `bdb:<id>` and shard ID
- `shard-cli` needs the database object ID, not the database name alone

### `crdb-cli`

Utility related to Active-Active database operations.

How it works:

- connects to the cluster API using the supplied URL and credentials
- exposes management and task commands for Active-Active workflows
- is mainly used for Active-Active administration and task inspection

Example:

```bash
crdb-cli --cluster-url https://ca01:8443 --cluster-username <user> --cluster-password <password> task --help
```

### `ccs-cli`

Utility used for Cluster Configuration Store related administrative operations.

How it works:

- inspects or manages cluster configuration state
- is primarily useful in support and internal admin workflows
- should be treated as an advanced tool rather than a routine day-to-day command

Example:

```bash
ccs-cli --help
```

### `cluster_api`

Command-line interface related to the Redis Enterprise Cluster API and support workflows.

How it works:

- runs the cluster API service used by Redis Enterprise
- is normally managed by the platform and not invoked directly during routine administration
- if you need to inspect it, do so through service status or support-directed workflows

Example:

```bash
cluster_api --help
```

In normal operations, prefer the Cluster Manager UI, `rladmin`, or the REST API instead of invoking `cluster_api` directly.

## Internal Platform Components

`db_controller`, `node_mgr`, `shard_mgr`, `dmc_mgr`, `dmcproxy`, and `dmc_exec` are internal platform components that manage databases, nodes, shards, and proxy behavior. They are normally not run directly in day-to-day administration, but it is useful to recognize the names when reading logs or debugging a service issue.

How they work:

- they are started and supervised by the Redis Enterprise platform
- they implement the control path, database placement, and proxying behavior behind `rladmin` and the UI
- operators normally inspect them through logs, status reports, and support packages rather than running them manually

## Monitoring And Exporters

### `redis_exporter`

Exports Redis metrics for monitoring systems.

How it works:

- collects Redis service metrics and exposes them for scraping
- is typically paired with Prometheus-style monitoring
- helps you track latency, memory, connections, and command rates over time

Use it when you want Redis-level metrics in a monitoring stack.

Example:

```bash
redis_exporter --help
```

### `cluster_exporter`

Exports cluster-level metrics.

How it works:

- exposes Redis Enterprise cluster metrics
- is useful for monitoring cluster health, node state, and database placement trends
- usually feeds dashboards and alerting systems

Use it when you want Redis Enterprise cluster state in a dashboard or alerting tool.

Example:

```bash
cluster_exporter --help
```

### `node_exporter`

Exports host-level metrics for node monitoring.

How it works:

- exposes CPU, memory, disk, network, and process metrics from the host
- helps correlate Redis Enterprise behavior with the underlying node health
- is commonly used in infrastructure monitoring stacks

Use it when you need host-level capacity and resource visibility.

Example:

```bash
node_exporter --help
```

### `process-exporter`

Exports process-level metrics for selected services.

How it works:

- tracks process-level CPU and memory usage for selected services
- is useful when you want to see whether a specific Redis Enterprise component is the hotspot

Use it when you need per-process visibility for a Redis Enterprise component.

Example:

```bash
process-exporter --help
```

### `statsd_exporter`

Receives statsd-style metrics and exposes them for scraping.

How it works:

- receives StatsD-formatted metrics from applications or platform components
- converts them into a scrapeable metric stream for monitoring backends

Use it when a service emits StatsD metrics that you want to forward into a monitoring system.

Example:

```bash
statsd_exporter --help
```

### `victoria-metrics-prod`

Metrics storage component included in the platform package.

How it works:

- stores time-series metrics for the platform
- is part of the internal monitoring stack used by the appliance
- is generally managed by the platform, not by day-to-day operators

Use it as the internal metrics store behind the platform monitoring stack.

Example:

```bash
victoria-metrics-prod --help
```

## Benchmarking And Data Conversion

### `memtier_benchmark`

A benchmarking tool commonly used for Redis workload testing.

Example:

```bash
memtier_benchmark --help
```

### `rdb-cli`

Utility for working with Redis Database (RDB) dump files in support and migration workflows.

How it works:

- reads an RDB file from disk
- converts it into a more convenient output format such as JSON, RESP, or Redis commands
- is useful when you need to inspect backup content or transform a dump for another system

Example:

```bash
rdb-cli /path/to/dump.rdb json
```

### `rdb-converter-*`

Versioned Redis Database (RDB) conversion helpers. Use the version that matches the source or target data format you are handling.

How it works:

- converts between RDB formats across Redis versions
- helps when you are moving backups or comparing data files from different releases

Example:

```bash
rdb-converter-8.6 /path/to/dump.rdb
```

## Service And Support Utilities

### `rlcheck`

Runs environment and installation checks.

How it works:

- checks host settings, bootstrap status, services, ports, and related installation conditions
- can be told to retry or suppress specific checks
- is useful after install or during validation of a node before joining or recovery

Example:

```bash
rlcheck --retry 2 --continue-on-error
```

### `rlutil`

General-purpose utility used by the Redis Software platform.

How it works:

- exposes support-oriented actions for database objects, shards, modules, and cluster maintenance
- is useful when a procedure calls for actions that are lower-level than `rladmin`
- command names are organized as subcommands

Example:

```bash
rlutil help
rlutil pause_bdb bdb:1
```

### `rl_rdbloader`

Used in RDB loading or restore-related workflows.

How it works:

- loads an RDB into a supported Redis Enterprise workflow
- is normally used during support, restore, or migration operations

Example:

```bash
rl_rdbloader --help
```

### `rl_uninstall.sh`

Uninstalls Redis Enterprise from the node.

Example:

```bash
cd /opt/redislabs/bin
sudo ./rl_uninstall.sh
```

### `debuginfo`

Creates support information for troubleshooting.

How it works:

- collects logs and internal state for support analysis
- may require platform permissions or a support-directed context
- is often accessed through `rladmin cluster debug_info` rather than by hand during routine administration

Example:

```bash
rladmin cluster debug_info path /tmp/redislabs-support
```

### `shlog`

Collects or formats shell/log output used by internal workflows.

Example:

```bash
shlog --help
```

## Internal Platform Processes

The directory also includes service wrappers and daemons such as `redis-server`, `redisctl`, `supervisord`, `cnm_ctl`, `start_redis_service`, `master_aggregator`, `heartbeatd`, `call_home_agent`, and `feature_flags_service`.

These are part of the platform runtime. Administrators usually interact with them indirectly through the UI, `rladmin`, the service manager, or the installation and support tools.

If you need a first look at one of these binaries, treat it as platform internal and inspect it indirectly through `systemctl status rlec_supervisor`, `rladmin status`, or the relevant support tool rather than trying to operate it manually.

## Practical Rules

- Use `rladmin` for cluster and database administration.
- Use `redis-cli` for database connectivity tests and application-style checks.
- Use `redis-benchmark` or `memtier_benchmark` for performance testing.
- Use `rlcheck` and `debuginfo` when validating or troubleshooting the installation.
- Avoid starting or stopping internal platform binaries manually unless a support procedure explicitly instructs you to do so.

## Quick Reference

| Utility | Primary use |
| --- | --- |
| `rladmin` | Cluster and database administration |
| `redis-cli` | Connect to a database endpoint |
| `redis-benchmark` | Basic performance testing |
| `memtier_benchmark` | External workload generation |
| `rlcheck` | Installation and environment checks |
| `debuginfo` | Support package generation |
| `rl_uninstall.sh` | Remove Redis Enterprise from a node |

## Appendix: Remaining Binaries by Category

This appendix lists additional binaries under `/opt/redislabs/bin` that are part of the platform install but are not usually required for day-to-day operator workflows.

### Redis Server and Redis Toolchain

- `redis-server`
- `redis-server-6.2`
- `redis-server-6.2-big`
- `redis-server-6.2-crdt`
- `redis-server-7.2`
- `redis-server-7.2-big`
- `redis-server-7.2-crdt`
- `redis-server-7.4`
- `redis-server-7.4-big`
- `redis-server-7.4-big2`
- `redis-server-7.4-crdt`
- `redis-server-8.0`
- `redis-server-8.0-crdt`
- `redis-server-8.2`
- `redis-server-8.2-big2`
- `redis-server-8.2-crdt`
- `redis-server-8.4`
- `redis-server-8.4-big2`
- `redis-server-8.4-crdt`
- `redis-server-8.6`
- `redis-server-8.6-big2`
- `redis-server-8.6-crdt`
- `redis-server-99.99-crdt`
- `redis-cli-*`
- `redis-benchmark-*`
- `redis-check-aof-*`
- `redis-check-rdb-*`
- `redis_ctl`
- `redisctl`

### Platform Services and Wrappers

- `authentication_service`
- `call_home_agent`
- `configs_templater.sh`
- `corepack.sh`
- `db_controller`
- `dmc_exec`
- `dmc_mgr`
- `dmcproxy`
- `envoy`
- `envoy_control_plane`
- `feature_flags_service`
- `heartbeatd`
- `heartbeatd_gw`
- `install_functions`
- `local_exporter`
- `master_aggregator`
- `node22`
- `node_aggregator`
- `pdns_backend`
- `pdns_control`
- `rdb-cli-2.2.0`
- `rdb-converter-6.2`
- `rdb-converter-7.2`
- `rdb-converter-7.4`
- `rdb-converter-8.0`
- `rdb-converter-8.2`
- `rdb-converter-8.4`
- `rdb-converter-8.6`
- `rl_sched_job_runner`
- `rl_syncer`
- `service-cli`
- `sentinel_service`
- `shard_mgr`
- `start_redis_service`
- `supervisord`
- `supervisorctl`
- `supervisorctl.tmpl`
- `supervisord.tmpl`
- `syncer_monitor`
- `wrap_call_home_agent.sh`
- `wrap_ccs.sh`
- `wrap_exporter.sh`
- `wrap_feature_flags_service.sh`
- `wrap_node_exporter.sh`
- `wrap_pdns_server.sh`
- `wrap_process_exporter.sh`
- `wrap_statsd_exporter.sh`

### Monitoring and Metrics

- `cluster_exporter`
- `node_exporter`
- `process-exporter`
- `statsd_exporter`
- `victoria-metrics-prod`

### Support and Maintenance

- `ccs-cli`
- `cluster_api`
- `consistency_checker`
- `crdb-cli`
- `debuginfo`
- `rl_rdbloader`
- `rl_uninstall.sh`
- `rlcheck`
- `rlutil`
- `run_with_ulimit`
- `shlog`

### Notes

- Some names are versioned or repeated with suffixes because the package includes multiple Redis releases or compatibility variants.
- Most operators should continue to focus on `rladmin`, `redis-cli`, `redis-benchmark`, `rlcheck`, `rlutil`, and the support tools documented above.

## Summary

The `/opt/redislabs/bin` directory contains the tools you need to operate Redis Enterprise safely and the internal processes that make the platform work. For day-to-day administration, focus on `rladmin`, `redis-cli`, and the support tools; treat the rest as platform internals unless a procedure tells you otherwise.
## `rladmin tune` Quick Guide

`rladmin tune` changes live behavior. Use it to adjust policy and operating limits, not to resize the database itself.

| Area | Use it for | Example | Not for |
|---|---|---|---|
| `tune cluster` | Cluster-wide policy and defaults | `rladmin tune cluster failure_detection_sensitivity high` | Database memory or shard count |
| `tune db` | One database's runtime behavior | `rladmin tune db db:3 slave_ha enabled` | Resizing the database |
| `tune node` | Node capacity limits and host behavior | `rladmin tune node 3 max_redis_servers 120` | Moving traffic between databases |
| `tune proxy` | Proxy concurrency and scaling behavior | `rladmin tune proxy all max_threads 24` | Changing database size |

Use `rladmin tune` when you need to:

- change a live cluster policy
- adjust one database without touching the rest
- shape node limits
- tune proxy concurrency

Do not use `rladmin tune` when you need to:

- change the database memory limit
- change the shard count directly in place
- create or delete a database

After tuning, verify with the matching `rladmin info` command:

```text
rladmin info cluster
rladmin info db <db-name-or-id>
rladmin info node <node-id>
rladmin info proxy <proxy-id>
```

## Proxy Inspection

Use these commands when you want to see how Redis Enterprise proxies are placed and configured.

### Basic Commands

```text
rladmin info proxy all
rladmin info proxy <proxy-id>
rladmin status endpoints
```

### What to Look For

- which proxy objects exist in the cluster
- whether the proxy configuration matches the expected database traffic path
- which endpoints are using the proxy policy you expect
- which node is hosting the endpoint that clients use

### Client-Side Check

After reviewing the proxy, validate the data path from the client side:

```text
redis-cli -h <db-endpoint> -p <db-port> PING
redis-cli -h <db-endpoint> -p <db-port> INFO server
```

Practical note:

- clients connect to the database endpoint, not directly to the proxy process
- the proxy routes requests to the correct shard internally
- if you need to inspect a proxy in detail, use `rladmin info proxy <proxy-id>` rather than `rladmin status proxies`

## Endpoint Versus Proxy

In Redis Enterprise, the endpoint is the client-facing address and port for a database. The proxy is the internal routing layer that sits behind that endpoint.

Simple flow:

```text
Client -> Database Endpoint -> Proxy -> Shard
```

What each piece means:

- endpoint
  - what the application connects to
  - the public service entry point for the database
- proxy
  - the internal Redis Enterprise routing layer
  - forwards client requests to the correct shard

Operationally:

- if the endpoint is down, the client cannot connect
- if the proxy is unhealthy or misconfigured, traffic may not reach the correct shard
- when troubleshooting client access, check both the endpoint state and the proxy path
## `rladmin tune` Quick Guide

`rladmin tune` changes live behavior. Use it to adjust policy and operating limits, not to resize the database itself.

| Area | Use it for | Example | Not for |
|---|---|---|---|
| `tune cluster` | Cluster-wide policy and defaults | `rladmin tune cluster failure_detection_sensitivity high` | Database memory or shard count |
| `tune db` | One database's runtime behavior | `rladmin tune db db:3 slave_ha enabled` | Resizing the database |
| `tune node` | Node capacity limits and host behavior | `rladmin tune node 3 max_redis_servers 120` | Moving traffic between databases |
| `tune proxy` | Proxy concurrency and scaling behavior | `rladmin tune proxy all max_threads 24` | Changing database size |

Use `rladmin tune` when you need to:

- change a live cluster policy
- adjust one database without touching the rest
- shape node limits
- tune proxy concurrency

Do not use `rladmin tune` when you need to:

- change the database memory limit
- change the shard count directly in place
- create or delete a database

After tuning, verify with the matching `rladmin info` command:

```text
rladmin info cluster
rladmin info db <db-name-or-id>
rladmin info node <node-id>
rladmin info proxy <proxy-id>
```
