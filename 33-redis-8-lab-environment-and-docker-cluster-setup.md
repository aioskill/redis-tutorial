# Redis 8 Lab Environment and Docker Cluster Setup

## Purpose

This chapter standardizes the classroom and lab environment used throughout the course.

It explains:

- the expected Redis version
- supported Linux family assumptions
- the Docker-based lab pattern
- a simple Redis 8 cluster setup model for training

## Scope

Use this chapter as the reference when you need to align lab machines, containerized environments, and student exercises.

The standard classroom assumptions are:

- Redis version 8
- Linux family systems such as Ubuntu or CentOS/RHEL-style hosts
- a three-node cluster for the lab environment
- Docker-based cluster variants when instructors want container labs

## Standard Lab Layout

Typical classroom setups use:

- three nodes for the core lab
- one host for management or tooling when needed
- Docker containers when a short-lived cluster is easier to reset than VMs

Example target:

- Every student should be able to start from the same documented base environment without guessing the Redis version or host layout.

## Recommended Lab Assumptions

- Use Redis 8 for all current lab examples unless a chapter explicitly says otherwise.
- Use the same basic Linux family across the class where possible.
- Keep the hostnames or container names predictable.
- Document whether the lab uses bare metal, VM, or Docker before the exercise starts.

## Docker-Based Redis 8 Cluster Setup

The Docker pattern is useful when you want a reproducible training cluster.

### Example Cluster Topology

```mermaid
flowchart LR
    A[Node 1] --> B[Node 2]
    B --> C[Node 3]
    A --> C
```

### Example Docker Compose Model

Use the approved Redis 8 image for your environment.

```yaml
services:
  redis1:
    image: redis:8
    container_name: redis1
    command: ["redis-server", "--port", "6379", "--cluster-enabled", "yes", "--cluster-config-file", "nodes.conf", "--cluster-node-timeout", "5000", "--appendonly", "yes"]
    ports:
      - "6379:6379"

  redis2:
    image: redis:8
    container_name: redis2
    command: ["redis-server", "--port", "6379", "--cluster-enabled", "yes", "--cluster-config-file", "nodes.conf", "--cluster-node-timeout", "5000", "--appendonly", "yes"]
    ports:
      - "6380:6379"

  redis3:
    image: redis:8
    container_name: redis3
    command: ["redis-server", "--port", "6379", "--cluster-enabled", "yes", "--cluster-config-file", "nodes.conf", "--cluster-node-timeout", "5000", "--appendonly", "yes"]
    ports:
      - "6381:6379"
```

Practical note:

- The exact image tag may vary by the approved course environment.
- Use the training-approved Redis 8 image if the default registry tag is different.

### Create the Cluster

After the containers are running, create the cluster with a supported cluster-create flow.

Example:

```text
redis-cli --cluster create \
  127.0.0.1:6379 \
  127.0.0.1:6380 \
  127.0.0.1:6381 \
  --cluster-replicas 0
```

Practical note:

- For a true replica-based training topology, expand the cluster to the required node count and create primary/replica pairs.
- The command above is a minimal starter pattern for a small lab cluster and should be adapted to the instructor's intended topology.

## How the Lab Environment Is Used

The lab environment should support:

- Redis CLI command practice
- cluster setup and validation
- backup and restore demonstrations
- monitoring and alerting exercises
- application integration exercises

## What Instructors Should Document

Before class starts, document:

1. Which Redis 8 image or package is approved.
2. Which hostnames or container names the students should use.
3. Which ports are exposed.
4. Whether TLS and ACL are enabled.
5. Whether the cluster uses VMs, Docker, or both.
6. Whether the lab is standalone or clustered for each exercise.

## Common Lab Mistakes

- mixing Redis 5 and Redis 8 examples in the same exercise
- not telling students whether they should use VMs or containers
- using unclear hostnames or container names
- forgetting to document the exposed ports
- assuming the cluster topology is obvious without a diagram

## Summary

This chapter standardizes the Redis 8 lab environment so students and instructors start from the same assumptions.

It is especially useful when running:

- Docker-based clusters
- VM-based classroom labs
- mixed environments where the same exercise must work on multiple host types

