# Understanding the Redis Architecture

## Core Architecture

At its core, Redis processes commands in memory and traditionally uses a single-threaded command execution model for most operations. This simplifies concurrency control while providing excellent throughput for many workloads.

## Main Components

### High-Level Architecture

```mermaid
flowchart LR
    App[Applications and Clients] --> Redis[Redis Primary]
    Redis --> Memory[In-Memory Dataset]
    Redis --> RDB[RDB Snapshots]
    Redis --> AOF[AOF Log]
    Redis --> Replica1[Replica Node 1]
    Redis --> Replica2[Replica Node 2]
    Sentinel[Sentinel or Cluster Control] --- Redis
    Sentinel --- Replica1
    Sentinel --- Replica2
```

### Client

Applications connect to Redis over TCP using a Redis client library or command-line tools.

### Redis Server

The server manages keys, values, memory, persistence, replication, and command execution.

### Persistence Layer

Redis supports:

- RDB snapshots for periodic point-in-time saves
- AOF for append-only durability
- A combination of both in some environments

### Replication

Replica nodes receive data from a primary node and can be used for redundancy and read scaling.

### Sentinel or Cluster

- Sentinel provides monitoring, failover, and primary election for non-clustered Redis.
- Redis Cluster provides horizontal partitioning using hash slots and supports scaling across nodes.

## Redis Cluster Concepts

- Data is distributed across 16384 hash slots.
- Each shard owns a subset of slots.
- Replicas provide failover within each shard group.
- Clients must support redirection responses such as `MOVED` and `ASK`.

## Request Flow

### Command Flow

```mermaid
sequenceDiagram
    participant C as Client
    participant R as Redis Server
    participant P as Persistence
    C->>R: Send command
    R->>R: Validate and execute
    R-->>C: Return result
    R->>P: Update RDB or AOF state if enabled
```

1. The client connects to Redis.
2. The client sends a command.
3. Redis validates and executes the command.
4. The result is returned to the client.
5. If persistence is enabled, Redis also updates snapshot or AOF state based on configuration.

## High Availability Model

High availability is typically achieved using:

- Primary-replica replication
- Automatic failover
- Multi-node cluster topology
- Proper monitoring and alerting

## Architectural Considerations

- Memory usage and eviction strategy
- Persistence durability requirements
- Cross-node traffic in cluster mode
- Latency introduced by replication or storage
- Operational recovery procedures

## Summary

Redis architecture is simple at the command level but requires careful planning around memory, persistence, replication, and cluster topology for production use.
