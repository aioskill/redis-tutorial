
# Overview of Redis

## What Redis Is

Redis is a high-performance key-value data store that keeps active data in memory for extremely fast access. Depending on deployment and configuration, it can be used as:

- A cache
- A primary database for specific workloads
- A message broker
- A session store
- A leaderboard or ranking engine
- A streaming and event-processing platform

## Key Characteristics

- In-memory design for low-latency access
  Example target: For many local-network workloads, Redis operations are often expected in sub-millisecond to low-millisecond response ranges.
- Support for persistence to disk
- Built-in replication and clustering
- Rich data types beyond plain strings
- Pub/Sub and stream-based messaging
- Atomic operations for concurrent workloads

These characteristics are what make Redis a good fit for low-latency workloads. In Redis Enterprise, the same core engine is packaged into a platform that adds clustering, management, and database lifecycle controls.

## Redis Enterprise Cluster Architecture

Redis Enterprise can run as a single Redis database or as a cluster of nodes that host many databases. In cluster mode, the platform separates the control plane from the data plane so that management tasks, placement, failover, and scaling are handled by the cluster manager and its watchdog processes while clients connect to a database endpoint.

In practice:

- the **cluster manager** is the distributed set of processes that provisions databases, rebalances them, and reacts to topology changes
- the **node watchdog** watches the processes on a node and can trigger a shard failure event
- the **cluster watchdog** watches cluster node health and can trigger a node failure event
- each **node** contributes CPU, memory, storage, and network capacity
- a **database** is the client-facing service exposed to applications
- a **shard** holds part of the dataset
- a **replica** provides high availability for shard failover
- the **endpoint** hides the internal shard layout from applications
- the **zero-latency proxy** runs on the node close to the shard processes it serves
- in this platform path, the proxy layer is Envoy-based

Redis Enterprise can host multiple databases on the same cluster at the same time, and each database can be configured as:

| Database type | Layout | Typical use |
| --- | --- | --- |
| Single-primary database | One primary shard | Small or simple workloads that do not need database-level failover |
| High-availability database | One primary shard and one replica shard | Workloads that need automatic failover for one data copy |
| Clustered database | Multiple primary shards | Larger datasets that need horizontal scale |
| High-availability clustered database | Multiple primary shards with replica shard pairs | Larger datasets that also need database-level availability |

At any given time, a Redis Enterprise cluster node can host one or many databases of these types, depending on cluster size and database configuration.

The table above moves from the simplest database layout to the most resilient and scalable one, which is the pattern most administrators need to understand first.

### Database Options

The database options shown in the Cluster Manager UI are the knobs you use to define how a Redis Enterprise database behaves:

- size and memory allocation
- shard count and replica count
- endpoint settings
- persistence and durability behavior
- TLS and access control settings
- backup and recovery-related options

These settings determine the operational shape of the database, while the cluster decides where the database is placed and how it is kept available.

![Redis Enterprise database options](https://cdn.sanity.io/images/sy1jschh/production/085a5659f88e6f4fd65b6d58907eeaff12ed3170-1280x720.jpg?w=1920&q=80&fit=clip&auto=format)

*Figure: Redis Enterprise database options in the Cluster Manager UI.*

### Architecture At A Glance

![Redis Enterprise cluster topology](./assets/images/redis-cluster-2p-2r.svg)

*Figure: Example Redis Enterprise cluster topology with 2 primary shards and 2 replica shards.*

```mermaid
flowchart TB
    Client[Client application]
    Endpoint[Database endpoint]

    Client --> Endpoint

    subgraph Node1[Node ca01]
        PX1["Zero-latency proxy - Envoy"]
        P1[Primary shard 1]
        PX1 -. serves .-> P1
    end

    subgraph Node2[Node ca02]
        PX2["Zero-latency proxy - Envoy"]
        R1[Replica shard 1]
        PX2 -. serves .-> R1
    end

    subgraph Node3[Node ca03]
        PX3["Zero-latency proxy - Envoy"]
        P2[Primary shard 2]
        PX3 -. serves .-> P2
    end

    subgraph Node4[Node ca04]
        PX4["Zero-latency proxy - Envoy"]
        R2[Replica shard 2]
        PX4 -. serves .-> R2
    end

    Endpoint --> PX1
    Endpoint --> PX3
    PX1 --> P1
    PX3 --> P2
    P1 --> R1
    P2 --> R2
```

### Control Plane And Data Plane

Redis Enterprise keeps the management path separate from the data path. That separation is what lets the platform scale and rebalance databases without exposing those operations directly to applications.

```mermaid
flowchart LR
    subgraph ControlPlane[Control Plane]
        CM[Cluster management]
        UI[Cluster Manager UI]
        API[Secure REST API]
    end

    subgraph DataPlane[Data Plane]
        PX1[Proxy on each node]
        S1[Shard processes]
        S2[Replica processes]
    end

    UI --> CM
    API --> CM
    CM -. policy and placement .-> PX1
    CM -. placement .-> S1
    CM -. failover .-> S2
    PX1 --> S1
    PX1 --> S2
```

### How Sharding And Hash Slots Work

In Redis Enterprise, the client always connects to the database endpoint first. The Zero-latency proxy, which is implemented with Envoy in this platform path, hides the shard layout from the application and forwards each request to the correct shard.

The routing model depends on the database type:

- In a **single-primary** or **HA** database, the proxy forwards traffic to one primary shard.
- In a **clustered** or **HA clustered** database, the keyspace is divided into **16,384 hash slots**.

How the slot assignment works:

- Redis computes a slot from the key using the Redis Cluster hashing model, which is based on `CRC16(key) mod 16384`.
- If a key contains a hash tag, such as `user:{42}:profile`, Redis hashes only the text inside the braces, so related keys can be forced into the same slot.
- The Redis Enterprise control plane keeps the slot-to-shard map up to date as databases are created, moved, rebalanced, or failed over.
- Envoy consults that live mapping and forwards the request to the shard that owns the slot.

That means the application keeps using the same database endpoint even when the underlying shard placement changes. The proxy absorbs the topology change; the client does not need to track individual shard addresses.

```mermaid
flowchart LR
    App[Client application]
    Endpoint[Database endpoint]
    Proxy[Zero-latency proxy / Envoy]
    Slot[Hash slot 0-16383]
    Owner[Owning primary shard]
    Replica[Replica shard]

    App --> Endpoint --> Proxy --> Owner
    Slot -. slot map .-> Owner
    Owner -. replicated to .-> Replica
```

Practical note:

- Multi-key commands are safest when all keys are designed to land in the same hash slot.
- If keys are spread across different slots, the proxy cannot treat them as one atomic shard-local operation.
- Hash tags are the standard way to keep related keys together in a clustered database.

### High Availability

When a shard fails, the cluster manager uses the node watchdog and cluster watchdog signals to promote a replica on another node so the database stays available. The important operational idea is that applications connect to the database endpoint, not directly to an individual shard.

How the failover works:

1. The client connects to the database endpoint.
2. The node-local proxy routes the request to the current primary shard.
3. The primary shard handles reads and writes and continuously replicates to its replica.
4. If the primary node or shard fails, the node watchdog or cluster watchdog reports the failure and the cluster manager promotes the replica.
5. Clients keep using the same database endpoint; they reconnect and are routed to the new primary.
6. When the failed node returns, it does not automatically take back the primary role. The cluster manager brings it back into the cluster state and resynchronizes it as needed, usually as a replica or as part of a later rebalance.

In short:

- the endpoint stays stable for the application
- primaries serve client traffic
- replicas provide failover protection
- recovery after a node comes back is managed by the cluster, not by the application




![Redis Enterprise high availability process](./assets/images/redis-enterprise-high-availability-process.svg)

*Figure: Failover process showing how Redis Enterprise promotes a replica and keeps the database endpoint stable for clients.*


![Automatic Failover](./assets/images/redis-failover.avif)
Figure: An automatic master-shard failover.

```mermaid
flowchart LR
    Primary[Primary shard]
    Replica[Replica shard]
    Failure[Primary node failure]
    Promote[Replica promoted]
    Endpoint[Database endpoint]
    App[Client application]

    App --> Endpoint --> Primary
    Primary --> Replica
    Failure --> Promote --> Primary
```

### Scale Out

Redis Enterprise adds capacity by distributing database shards across more nodes and then rebalancing the workload.

![Redis Enterprise scale-out flow](./assets/images/redis-cluster-scale-out-add-shard.svg)

*Figure: Example scale-out flow where a new primary shard and replica are added and the database is redistributed across the cluster.*

```mermaid
flowchart LR
    Before[Before scale out: 2 shards on 2 nodes]
    Add[Add nodes ca03 and ca04]
    Rebalance[Redistribute and rebalance shards]
    After[After scale out: 4 shards across 4 nodes]

    Before --> Add --> Rebalance --> After
```

The practical result is that Redis Enterprise can add shards and nodes without forcing applications to manage the internal layout changes. Those database options are the practical bridge between the architecture model and the service that applications actually consume.

## Common Use Cases

### Redis Use Case Map

```mermaid
flowchart TD
    Redis((Redis))
    Redis --> Caching[Caching]
    Redis --> Sessions[Session Management]
    Redis --> Analytics[Real-Time Analytics]
    Redis --> Queues[Queues and Messaging]
    Redis --> Leaderboards[Leaderboards]
    Redis --> RateLimits[Rate Limiting]
    Redis --> Presence[Presence Tracking]
```

### Caching

Applications use Redis to store frequently accessed data and reduce load on backend systems.

### Session Management

Redis is commonly used for storing user sessions because access is fast and TTL support is built in.

### Real-Time Analytics

Counters, sorted sets, and streams support near real-time dashboards and activity tracking.

### Queues and Messaging

Lists, Pub/Sub, and streams can be used to build task queues, notifications, and event pipelines.

Redis Enterprise keeps those use cases available at scale by combining the base Redis data model with clustered databases, high availability, and endpoint-based access.

## Running Commands from a File

For repeatable demos, lab setup, or bulk command execution, `redis-cli` can read commands from a file.

### Simple File Execution

If a text file contains one Redis command per line, run it like this:

```bash
redis-cli -h ca01 -p 6379 < commands.txt
```

Example `commands.txt`:

```text
SET demo:key "hello"
HSET demo:user:1 name "Asha"
LPUSH demo:list item1
```

### Bulk Loading with `--pipe`

For larger command batches, `redis-cli --pipe` is often more efficient:

```bash
cat commands.txt | redis-cli -h ca01 -p 6379 --pipe
```

Practical note:

- Use simple input redirection for readable lab files and small batches.
- Use `--pipe` when you need higher-throughput bulk loading.
- Confirm the file is targeting the correct Redis instance before you run it.

## Benefits

- Lower response time for user-facing applications
  Example target: Redis is commonly introduced when application paths need responses in the low-millisecond range rather than waiting on slower backend queries.
- Reduced database pressure
- Simpler implementation of counters, locks, and queues
- Scalable deployment options through replication and clustering

## Limitations to Understand

- Memory sizing is critical because the working set is held in RAM.
  Example target: Many teams aim to keep steady-state memory below about 70 to 80 percent of safe usable capacity.
- Poor key design can lead to hot keys and uneven load.
  Example warning sign: One small set of keys receives a disproportionate amount of traffic compared with the rest of the dataset.
- Persistence settings affect latency, durability, and recovery time.
  Example warning sign: Snapshot or AOF activity repeatedly causes visible latency spikes because storage performance was not sized for it.
- Cluster mode introduces operational and application design considerations.
  Example warning sign: Clients do not handle redirects properly or one shard becomes much hotter than the others.

## Summary

Redis is most effective when used for low-latency data access patterns, real-time processing, and workloads that benefit from simple, atomic operations on in-memory data structures.

## Source Note

The Redis Enterprise architecture section above is adapted from the official Redis documentation page on cluster architecture:

- https://redis.io/redis-enterprise/technology/redis-enterprise-cluster-architecture/
- https://redis.io/docs/latest/operate/oss_and_stack/reference/cluster-spec/



# Redis Enterprise

Redis Enterprise preserves the strict single-threaded execution model of open-source Redis by spinning up **separate, dedicated OS processes for every single database shard** you create.

Instead of running one giant, multithreaded database process that could suffer from thread-contention and locking issues, Redis Enterprise treats compute and memory as isolated, single-threaded building blocks. It then orchestrates them using the multi-process architecture you’ve been troubleshooting.

Here is exactly how it works under the hood to scale that single-threaded "RPC" model to an enterprise level.

---

### The Architecture: Shards as Independent Processes

When you create a database in Redis Enterprise, the cluster allocates one or more **Shards**.

* Each shard is a completely independent, distinct `redis-server` process running on the operating system.
* Each process gets its own dedicated CPU core and its own dedicated slice of RAM.
* Because each shard is its own isolated process, it maintains the classic, conflict-free **single-threaded event loop**. It processes commands sequentially with zero internal locking overhead.

---

### How an Enterprise Multi-Shard Database Works

If you create a **single-sharded database**, you get one master `redis-server` process (and one replica process on a different node for high availability).

But what happens when you create a large database and tell Redis Enterprise to run **10 shards** for it?

1. **Process Isolation:** The cluster spins up 10 separate, single-threaded `redis-server` processes across your nodes (`ca01` through `ca04`).
2. **The Shared Dataset Notion:** Redis Enterprise hashes the database's keyspace into $16,384$ logical slots using the Redis Cluster hashing model. Keys with a hash tag, such as `user:{42}:profile`, use only the text inside the braces when the slot is calculated. The control plane assigns slot ranges to the 10 shards.
3. **The Role of the Zero-latency Proxy (Envoy):** Your application sends all requests to the database endpoint, which lands on Envoy. Envoy consults the live slot-to-shard map, determines which shard owns the key's slot, and routes the command to that exact single-threaded process.

From your application's perspective, you are talking to a single, massive, multi-terabyte database. In reality, you are talking to an Envoy proxy that is multiplexing traffic across a swarm of lightning-fast, single-threaded execution loops.

---

### Why This Architecture Wins in the Enterprise

By sticking to separate single-threaded processes instead of building a monolithic multithreaded Redis engine, Redis Enterprise solves major scaling bottlenecks:

| Feature | Monolithic Multithreaded DB | Redis Enterprise Multi-Process |
| --- | --- | --- |
| **CPU Scaling** | Limited by thread locking, context switching, and CPU cache misses. | **Linear scaling.** To scale, you just add more single-threaded shard processes on more CPU cores. |
| **Noisy Neighbors** | A massive query on Database A can stall threads handling Database B. | **Total Isolation.** Database A and Database B run on entirely different OS processes. |
| **Blast Radius** | If the monolithic database process crashes, *all* hosting databases go down. | If a single shard process crashes, only its specific hash slots failover. The rest of the database remains online. |

This is why you see so many processes running when you log into a healthy Redis Enterprise node. It isn't one giant database monster; it's an elegantly orchestrated army of single-threaded engines working in perfect sync.



**Redis Enterprise explicitly pins its database shard processes to specific CPU cores**, while open-source Redis generally does not do this out of the box.

This process of binding an operating system process to a specific CPU core is called **CPU Affinity** (or core pinning). In Redis Enterprise, this is a core architectural requirement used to guarantee predictable, sub-millisecond latencies under heavy load.

Here is exactly how and why Redis Enterprise handles core pinning, and how you can see it on your `ca02` node.

---

## Why Pinning is Critical for Redis Performance

In a standard operating system, the OS scheduler constantly moves processes from one CPU core to another to balance the system load. For a standard application, this is fine. For an ultra-low-latency database like Redis, it introduces three major performance bottlenecks:

1. **Context Switching Costs:** Forcing a CPU core to stop what it's doing, save the state of Process A, and load the state of Process B wastes valuable CPU cycles.
2. **CPU Cache Invalidation:** Modern CPUs rely heavily on ultra-fast L1, L2, and L3 hardware caches. When a single-threaded Redis shard runs on Core 1, Core 1's cache becomes stuffed with your hot Redis data. If the OS scheduler suddenly moves that Redis process to Core 3, Core 3's cache is empty ("cold"). Redis has to wait for data to be fetched from slower system RAM, causing a latency spike.
3. **Cross-NUMA Memory Latency:** On multi-socket enterprise servers (servers with two or more physical CPU chips), memory access is divided into NUMA (Non-Uniform Memory Access) zones. If a Redis process running on CPU Socket 1 tries to access RAM wired directly to CPU Socket 2, it suffers a major performance penalty.

By pinning the process, Redis Enterprise ensures that **a shard stays on its core, keeps its hardware cache "hot," and always talks to its local RAM.**

---

## How Redis Enterprise Manages the Cores

When you look at your `rladmin status` output, you can see exactly how many cores are allocated to the cluster. Redis Enterprise separates your CPU cores into two distinct execution pools:

### 1. The Data Plane (Pinned)

Every time you add a database shard, the Redis Enterprise cluster manager (`cnm_mgr`) selects an available CPU core and binds that specific `redis-server` process to it using system calls like `sched_setaffinity()`. That shard now "owns" that CPU core.

### 2. The Control Plane & Proxies (Floating/Separate)

The management processes you've been working with (`ccs`, `dmc_mgr`, `nginx`) and the **Envoy proxy** threads are typically left to run on a separate set of cores or managed dynamically. This ensures that a massive spike in application traffic hitting Envoy, or an administrator running cluster commands, never starves the core single-threaded Redis data shards of their dedicated CPU cycles.

---

## How to Verify Pinning on Your Node

You can actually see this pinning in action on your `ca02` server using standard Linux utilities.

If you want to see which exact cores your running Redis processes are bound to, run the `taskset` command combined with `ps`:

```bash
# This lists all redis-server processes and the exact core IDs they are allowed to run on
ps -ef | grep redis-server | awk '{print $2}' | xargs -I {} taskset -c -p {}

```

**What the output means:**

* If it returns `pid 12345's current affinity list: 2`, it means that specific database shard process is mathematically locked to **CPU Core 2** and will never be moved by the operating system scheduler.


## Shards vs CPU cores

In a Redis Enterprise node, the total number of shards is always kept **lower** than the total number of physical CPU cores.

Here is how the math works out, and why you must always leave a few cores completely empty.

---

### The "Rule of Thumb": Shards vs. Cores

When sizing a Redis Enterprise cluster, architecture guidelines dictate that you should generally look at a **Compute-to-Storage ratio where Shards occupy roughly 50% to 70% of available cores.** For example, on your current `ca02` node, the `rladmin status` output showed that you have **4 Cores**. On a 4-core machine, Redis Enterprise will typically limit you to running a maximum of **2 master shards**.

---

### Why Can't We Use All the Cores for Shards?

If you have 4 cores and run 4 single-threaded shards, your database performance will degrade rapidly under load. This is because a Redis Enterprise node runs two entirely different operational "planes" that must never fight for the same hardware resources:

#### 1. The Data Plane (The Shards)

These are the core single-threaded `redis-server` processes processing your data strings, hashes, and sorted sets. When a heavy stream of traffic hits, these processes will spike to 100% utilization on their pinned cores.

#### 2. The Infrastructure Plane (The Rest of the Ecosystem)

This is the hidden army of background processes that you have been interacting with over your last few tasks. They need their own dedicated CPU breathing room:

* **Envoy Proxy (`dmcproxy`):** Envoy handles all your incoming app connections, decrypts TLS, and routes requests. Envoy is *highly* multithreaded and can easily consume a full CPU core all by itself under heavy application load.
* **The Orchestration Layer (`ccs`, `cnm_mgr`):** These track cluster state, monitor heartbeats, and handle failovers.
* **Operating System Tasks:** Disk I/O management, network interrupts, logging, and system backups.

---

### What Happens if You Over-Provision?

If you try to run 4 shards on a 4-core machine, the operating system scheduler is forced to make a terrible choice when application traffic spikes:

1. It either starves **Envoy**, causing connection timeouts and dropped packets before requests even reach your database.
2. Or, it kicks a **Redis Shard** off its pinned core to let an Envoy thread execute, completely wiping out the CPU cache benefits and triggering huge latency spikes.

### Looking at Your Cluster Capacity

If you look back at your `rladmin status` output for `ca02`, notice the `SHARDS` column says **`0/100`**.

That `100` is an absolute software limit, but in production, you would never actually run 100 shards on that 4-core box! Instead, your limiting factor is your system RAM and CPU core math. Because you have 4 physical nodes (`ca01` through `ca04`), each with 4 cores, your entire cluster has a combined pool of 16 cores—giving your overall architecture plenty of parallel processing power to comfortably scale out multiple database shards while keeping Envoy and the cluster manager running smoothly in the background.

# Concurrency Control

Redis is **not lock-free internally in the usual multi-threaded sense**. It mostly avoids locks by **not executing commands concurrently on shared data**.

Redis handles concurrent client requests like this:

1. **Many clients connect at the same time**
   Redis uses non-blocking I/O and an event loop to accept/read/write many socket connections efficiently.

2. **Commands are queued into one main execution path**
   For the core data structures, Redis executes commands **one at a time** on the main thread. So two clients may send requests concurrently, but Redis serializes command execution.

3. **Each command is atomic**
   While Redis is executing one command, no other command mutates the same dataset in parallel. This removes the need for locks around hash tables, lists, sets, sorted sets, etc.

4. **Multi-command atomicity uses transactions or Lua**
   `MULTI/EXEC` serializes a group of commands, and Lua scripts execute atomically on the server. Redis docs state that transaction commands are serialized and executed sequentially, and Lua scripts have atomic execution guarantees. ([Redis][1])

Example:

```text
Client A: INCR counter
Client B: INCR counter
```

Even if both arrive at the same time, Redis runs them like:

```text
INCR counter  # counter = 1
INCR counter  # counter = 2
```

No mutex is needed around `counter`.

Important nuance: modern Redis can use extra threads for networking/background I/O, but **command execution against the main dataset is still serialized**, which is why long commands can block other clients.



## Objective

Inspect a Redis Software deployment and identify the architectural pieces that matter for administration: service state, management access, and database endpoints.

The detailed node and cluster requirements are listed in the extension below.

## Redis Enterprise Terminology

This chapter uses Redis Enterprise terminology. These are the core pieces and how they fit together.

### Cluster

The cluster is the Redis Enterprise control plane. It is the top-level management layer that coordinates nodes, places databases, handles failover, and exposes the Cluster Manager UI on `8443`.

In the bigger picture, the cluster is what you administer. It does not hold your application data directly; instead, it manages the infrastructure that runs the databases.

### Node

A node is one Redis Enterprise host in the cluster. Each node contributes CPU, memory, storage, and network capacity to the overall platform.

Nodes work together to host the cluster and the databases. If one node fails, the cluster can usually keep databases online by using the other nodes, depending on the database layout and replication settings.

### Database

A database is the client-facing Redis service that applications connect to. It has its own endpoint, port, memory allocation, and availability layout.

In Redis Enterprise, the cluster is the platform and the database is the product exposed to applications. This is the main distinction to keep in mind when using the UI or `rladmin`.

### Shard

A shard is a partition of a database. The cluster divides a database into shards so the data can be distributed across nodes and scaled horizontally.

Each shard owns only part of the database keyspace. That is why a database can grow beyond a single machine and still stay manageable.

### Replica

A replica is a copy of a shard used for high availability. If the primary shard becomes unavailable, Redis Enterprise can promote a replica so the database stays online.

Replicas are about continuity, not extra application endpoints. They exist so the database can survive node or shard failures.

### Endpoint

An endpoint is the host and port that clients use to reach a database. In this lab, `redis-cli` connects to the database endpoint, not to the Cluster Manager UI port.

The endpoint is the application entry point. It hides the internal shard layout from clients.

### Cluster Manager UI

The Cluster Manager UI is the browser-based administration console for Redis Enterprise. It is where you create the cluster, add nodes, create databases, and monitor health.


### rladmin

`rladmin` is the command-line tool for inspecting and managing the cluster. It is useful for checking cluster state, database placement, and other administrative details after the platform is installed.

### How The Pieces Fit

```text
Client
  |
  v
Database endpoint (host:port)
  |
  v
Redis Enterprise database
  |
  +--> Shard 1 (primary) ----> Replica
  |
  +--> Shard 2 (primary) ----> Replica
  |
  v
Redis Enterprise cluster
  |
  v
Nodes (ca01, ca02, ca03, ca04)
```

In practice:

- clients connect to a database endpoint
- the database is split into shards
- replicas provide failover for shard continuity
- the cluster places those shards and replicas onto the available nodes

### Redis Enterprise Proxy

Redis Enterprise uses the **Zero-latency proxy** (Envoy) in the data path. This is the product name for the proxy layer that accepts client connections and routes them to the correct shard.


![image](assets/images/redis_proxy.avif)

Practical note:

- clients do not talk directly to individual shards
- the proxy sits between the database endpoint and the shards
- the proxy layer is part of the Redis Enterprise platform, not a separate Redis database that you manage like a client workload
- from the application's point of view, the proxy is a routing layer, not the durable data store

| Layer | What it is | What it does |
|---|---|---|
| Cluster | The management and placement plane | Creates and manages nodes, databases, failover, and capacity |
| Database | The client-facing Redis service | Exposes the endpoint that applications connect to |
| Zero-latency proxy | The routing layer in front of the database | Accepts client connections and forwards requests to the correct shard |
| Shard | A partition of the database | Stores part of the dataset and serves read/write commands |
| Replica | A copy of a shard | Provides failover and keeps the database available if the primary shard fails |

```text
Client
  |
  v
Database endpoint
  |
  v
Zero-latency proxy
  |
  +--> Primary shard 1 ---> Replica
  |
  +--> Primary shard 2 ---> Replica
```

### Database Proxy Policy

The Cluster Manager UI also lets you choose how many proxies are bound to a database. The choice affects latency, throughput, and how much proxy capacity the cluster uses.

![image](assets/images/redis_proxy_routing.avif)
Figure: Scaling out a database while using a multi-proxy policy: Clients continue to use the same database endpoint. It shows an example of a two-shard database being scaled-outinto a four-shard database. A new node is added to the cluster on the left side, containing a still inactive proxy. After the scale-out is complete, Shard 1 and Shard 2 are located in Node 1, and Shard 3 and Shard 4 are located in Node 2. Both nodes now contain active proxies. However, scaling-out does not change the way clients connect to the database, as these changes are all transparent to the clients. The databases continue to send requests to the same database endpoint as before. The proxy that handles each request forward those requests to the relevant shard.

| Proxy policy | What it means | When to use it |
|---|---|---|
| `Single` | One proxy is bound to the database. | Use for the simplest setup and the lowest resource usage. |
| `All primary shards` / `All master shards` | A proxy is bound on every node that hosts a primary/master shard. | Use for most sharded databases when you want better throughput and lower latency. |
| `All nodes` | A proxy is bound on every node in the cluster, even nodes without a shard for that database. | Use only in special cases, such as a load balancer front end. |

Practical notes:

- changing proxy policy can disconnect existing client connections
- `All primary shards` and `All master shards` are the same idea, but the UI and docs may use slightly different wording
- after node restarts, failovers, or migrations, you may need to reapply the proxy policy
- verify the active proxy policy in the Cluster Manager UI or by checking `rladmin status` / `rladmin info cluster`
- in `rladmin status`, look for the database `ENDPOINT` or `proxy_policy` field to confirm the active setting




Reference: 
https://redis.io/blog/redis-enterprise-proxy/