# Chapter 3 Lab: Understanding the Redis Architecture


## Redis Software 4-Node Cluster Extension

This extension is for Redis Software / Redis Enterprise style deployments. It covers the full four-node cluster-and-database workflow using the Cluster Manager UI.

### Objective

Create a Redis Software cluster with 4 nodes and 2 shards with 2 replicas, then create a database on that cluster and verify it with `rladmin` and `redis-cli`.

Target layout:

- `ca01` - node 1
- `ca02` - node 2
- `ca03` - node 3
- `ca04` - node 4

Planned topology:

- 2 primary shards
- 2 replica shards

A Redis database is the application-facing data service that clients connect to. In Redis Software, the cluster provides the management and node infrastructure, while the database is the actual endpoint that stores data, serves reads and writes, and is placed across shards and replicas for availability and scale.

Practical note:

- create the database in the Cluster Manager UI or through the REST API
- use `rladmin` after the database exists for tasks such as `status`, `info`, `tune`, `placement`, `failover`, and `restart`

### Prerequisites

- Environment:
  - CentOS 8 nodes named `ca01`, `ca02`, `ca03`, and `ca04`
  - SSH or passwordless `sudo` access on each node
  - A browser that can reach `https://ca01:8443`
- Network:
  - Correct DNS or `/etc/hosts` resolution between nodes
  - Network access between nodes on the required Redis Software ports
- Software:
  - Redis Software installation package for the target platform
  - The same Redis Software version and installation file locations on all nodes
- Host settings:
  - `umask` set to `0022` during installation
  - Linux swap disabled on all nodes

Note: the Redis Software trial period starts when the cluster is created on the first node and lasts 30 days.


### Step 1: Prepare Each Node

Before you run the Ansible install playbook, make sure each VM is ready for the Redis Software installer:

- `ca01`, `ca02`, `ca03`, and `ca04` are powered on and reachable from the control machine
- each host resolves by name or `/etc/hosts`
- the VMs have enough CPU, memory, and disk for the Redis Software build used in the lab
- you can reach the install artifacts and the Ansible inventory from the control machine
- no other Redis Software deployment is already using the same hostnames or file locations

The Ansible playbook handles the install-time checks and configuration such as swap handling, environment setup, and service startup.

Practical note:

- if a VM is undersized, document it before installation and resize it if the lab requires a full functional cluster

### Step 2: Install the Redis Software Package on Each Node

We are going to use to ansible to install and uninstall the software. 

On the host machine run the uninstall playbook

```bash
cd ~/redisdocs
ansible-playbook -i examples/ansible/inventory.ini examples/ansible/uninstall_redis_software.yml
```

On the host machine run the install playbook

```bash
cd ~/redisdocs
ansible-playbook -i examples/ansible/inventory.ini examples/ansible/install_redis_software.yml
```


### Step 3: Verify the Installation

After install, check the expected Redis Software paths:

```bash
ls -ld /opt/redislabs /etc/opt/redislabs /var/opt/redislabs
/opt/redislabs/bin/redis-cli --version
/opt/redislabs/bin/rladmin --help
```

- `redis-cli` and `rladmin` should be available under `/opt/redislabs/bin`
- the `rladmin` binary should execute successfully
- once the Ansible playbook has completed, `redis-cli` and `rladmin` should work through `/usr/local/bin` without `sudo`
- if you want to test the vendor path directly, use:
  ```bash
  /opt/redislabs/bin/redis-cli --version
  /opt/redislabs/bin/rladmin --help
  ```

### Step 4: Open the Required Ports

Allow the management UI and node communication ports required by the product and your deployment layout.

For a classroom lab, at minimum confirm that:

- the management UI port `8443` is reachable from the admin workstation
- the node communication ports required by Redis Software are open between cluster members

If firewalld is enabled, open the needed ports according to your cluster design and the official Redis Software networking guidance.

### Step 5: Create the Initial Cluster

On `ca01`, open the Cluster Manager UI:

```text
https://ca01:8443
```

Or, if you are on the node itself:

```text
https://localhost:8443
```

Then:

1. Select `Create new cluster`.
2. Enter the cluster admin email and password.
3. Enter the cluster license key if you have one, or continue with the trial license.
4. Set the cluster FQDN (e.g. redislab.local).
5. Configure the storage paths if your deployment requires custom paths.
6. Create the cluster.

The first node becomes the initial cluster node.

### Step 6: Join the Remaining Nodes

Use the Cluster Manager UI on the initial node to add `ca02`, `ca03`, and `ca04` to the cluster.

Before joining each node, confirm:

- the node is reachable over the network
- the Redis Software package is installed
- the node uses the same install layout as the first node
- the node has swap disabled
- the node uses `umask 0022` during install

After joining all nodes:

- confirm the cluster reports all four nodes
- confirm the node list is healthy
- confirm the cluster is ready for database creation

If you prefer to use the CLI for the node-join step, run the join command on the seed node and pass the new node address explicitly:

Run these commands on the from the base machine.
```sh
ssh aio@ca01 rladmin cluster create name redis.example.com username admin@example.com password password123 addr 192.168.123.11 external_addr 192.168.123.11
ssh aio@ca02 rladmin cluster join nodes 192.168.123.11 username admin@example.com password password123 addr 192.168.123.12 external_addr 192.168.123.12
ssh aio@ca03 rladmin cluster join nodes 192.168.123.11 username admin@example.com password password123 addr 192.168.123.13 external_addr 192.168.123.13
ssh aio@ca04 rladmin cluster join nodes 192.168.123.11 username admin@example.com password password123 addr 192.168.123.14 external_addr 192.168.123.14
```

You can now login to the clutser using any of the machine from using the following master UI https://ca01:8443
Username: admin@example.com
Password: password123

Check cluster status 

```sh
rladmin status
rladmin info cluster

# supervisor service (redis lab enterprise cluster = rlec)
sudo systemctl status rlec_supervisor.service
```

Check node heath
```sh
sudo /opt/redislabs/bin/rlcheck
```

https://redis.io/docs/latest/operate/rs/references/cli-utilities/rlcheck/


### Step 7: Create a 2-Shard, 2-Replica Database

After the cluster exists, create a database with:

- 2 shards
- 2 replicas

In the Cluster Manager UI:

1. Select `Create database`.
2. Give the database a name that reflects the lab, such as `labdb`.
3. Choose the database memory size.
4. Set shard count to `2`.
5. Set replica count to `1` so each shard has one replica.
6. Leave the default endpoint settings unless your lab instructions require a specific port or TLS setting.
7. Save the database.

This gives you the requested 2-primary / 2-replica topology.

Practical note:

- if the UI shows a database endpoint after creation, that is the address you will use with `redis-cli`
- wait for the database status to become healthy before testing with `PING`

### Step 8: Verify the Result

Use the Cluster Manager UI and command-line tools to confirm:

- the cluster has 4 nodes
- the database has 2 primaries and 2 replicas
- each shard has one replica
- the endpoint is reachable
- the database is healthy

Useful commands:

```bash
rladmin status
redis-cli -h <db-endpoint> -p <db-port> PING
```


### Redis Software Directory Structure

Redis Software installs its binaries, configuration, and runtime state in a small set of standard directories. If you know these paths, it becomes much easier to find the admin tools, inspect configuration, and troubleshoot the node.

```sh
/opt/redislabs/bin
/etc/opt/redislabs
/var/opt/redislabs
/usr/local/bin
```

What each path is for:

| Path | Purpose |
|---|---|
| `/opt/redislabs/bin` | Main Redis Enterprise binaries and admin utilities such as `rladmin`, `redis-cli`, support tools, and platform helpers |
| `/etc/opt/redislabs` | Configuration files and cluster settings used by the platform |
| `/var/opt/redislabs` | Runtime state, logs, database data, and support artifacts created by the platform |
| `/usr/local/bin` | Convenience symlinks or shims created by the install playbook so common tools work without typing the full vendor path |
| `/etc/opt/redislabs/redislabs_env_config.sh` | path for various directories. (do not change them) |
| `/opt/redislabs/config/supervisord.conf` | path of supervisor configurations | 
Practical notes:

- use `/opt/redislabs/bin/rladmin` if the command is not yet on your path
- use `/opt/redislabs/bin/redis-cli` if the convenience link has not been created yet
- the exact subdirectories under `/var/opt/redislabs` can vary by version and deployment state
- the Redis Enterprise uninstaller and support tools also live under `/opt/redislabs/bin`

When you are looking for a file:

- start in `/opt/redislabs/bin` for executables
- start in `/etc/opt/redislabs` for configuration
- start in `/var/opt/redislabs` for runtime data, logs, and platform-generated artifacts

### Redis Software Services

Redis Software runs as a managed platform service plus supporting internal processes. The main systemd unit you usually check first is `rlec_supervisor`.

Common service and process names:

| Name | What it represents |
|---|---|
| `rlec_supervisor` | Main Redis Enterprise platform service managed by `systemd` |
| `redislabs` | Platform package and path name used by the installation tree and internal binaries, not the service unit name on this build |
| `cluster manager UI` | Browser-based management interface exposed on port `8443` |
| `rladmin` | Command-line management interface for inspecting and controlling the cluster |

Node details in the Cluster Manager UI also show a **Services** list. That list is the set of Redis Enterprise processes currently running on that node. It is not your application data; it is the platform plumbing that keeps the cluster healthy, searchable, and manageable.

Typical node services you may see:


The node services also map to log files under `/var/opt/redislabs/log`. The exact filenames can vary slightly by version, but this is the practical mapping you can use when troubleshooting:

| Service | Log files on `ca01` | What to look for |
|---|---|---|
| `ccs` | `ccs-redis.log`, `ccs_stdout.log`, `ccs_stderr.log` | Cluster metadata and internal store issues |
| `cluster_api` | `cluster_api.log`, `cluster_api_stdout.log` | UI/API request handling and cluster API errors |
| `cm_server` | `cm_server.log`, `cm_server_stdout.log`, `cm_server_stderr.log` | Cluster management actions and control-plane issues |
| `cluster_wd` | `cluster_wd.log`, `cluster_wd_stdout.log`, `cluster_wd_stderr.log`, `cluster_wd.log.long_retention` | Cluster-wide watchdog events, node loss, failover decisions |
| `node_wd` | `node_health.log`, `node_maintenance.log` | Node health and maintenance transitions |
| `alert_mgr` | `alert_mgr.log`, `alert_mgr_stdout.log`, `alert_mgr_stderr.log` | Alerts, warnings, and notification-related events |
| `stats_archiver` | `stats_archiver.log` | Metrics archiving and stats retention |
| `call_home_agent` | `call_home_agent_stdout.log` | Telemetry or usage-reporting activity |
| `ldap_agent_mgr` | `ldap_agent_mgr.log`, `ldap_agent_mgr_stdout.log`, `ldap_agent_mgr_stderr.log` | LDAP integration setup and authentication troubleshooting |
| `feature_flags_service` | `feature_flags_service.log`, `feature_flags_service_stdout.log` | Feature-flag state and service startup issues |
| `authentication_service` | `authentication_service.log`, `authentication_service_stdout.log` | Internal authentication flow and token-related errors |
| `crdb_controller` | `crdb_controller.log` | Active-Active CRDB control events |
| `crdb_coordinator` | `crdb_coordinator.log`, `crdb_coordinator-access.log`, `crdb_coordinator-error.log`, `crdb_coordinator_stdout.log`, `crdb_coordinator_stderr.log` | Active-Active coordination, request handling, and errors |
| `crdb_worker` | `crdb_worker.log`, `crdb_worker_stderr.log` | Active-Active background work (Conflict-Free Replicated Database = CRDB) |
| `db_controller` | `db_controller.log`, `db_controller_stdout.log` | Database lifecycle and placement control |
| `dmc_mgr` | `dmc_mgr.log`, `dmc_mgr_stdout.log` | Database management controller activity |
| `dmcproxy` | `dmcproxy.log`, `dmcproxy_stdout.log`, `dmcproxy_stderr.log` | Database-management proxy traffic and control messages |
| `envoy` | `envoy.log`, `envoy_access.log`, `envoy_stdout.log`, `envoy_stderr.log` | Client routing, proxy forwarding, and access logs |
| `envoy_control_plane` | `envoy_control_plane.log`, `envoy_control_plane_stdout.log`, `envoy_control_plane_stderr.log` | Proxy configuration and control-plane updates |
| `heartbeatd` | `heartbeatd.log`, `heartbeatd_stdout.log`, `heartbeatd_stderr.log` | Heartbeat and health signaling |
| `heartbeatd_gw` | `heartbeatd_gw.log`, `heartbeatd_gw_stdout.log` | Heartbeat gateway activity |
| `node_aggregator` | `node_aggregator.log`, `node_aggregator_stdout.log` | Node metric aggregation |
| `node_mgr` | `node_mgr.log`, `node_mgr_stdout.log` | Node lifecycle and orchestration |
| `dns_backend` | `dns_backend.log` | Internal DNS/backend behavior |
| `redis_mgr` | `redis_mgr.log` | Redis instance lifecycle and shard management |
| `resource_mgr` | `resource_mgr.log` | Resource allocation and accounting |
| `rl_info_provider` | `rl_info_provider.log`, `rl_info_provider_stdout.log`, `rl_info_provider_stderr.log` | Platform inventory and node info |
| `local_exporter` | `local_exporter.log` | Node-local metric export |
| `cluster_exporter` | `cluster_exporter.log` | Cluster-wide metric export |
| `master_aggregator` | `master_aggregator.log` | Aggregated metrics from nodes |
| `metrics_exporter` | `metrics_exporter.log`, `metrics_exporter_stdout.log`, `metrics_exporter_stderr.log` | Prometheus-style metrics export |
| `node_exporter` | `node_exporter.log` | Host metrics for monitoring |
| `process-exporter` | `process_exporter.log` | Per-process metrics for monitoring |
| `redis_exporter` | `redis_exporter.log` | Redis metrics for monitoring |
| `statsd_exporter` | `statsd_exporter.log` | StatsD ingestion and export |
| `mdns_server` | `mdns_server.log`, `mdns_server_stdout.log`, `mdns_server_stderr.log` | Multicast DNS discovery issues |
| `pdns_server` | `pdns_server_stdout.log`, `pdns_server_stderr.log` | DNS helper/service issues |
| `sentinel_service` | `sentinel_service.log` | Internal sentinel-style coordination and health checks|

Practical notes:

- the exact list can vary by Redis version and enabled features
- not every node runs every service all the time
- if the UI shows `STOPPED` or `RESTARTING` for a core service, check node health before changing anything else
- `ccs` and `cm_server` are especially important because they affect cluster management and metadata
- most service logs live in `/var/opt/redislabs/log`
- when you are unsure where to start, check the service-specific log file first and then move to the broader `*_stdout.log` or `*_stderr.log` files

What is usually normal:

- `RUNNING` for the core platform services on a healthy node
- some optional services being absent or idle if the feature is not enabled

What deserves attention:

- `STOPPED` on `ccs`, `cm_server`, or another core management service
- repeated `RESTARTING` for a service that should stay up
- a mismatch between the Services panel and `rladmin status` or the UI health view
- a node that shows healthy services but cannot serve databases or accept management actions

Practical checks:

```sh
systemctl status rlec_supervisor
rladmin status
```

What to look for:

- `rlec_supervisor` should be active on a healthy node
- the Cluster Manager UI should be reachable on `8443`
- `rladmin status` should report the expected cluster and database state
- if a node is being uninstalled, `rlec_supervisor` should be stopped before removing the platform directories

Practical notes:

- use `systemctl` for service lifecycle control
- use `rladmin` for Redis Enterprise-aware validation
- if the UI is reachable but `rladmin` fails, check the service state first
- if you are uninstalling, stop the service before removing the platform directories

#### Service Lifecycle vs Admin CLI

Use `systemctl` when you want to control the Linux service itself, such as starting, stopping, or checking whether the Redis Enterprise platform is running on the node.

Use `rladmin` when you want to inspect or manage Redis Enterprise objects such as the cluster, nodes, databases, shards, or failover state.

In short:

- `systemctl` answers "is the platform running on this host?"
- `rladmin` answers "what is the Redis Enterprise cluster doing?"

#### Node Lifecycle Playbook

Use this playbook when you need to remove, replace, or recover a Redis Enterprise node.

| Situation | What to do | Why |
|---|---|---|
| Planned removal | Put the node in maintenance mode, migrate shards away, then remove the node | Preserves data and keeps the cluster topology clean |
| Planned replacement | Evacuate the old node, remove it, join the replacement node, then place shards as needed | Keeps the same cluster size and capacity model |
| Dead node with replicas | Let failover promote the surviving replica, join a replacement node, and rebalance if needed | Restores service without recovering from the dead node itself |
| Dead node without replicas | Join a replacement node and restore missing shards from backup or rebuild them | There is no live replica to promote |

Planned removal flow: You want to remove a node
```sh
rladmin status nodes
rladmin node <node-id> maintenance_mode on overwrite_snapshot

# All shards should be already migrate 
rladmin migrate node <node-id> all_shards target_node <other-node-id>
rladmin node <node-id> remove
```

Planned replacement flow: You want to replace a node with another node

```sh
rladmin node <old-node-id> maintenance_mode on
rladmin migrate node <old-node-id> all_shards target_node <other-node-id>
rladmin node <old-node-id> remove
rladmin cluster join nodes <seed-node-ip> username <admin-user> password <admin-password> addr <replacement-node-ip> accept_servers enabled
rladmin migrate node <other-node-id> all_shards target_node <replacement-node-id>
rladmin status
rladmin status databases
```

Dead-node recovery flow: Replace a node node

```sh
rladmin status
rladmin status databases
rladmin status shards
rladmin cluster join nodes <seed-node-ip> username <admin-user> password <admin-password> addr <replacement-node-ip> accept_servers enabled
rladmin migrate node <surviving-node-id> all_shards target_node <replacement-node-id>
redis-cli -h <db-endpoint> -p <db-port> PING
```

Rules of thumb:

- if the node is alive, drain it before removing or replacing it
- if the node is dead, rely on replicas or backups, not on evacuation
- always finish with `rladmin status` and a client `PING` to the database endpoint


Change primary node 
```sh
rladmin status nodes
rladmin cluster master set <node id, e.g 2>
```


### Database maintenance commands

Get database information
```sh
rladmin info db db:<db-id>
```


Migrate shard to a target node
```sh
rladmin migrate shard <shard-id> target_node <replacement-node-id>
```

Move all master shards

```sh
rladmin migrate db db:<id> all_master_shards target_node <node_id>

```

If you need to migrate one shard:

```sh
rladmin migrate shard <shard_id> target_node <node_id>
```

Restart the database
```sh
rladmin restart db db:<id> preserve_roles
```

Which problems restarting database solve?


  - Apply a database version upgrade
      - Redis Enterprise restarts the database during the upgrade process.
      - This is the normal path for version changes.
  - Recover or reinitialize database processes
      - If a database process is stuck or misbehaving, a restart can clear the runtime state and start the primary and replica instances again.
      - Redis documents rladmin restart db ... preserve_roles as the supported restart path.
  - Preserve shard roles while resetting the database process
      - preserve_roles tells Redis Enterprise to do an extra failover if needed so the shard layout stays balanced.
  - Rebuild from persistence after a restart
      - If persistence is enabled and replication is not, the database restarts and reloads data from the persistence files.
      - That is not a bug fix; it is expected behavior.


Upgrade the database version

```sh
rladmin upgrade db <database name | database ID> preserve_roles
```

To choose a specific Redis version:

```sh
rladmin upgrade db db:5 redis_version <version> preserve_roles
```

Find the version 
```sh 
redis-cli -h ca01 -p 12000 info server
```

## Redis Enterprise Cluster Setup Change Plan

Use this section when you need to plan a safe Redis Enterprise cluster change such as a node join, shard rebalance, or node removal. It is intentionally written as an operator checklist rather than a slot-management exercise.

### Objective

Plan a safe Redis Enterprise cluster setup or change procedure by using `rladmin` to inspect the current cluster, understand placement, and define the right action sequence.

### Prerequisites

- Access to the Cluster Manager UI or `rladmin`
- Current cluster topology information
- Current node list and database placement
- A clear decision about whether the change is a node join, shard rebalance, or node removal

### Setup

1. Collect the current cluster state.

   ```text
   rladmin status
   rladmin info cluster
   rladmin status databases
   rladmin status shards
   ```

2. Identify which nodes are available to host shards.
3. Record the current database placement.
4. Confirm the cluster is healthy before planning the change.

### Verification

Check the current Redis Enterprise state before you make changes:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
rladmin verify balance
rladmin verify rack_aware
```

### Diagnostics

If the topology is unclear:

- verify the node IDs match the hostnames you expect
- verify the cluster is healthy before planning the change
- confirm there are no failed shards that would affect the change
- confirm the database endpoint is still healthy before scheduling a move

### Tasks

1. Decide whether the new node should join the cluster with `accept_servers enabled` or remain reserved for later use.
2. List the checks required before joining the node.
3. If removing a node, explain how shards and endpoints will be moved first.
4. Define post-change validation checks.
5. Identify one major risk during rebalance.
6. Include the Redis Enterprise commands you would run for the actual change.

Example commands:

```text
rladmin cluster join nodes <seed-node-ip> username <admin-user> password <admin-password> addr <new-node-ip> accept_servers enabled
rladmin migrate node <origin-node-id> all_shards target_node <target-node-id>
rladmin migrate db <db-name-or-id> all_slave_shards target_node <target-node-id>
rladmin node <node-id> remove
```

### Test a Controlled Failover

After the database is healthy, test how Redis Enterprise handles shard failover. Use the database you created in the previous 
step and choose one primary shard from its shard table.

1. Check the shard placement:

```bash
rladmin status shards db <db-name-or-id>
```

2. Note the primary shard ID.
3. Trigger a controlled failover for that shard:

```bash
rladmin failover db <db-name-or-id> shard <shard-id>
```

4. Wait for the command to finish and verify the database again:

```bash
rladmin status shards db <db-name-or-id>
rladmin status databases
```

5. Confirm that the client endpoint still responds:

```bash
redis-cli -h <db-endpoint> -p <db-port> PING
```

Expected result:

- the replica is promoted cleanly
- the database remains available during the operation
- the endpoint still returns `PONG`

Practical note:

- `rladmin failover` is the safest way to simulate shard failure in a lab
- do not stop the node service just to test a single shard failover
- if you want to test node maintenance instead, use `rladmin node <node-id> maintenance_mode on`

### Step 10: Restart The Database Service

Use a controlled database restart to observe how Redis Enterprise brings the database back online after a service restart.

1. Identify the database ID or name.
2. Restart the database while preserving shard roles:

```bash
rladmin restart db <db-name-or-id> preserve_roles
```

3. Wait for the restart to complete.
4. Verify the database state again:

```bash
rladmin status shards db <db-name-or-id>
rladmin status databases
```

5. Confirm the client endpoint still responds:

```bash
redis-cli -h <db-endpoint> -p <db-port> PING
```

Expected result:

- the database processes restart cleanly
- shard roles remain stable
- the endpoint becomes available again after the restart
- the client still gets `PONG`

Practical note:

- use `rladmin restart db ... preserve_roles` when you want to observe a controlled database restart
- use `rladmin failover db ... shard ...` when you want to test replica promotion for a shard failure

Use the table below to choose the right test for the behavior you want to observe.

| Scenario | Command | What it proves |
|---|---|---|
| Shard failover | `rladmin failover db <db-name-or-id> shard <shard-id>` | A replica can be promoted when a primary shard fails |
| Database restart | `rladmin restart db <db-name-or-id> preserve_roles` | The database can stop and start cleanly without changing shard roles |
| Node maintenance | `rladmin node <node-id> maintenance_mode on` | Shards can be drained off a node before planned maintenance |

### Verification

Before you finish, confirm:

- `ca01`, `ca02`, `ca03`, and `ca04` all joined the same cluster
- the cluster manager UI is reachable at `:8443`
- the database exists with 2 shards and replica shard coverage
- `rladmin status` reports the cluster as healthy

Practical note:

- `redis-cli` with no host or port arguments tries `127.0.0.1:6379` by default, which is not the Redis Software database endpoint in this lab
- for cluster administration, use `rladmin status`
- for a database test, use the database endpoint and port shown in the Cluster Manager UI, for example:
  ```bash
  redis-cli -h <db-endpoint> -p <db-port> PING
  ```

### Diagnostics

If installation fails:

- recheck `umask` is `0022`
- confirm swap is disabled
- confirm `sudo` works without prompting if required
- confirm the host has enough free memory and disk
- confirm the node can reach the other nodes

If the UI does not open:

- check that port `8443` is open
- use `curl -k https://ca01:8443/` to test the endpoint
- check that the Redis Software service is running

If node join fails:

- verify both nodes use the same Redis Software version
- verify the install paths are the same on every node
- verify DNS or `/etc/hosts` resolution is correct
- verify the join target can reach the other node over the required ports

If `redis-cli` is not on your PATH by default:

- the install playbook should place `/usr/local/bin/redis-cli` and `/usr/local/bin/rladmin`
- open a new shell if your current terminal has not picked up `/usr/local/bin`
- or keep using `/opt/redislabs/bin/redis-cli` explicitly if needed

If `redis-cli` reports `Could not connect to Redis at 127.0.0.1:6379`:

- pass the database host and port explicitly
- do not expect the cluster install itself to expose a usable local Redis instance on `127.0.0.1:6379`

### Deliverable

Submit:

- the install command used on each node
- the confirmation output from the node checks
- a screenshot or note showing the cluster manager UI
- the final `rladmin status` output and the database `PING` result



### Success Criteria

The learner can describe how the Redis Software node fits into the Redis architecture and can use the management UI and `rladmin` to inspect it.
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
- which endpoints are using the expected proxy policy
- which node is hosting the endpoint that clients use
- whether the proxy configuration matches the expected database traffic path

### Client-Side Check

After reviewing the proxy, validate the data path from the client side:

```text
redis-cli -h <db-endpoint> -p <db-port> PING
redis-cli -h <db-endpoint> -p <db-port> INFO server
```

Practical note:

- clients connect to the database endpoint, not directly to the proxy process
- the proxy routes requests to the correct shard internally
- if you need detailed proxy settings, use `rladmin info proxy <proxy-id>`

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



### Cleanup: Uninstall Redis Software Completely

After the exercise, remove Redis Software from each node if you want to return the classroom VMs to a clean state.

If you want to remove all four nodes with Ansible, run the teardown playbook from the control machine:

```bash
ansible-playbook -i examples/ansible/inventory.ini examples/ansible/uninstall_redis_software.yml
```


# Create two clusters 

```sh
ssh aio@ca01 rladmin cluster create name ca01.einext.com username admin@example.com password password123 addr 192.168.123.11 external_addr 192.168.123.11
ssh aio@ca02 rladmin cluster join nodes 192.168.123.11 username admin@example.com password password123 addr 192.168.123.12 external_addr 192.168.123.12

ssh aio@ca03 rladmin cluster create name ca03.einext.com username admin@example.com password password123 addr 192.168.123.13 external_addr 192.168.123.13
ssh aio@ca04 rladmin cluster join nodes 192.168.123.13 username admin@example.com password password123 addr 192.168.123.14 external_addr 192.168.123.14
```

After creating the database, make sure you create the DNS entres for DB endpoint in the /etc/hosts 
```text
192.168.123.11  redis-10000.ca01.einext.com
192.168.123.13  redis-10000.ca03.einext.com
```

![active-active database](assets/images/active-active.png)



CRDB and related components

- CRDB
    - CRDB means Conflict-Free Replicated Database.
    - It is Redis Enterprise’s Active-Active database model.
    - One logical database spans multiple Redis Enterprise clusters.
    - Each cluster hosts a local copy of the database called an instance.
    - Data is replicated bidirectionally using CRDTs, so conflicts are resolved automatically.
- Participating cluster
    - A Redis Enterprise cluster that is part of the CRDB.
    - Each participating cluster hosts one CRDB instance.
    - In your setup, ca01 and ca03 are participating clusters.
- CRDB instance
    - The local copy of the CRDB running on one participating cluster.
    - Each instance has its own local endpoint and participates in replication with the other instances.
- Endpoint
    - The client-facing database address for a cluster’s local CRDB instance.
    - Example:
        - redis-10000.ca01.einext.com:10000
        - redis-10000.ca03.einext.com:10000
    - The endpoint is what applications and sync processes use to reach the local instance.
- Syncer
    - A process on each node that participates in an Active-Active database.
    - It connects to the peer cluster’s database endpoint.
    - It reads changes from the remote instance and applies them locally.
    - If the syncer cannot connect, Connectivity and Sync shows Down.
- Replication link
    - The logical connection between two CRDB instances.
    - If the link is healthy, replication status is up.
    - If connectivity, DNS, auth, or endpoint binding is wrong, the link goes down.
- CRDT
    - Conflict-Free Replicated Data Type.
    - This is the data model used by CRDB to allow concurrent writes across clusters without manual conflict resolution.
- Source / destination instance
    - Each CRDB instance can act as a source for outgoing replication and a destination for incoming replication.
    - Health reports often show both directions separately.

How they relate

- CRDB is the database.
- Participating clusters are the Redis Enterprise clusters that host it.
- Instances are the local copies on those clusters.
- Endpoints expose each instance.
- Syncers move data between instances.
- Replication links show whether the instance-to-instance connection is healthy.

[CRDT Whitepaper](https://redis.io/resources/WP-Redis-Redis-Conflict-free-Replicated-Data-Types.pdf)

Find crdb guid (run on ca01)
```sh
crdb-cli --cluster-url https://ca01.einext.com:9443 \
    --cluster-username admin@example.com \
    --cluster-password 'password123' \
    crdb list
```


Direct REST api call. 

```sh
curl -sk -u admin@example.com:'password123' \
    https://ca01.einext.com:9443/v1/crdbs/d0c1f637-4bfe-46d3-bbbd-109060c55c89/health_report
```

Verify status (run on ca01) of instances. This report shows wether 
```sh
crdb-cli --cluster-url https://ca01.einext.com:9443 \
    --cluster-username admin@example.com \
    --cluster-password 'password123' \
    crdb health-report \
    --crdb-guid d0c1f637-4bfe-46d3-bbbd-109060c55c89
```

[Optional]
In case you have broken link and instances are failing to sync, you follow these remediation steps.


[!Tip]

First of troubleshooting: check using FQDN endpoint of each database, whether you are able to reach to the other side.
```sh
redis-cli -h redis-10000.ca03.einext.com -p 10000 ping
redis-cli -h redis-10000.ca01.einext.com -p 10000 ping
```



Delink instances (run from ca01)
```sh
crdb-cli --cluster-url https://ca01.einext.com:9443 \
    --cluster-username admin@example.com \
    --cluster-password 'password123' \
    crdb remove-instance \
    --crdb-guid 594d6246-b67a-4d4c-82b3-cd0d37ec0d9e \
    --instance-id 2 \
    --force \
    --wait
```

Run on ca03 
```sh
crdb-cli --cluster-url https://ca03.einext.com:9443 \
    --cluster-username admin@example.com \
    --cluster-password 'password123' \
    crdb purge-instance \
    --crdb-guid 594d6246-b67a-4d4c-82b3-cd0d37ec0d9e \
    --instance-id 2 \
    --wait
```

Add ca03 back to ca01 (run on ca01)
```sh
crdb-cli --cluster-url https://ca01.einext.com:9443 \
    --cluster-username admin@example.com \
    --cluster-password 'password123' \
    crdb add-instance \
    --crdb-guid 594d6246-b67a-4d4c-82b3-cd0d37ec0d9e \
    --instance fqdn=ca03.einext.com,username=admin@example.com,password='password123',url=https://ca03.einext.com:9443,replication_endpoint=redis-10000.ca03.einext.com:10000,replication_tls_sni=redis-10000.ca03.einext.com \
    --wait
```

Here’s the CRDB REST API method table from the Redis Enterprise docs.

| Area | Method | Path | Purpose |
|---|---:|---|---|
| List CRDBs | GET | /v1/crdbs | List all Active-Active databases |
| Get CRDB | GET | /v1/crdbs/{crdb_guid} | Fetch one Active-Active database |
| Create CRDB | POST | /v1/crdbs | Create a new Active-Active database |
| Update CRDB | PATCH | /v1/crdbs/{crdb_guid} | Update CRDB configuration |
| Delete CRDB | DELETE | /v1/crdbs/{crdb_guid} | Delete an Active-Active database |
| Health report | GET | /v1/crdbs/{crdb_guid}/health_report | Get the CRDB health report |
| Flush | PUT | /v1/crdbs/{crdb_guid}/flush | Flush an Active-Active database |
| Purge removed instance | PUT | /v1/crdbs/{crdb_guid}/purge | Purge data from a force-removed instance |
| Update topology/config | POST | /v1/crdbs/{crdb_guid}/updates | Add/remove instances or apply broader CRDB changes |
| Upgrade | POST | /v1/crdbs/{crdb_guid}/upgrade | Upgrade Redis version/modules for the CRDB |




### crdb-cli 

The crdb-cli task commands help investigate Active-Active database performance issues. They should not be used except as directed by Support.

```sh
$ crdb-cli task list
TASK-ID    CRDB-GUID  OPERATION    STATUS    WORKER-NAME  STARTED    ENDED               
<task-ID>  <crdb-ID>  <operation>  <result>  <worker-ID>  <started>  <ended>
$ crdb-cli task status --task-id e1c49470-ae0b-4df8-885b-9c755dd614d0
Task-ID: e1c49470-ae0b-4df8-885b-9c755dd614d0
CRDB-GUID: 1d7741cc-1110-4e2f-bc6c-935292783d24
Operation: create_crdb
Status: finished
Worker-Name: crdb_worker:1:0
Started: 2022-10-12T09:33:41Z
Ended: 2022-10-12T09:33:55Z
```

## Troubleshooting Steps




ADMIN_PASSWORD=admin@example.com:password123

Check status
```
curl -sk -u $ADMIN_PASSWORD https://ca03.einext.com:9443/v1/bdbs/1?extended=true | jq '.crdt_sources, .sync_sources, .crdt_sync, .data_internode_encryption, .tls_mode'

```


curl -sk -u $ADMIN_PASSWORD \
-H 'Content-Type: application/json' \
-X PUT https://ca01.einext.com:9443/v1/bdbs/1 \
-d '{"sync":"enabled"}'


curl -sk -u $ADMIN_PASSWORD \
-H 'Content-Type: application/json' \
-X PUT https://ca03.einext.com:9443/v1/bdbs/1 \
-d '{"sync":"enabled"}'
