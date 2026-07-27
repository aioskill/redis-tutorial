# Data Encryption and TLS Certificates in Redis Enterprise

## Purpose

Encryption protects Redis Enterprise communications between clients, the Cluster Manager UI, cluster nodes, database endpoints, replicas, and backups.

## Scope

This chapter focuses on Redis Enterprise encryption for:

- the Cluster Manager UI
- command-line and REST API access
- database client traffic
- internode communication
- replication and discovery service traffic
- data at rest and private keys on disk

At-rest encryption and key management are included at a policy level. The exact storage implementation depends on the operating system, storage platform, and organizational security requirements.

## Encryption in Transit

Redis Enterprise Software uses TLS to secure communication in the following paths:

- Cluster Manager UI
- command-line utilities such as `rladmin` and `redis-cli`
- REST API
- communication between cluster nodes
- client traffic to database endpoints
- replication and other internode data paths

### What to Protect

- Client-to-database traffic
  Recommendation: Use TLS for application connections to the database endpoint in production.
- Control plane traffic
  Recommendation: Protect the Cluster Manager UI and administrative API with HTTPS and strong TLS settings.
- Internode traffic
  Recommendation: Encrypt communication between nodes, especially when the cluster spans shared or untrusted networks.
- Replication and sync traffic
  Recommendation: Encrypt traffic between shards and replicas so failover paths are also protected.

### TLS Policy

Redis Enterprise lets you configure minimum TLS protocol versions for the control plane, data plane, and discovery service.

Useful administrative examples:

```text
rladmin cluster config min_control_TLS_version 1.2
rladmin cluster config min_data_TLS_version 1.2
```

You can also use the Cluster Manager UI:

- Go to `Cluster > Security > TLS`
- Choose the minimum TLS version for cluster connections and database connections
- Save the configuration

Practical note:

- If you raise the minimum TLS version, older clients must support that version or they will not connect.

### Client Validation Example

Use a TLS-enabled database endpoint for validation:

```text
redis-cli --tls --cacert /path/to/ca.crt -h <db-endpoint> -p <db-port> PING
redis-cli --tls --cacert /path/to/ca.crt -h <db-endpoint> -p <db-port> INFO server
```

Example target:

- `PING` succeeds over TLS
- the server certificate chain validates successfully
- the client is using the expected database endpoint and port

## Encryption at Rest

Data at rest should be protected by encrypting the storage layer that holds Redis Enterprise data and by securing private keys on disk.

Common at-rest protections include:

- filesystem encryption on the host or storage layer
  Recommendation: Use the operating system or storage platform to encrypt disks, volumes, or snapshots before or alongside Redis Enterprise deployment.
- encrypted backup storage
  Recommendation: Keep exported backups and copied artifacts encrypted wherever they are stored or transported.
- private key encryption
  Recommendation: Protect certificate private keys using filesystem permissions and, where required, PEM encryption.

Practical note:

- Redis Enterprise protects data in memory and in transit through the cluster architecture, but the storage layer still needs to meet your organization’s encryption requirements.

## Certificate Management

Certificate management in Redis Enterprise is usually done through the Cluster Manager UI, `rladmin`, or the REST API.

Operational guidance:

- Use trusted certificates
  Recommendation: Use certificates issued by an approved internal or external certificate authority.
- Track expiration dates
  Recommendation: Alert well before expiry so renewal never becomes an outage trigger.
- Rotate certificates as a planned change
  Recommendation: Replace certificates before they expire and validate each change before proceeding to the next node or service.
- Validate the trust chain
  Recommendation: Confirm that clients and peer nodes trust the issuing CA before production rollout.

The UI path typically used for certificate work is:

- `Cluster > Security > Certificates`

Do not manually overwrite cluster-managed certificate files unless the Redis documentation for your specific maintenance task explicitly says to do so.

## Certificate Setup Guide

The exact certificate workflow depends on whether you are protecting the control plane, the data plane, or both.

The operating model is the same:

1. Install the correct CA chain and certificate materials.
2. Apply them through the Cluster Manager UI, `rladmin`, or the REST API.
3. Validate TLS connectivity from the admin side and the client side.
4. Confirm the cluster remains healthy after the change.

### Typical Certificate Assets

- server certificate file, for example `redis.crt`
- server private key file, for example `redis.key`
- CA certificate or trust chain file, for example `ca.crt`

Practical recommendation:

- Use a certificate whose hostnames or subject alternative names match the endpoints and services that clients use.
- Keep private keys readable only by the administrators and services that need them.

### Example Validation Workflow

1. Confirm the certificate subject and validity dates.
2. Apply the certificate update through the supported cluster workflow.
3. Restart or refresh the affected service if required by the change.
4. Validate the Cluster Manager UI on `8443`.
5. Validate the database endpoint with `redis-cli --tls`.

Example commands:

```text
openssl x509 -in /path/to/redis.crt -noout -subject -issuer -dates
openssl verify -CAfile /path/to/ca.crt /path/to/redis.crt
redis-cli --tls --cacert /path/to/ca.crt -h <db-endpoint> -p <db-port> PING
```

## Certificate Replacement Guide

Certificate replacement should be handled as a planned change, not as a last-minute expiry event.

The safest model is:

- deploy the replacement certificate first
- verify the certificate contents before changing production traffic
- replace one service or node at a time where the platform allows rolling change
- validate client and internode traffic after each step

### Before Replacing an Existing Certificate

1. Confirm the new certificate matches the hostnames and trust model.
2. Confirm the certificate has enough validity remaining for the planned rollout window.
3. Confirm the CA chain required by clients and peer nodes is present.
4. Back up the existing certificate materials and configuration records.
5. In a cluster, plan a rolling replacement so you can verify each step.

Example verification commands:

```text
openssl x509 -in /path/to/new/redis.crt -noout -subject -issuer -dates
openssl verify -CAfile /path/to/ca.crt /path/to/new/redis.crt
redis-cli --tls --cacert /path/to/ca.crt -h <db-endpoint> -p <db-port> INFO server
```

### Rolling Replacement Approach

Use this sequence:

1. Replace or update the certificate for a non-critical path first when possible.
2. Validate TLS connectivity.
3. Replace the next dependent component.
4. Recheck database availability and cluster health.
5. Continue until the rollout is complete.

Example target:

- The Cluster Manager UI remains reachable.
- Database clients continue to connect with TLS.
- The cluster stays healthy throughout the rollout.

## Client-Side Encryption in Use

Redis Enterprise also supports client-side encryption for data that applications encrypt before storing.

Use client-side encryption when:

- your policy requires data to be encrypted before it reaches the database
- you need an additional layer beyond transport and storage encryption

Keep in mind:

- encrypted values may limit operations such as comparisons, increments, and search
- client-side encryption adds complexity and should be justified by policy or threat model

## Summary

In Redis Enterprise, encryption should cover the full path:

- the Cluster Manager UI
- administrative tools
- database endpoints
- internode and replication traffic
- data stored on disk
- private keys and backup artifacts

The main operational goal is simple: clients and administrators should only use supported TLS and certificate workflows, and the cluster should stay healthy after every change.
