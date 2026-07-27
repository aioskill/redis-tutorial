# Redis 4-Node Cluster Setup Guide with TLS and ACL

## Objective

This guide shows how to build a 4-node Redis cluster on Ubuntu virtual machines with:

- cluster mode enabled
- TLS enabled
- ACL-based authentication enabled

Target nodes:

- `sa01`
- `sa02`
- `sa03`
- `sa04`

Target topology:

- 2 primaries
- 2 replicas

Example role layout:

- `sa01` -> primary
- `sa02` -> primary
- `sa03` -> replica
- `sa04` -> replica

## Assumptions

- Ubuntu hosts can resolve and reach each other
- Redis supports TLS in the installed build
- certificates are already issued by an internal CA or approved CA
- all nodes use the same Redis version family
- the deployment uses Redis Cluster, not Sentinel

Note:

- The TLS and ACL examples in this guide require a Redis build compiled with TLS support and ACL support.

## Ports Used

Example TLS-based cluster layout:

- TLS Redis service port: `6379`
- Cluster bus port: `16379`

Practical note:

- Even with TLS enabled, cluster bus communication must still be allowed between nodes.
- Port choices may vary by local standards.

## Step 1: Install Redis on All Nodes

Run on each node:

```text
sudo apt update
sudo apt install -y redis-server
```

Confirm version:

```text
redis-server --version
```

## Step 2: Prepare Certificates and Key Files

Assume these files are placed on each node:

- `/etc/redis/tls/redis.crt`
- `/etc/redis/tls/redis.key`
- `/etc/redis/tls/ca.crt`

Set permissions:

```text
sudo chown redis:redis /etc/redis/tls/redis.crt /etc/redis/tls/redis.key /etc/redis/tls/ca.crt
sudo chmod 640 /etc/redis/tls/redis.crt /etc/redis/tls/redis.key /etc/redis/tls/ca.crt
```

Administrator recommendation:

- Use node certificates that match hostname validation expectations.

## Step 3: Prepare an ACL File

Create an ACL file such as:

`/etc/redis/users.acl`

Example content:

```text
user default off
user clusteradmin on >StrongClusterAdminPassword123 ~* &* +@all
user appuser on >StrongAppPassword123 ~app:* +@read +@write
```

Set permissions:

```text
sudo chown redis:redis /etc/redis/users.acl
sudo chmod 640 /etc/redis/users.acl
```

Practical note:

- `clusteradmin` is used here as an administrative example.
- Real environments should use stronger secret management and rotation practices.

## Step 4: Configure Hostname Resolution

Add host mappings on each node if DNS is not already available:

```text
10.10.10.11 sa01
10.10.10.12 sa02
10.10.10.13 sa03
10.10.10.14 sa04
```

Validate:

```text
ping -c 2 sa01
ping -c 2 sa02
ping -c 2 sa03
ping -c 2 sa04
```

## Step 5: Open Required Firewall Rules

Example with `ufw`:

```text
sudo ufw allow 6379/tcp
sudo ufw allow 16379/tcp
```

Example target:

- Every node should be reachable from every other node on both ports.

## Step 6: Configure Redis for Cluster, TLS, and ACL

Edit `/etc/redis/redis.conf` on each node.

Example settings:

```text
bind 0.0.0.0
port 0
tls-port 6379
protected-mode yes
supervised systemd
dir /var/lib/redis

cluster-enabled yes
cluster-config-file nodes.conf
cluster-node-timeout 5000
cluster-require-full-coverage yes

appendonly yes

aclfile /etc/redis/users.acl

tls-cert-file /etc/redis/tls/redis.crt
tls-key-file /etc/redis/tls/redis.key
tls-ca-cert-file /etc/redis/tls/ca.crt
tls-replication yes
tls-cluster yes
```

Important meaning:

- `port 0` disables plaintext Redis access
- `tls-port 6379` enables TLS listener
- `aclfile` enables ACL users from file
- `tls-replication yes` secures replication traffic
- `tls-cluster yes` secures cluster traffic where supported by the build and environment

Administrator caution:

- Verify your installed Redis build supports TLS before using these options.

## Step 7: Restart Redis on All Nodes

Run on each node:

```text
sudo systemctl restart redis-server
sudo systemctl status redis-server
```

## Step 8: Validate TLS Connectivity

Use `redis-cli` with TLS and ACL credentials:

```text
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 PING
```

Expected result:

```text
PONG
```

Validate on all nodes before cluster creation.

## Step 9: Confirm Cluster Mode Is Enabled

Run:

```text
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO cluster
```

Expected:

```text
cluster_enabled:1
```

## Step 10: Create the Cluster

Run from a host that can reach all four nodes:

```text
redis-cli --cluster create sa01:6379 sa02:6379 sa03:6379 sa04:6379 --cluster-replicas 1 --tls --cacert /etc/redis/tls/ca.crt --user clusteradmin -a StrongClusterAdminPassword123
```

Confirm when prompted:

```text
yes
```

## Step 11: Validate Cluster Health

Check:

```text
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO server
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO server
```

Example target:

- cluster state is `ok`
- all slots are assigned
- two primaries and two replicas are present

## Step 12: Test Writes with ACL User

Use the application-style user:

```text
redis-cli -c --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user appuser -a StrongAppPassword123 SET app:test:key1 hello
redis-cli -c --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user appuser -a StrongAppPassword123 GET app:test:key1
```

Expected:

```text
OK
hello
```

Practical note:

- The `default` user is disabled in this example.
- All access should use explicitly defined ACL users.

## Step 13: Validate Replication

Run:

```text
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa01 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO replication
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa02 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO replication
```

Expected:

- each primary shows one connected replica

## Step 14: Test Failover in Non-Production

Stop one primary:

```text
sudo systemctl stop redis-server
```

From another node, observe:

```text
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa02 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO server
redis-cli --tls --cacert /etc/redis/tls/ca.crt -h sa02 -p 6379 --user clusteradmin -a StrongClusterAdminPassword123 INFO server
```

Expected:

- replica promotion occurs for the affected shard
- cluster returns to healthy state when quorum conditions are satisfied

Restart the stopped node after the test:

```text
sudo systemctl start redis-server
```

## Example Final Topology

| Node | Role | Security Mode |
|---|---|---|
| `sa01` | Primary | TLS + ACL |
| `sa02` | Primary | TLS + ACL |
| `sa03` | Replica | TLS + ACL |
| `sa04` | Replica | TLS + ACL |

## Common Problems

### TLS Handshake Fails

Check:

- CA trust file
- certificate hostname match
- file permissions
- whether Redis was built with TLS support

### Authentication Fails

Check:

- ACL file path
- username and password
- whether the user has the required command permissions

### Cluster Creation Fails

Check:

- `cluster_enabled:1`
- TLS connectivity between nodes
- both `6379` and `16379` reachability
- version consistency across nodes

## Operational Recommendations

- Disable plaintext Redis access in production if policy allows.
- Use separate admin and application ACL users.
- Keep certs, keys, and ACL files backed up securely.
- Test both TLS connectivity and ACL authorization before cluster creation.
- Record the final topology and security configuration after deployment.

## Summary

To build a 4-node Redis cluster with TLS and ACL enabled:

1. Install Redis on all nodes.
2. prepare certificates and ACL file.
3. enable cluster mode, TLS, and ACL in `redis.conf`.
4. restart Redis and validate TLS login.
5. create the cluster with `redis-cli --cluster create ... --tls`.
6. validate slots, replication, and application access.
