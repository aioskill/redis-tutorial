# Backup and Restore

## Objective

Backup and restore should protect data, preserve recovery metadata, and meet the recovery objective.

## At A Glance

| Concept | Meaning |
| --- | --- |
| Backup | Platform-managed recovery artifact |
| Restore | Bring the database back through the supported recovery flow |
| Metadata | Information Redis Enterprise needs to restore correctly |
| Validation | Prove the restored database actually works |

Use the sections below in this order:

1. understand Redis persistence terms
2. identify what Redis Enterprise backup covers
3. verify that a backup is usable
4. plan backup size, frequency, and retention
5. restore and validate the data
6. optimize recovery time

## Redis Persistence Terms

Backup planning starts with the persistence mechanisms that affect durability and recovery.

- `RDB`
  - point-in-time snapshot of the dataset
  - useful for compact backups and periodic recovery points
  - can restore faster than replaying a long write history
- `AOF`
  - append-only log of write operations
  - useful when you want finer-grained durability between snapshots
  - can increase write I/O and recovery replay time

Why this matters:

- RDB and AOF describe Redis persistence
- Redis Enterprise backup describes the supported platform recovery flow
- they are related, but not the same thing

Practical rule:

- use RDB/AOF terminology for Redis persistence behavior
- use Redis Enterprise backup terminology for the platform recovery path
- validate both against the recovery objective
- in the Redis Enterprise UI, the RDB-style choice is presented as `Snapshot`

| Term | What it means | Typical use |
| --- | --- | --- |
| `RDB` / `Snapshot` | Point-in-time dataset snapshot | Periodic backup point and fast restore base |
| `AOF` | Append-only log of write operations | Finer-grained durability between snapshots |
| Redis Enterprise backup | Platform-managed recovery artifact | Supported restore workflow for the database |

## Restore From AOF And RDB

Restore behavior depends on the format used before failure or maintenance.

| Restore type | Behavior | Tradeoff |
| --- | --- | --- |
| `AOF` | Replays write history to reconstruct the dataset | Usually latest state, but slower recovery |
| `RDB` | Loads a point-in-time snapshot | Faster restore, but may lose post-snapshot changes |

Practical rule:

- choose the persistence format first, then back it up with the Redis Enterprise workflow and test the restore path before production use

Practical note:

- if persistence is enabled, a VM restart may come back with no visible data loss because Redis Enterprise reloads durable data after service restarts
- that is not the same as a hard failure or forced data discard
- use persistence-disabled or forced-discard tests only in a disposable lab environment

## Auto Tiering Versus Eviction

Auto Tiering is different from classic key eviction.

- Auto Tiering moves warm data from RAM to flash so the database can span both tiers
- eviction removes keys when a database reaches its memory limit
- Auto Tiering keeps hot data in RAM and shifts colder data to flash
- eviction removes data according to the selected eviction policy

Practical rule:

- use Auto Tiering when the dataset must exceed RAM while staying online
- use eviction policies when you want the database to remove keys at its memory limit

## What A Redis Enterprise Backup Covers

| Included | Not automatically included |
| --- | --- |
| Database data | Operating system configuration |
| Shard placement and recovery metadata | External secrets or certificates outside Redis Enterprise |
| Supported restore path | Application runbooks |
|  | Automation scripts |

Practical rule:

- treat the database backup, recovery metadata, and application recovery checklist as one package

When you export or import through SFTP:

- the cluster must be able to reach the SFTP host
- the SFTP user must be able to read or write the destination path
- the cluster SSH public key must be accepted by the SFTP server if you use the cluster-generated key workflow

If key-based authentication is in use, the SFTP URI can omit the password and use only the username:

```text
sftp://aio@192.168.123.11:22/backup/
```

If you use password-based authentication instead, include the password in the URI and URL-encode special characters.

## Backup vs Restore vs Recovery Metadata

| Term | Meaning |
| --- | --- |
| Backup | Recovery artifact created by the platform or supported automation |
| Restore | Bring a database back from that artifact into a test or recovery environment |
| Recovery metadata | Platform data needed to restore correctly |

## What To Verify Before You Trust A Backup

Before you trust a backup, verify:

| Check | Why it matters |
| --- | --- |
| Cluster health | Backup and restore need a healthy control plane |
| Database placement | Confirms shards are where they should be |
| Shard and replica layout | Ensures the target is balanced and recoverable |
| Backup completion | Confirms the artifact was created successfully |
| Backup artifact location | Confirms the file or object exists where expected |
| Restore path | Avoids learning the workflow during an incident |
| Restored endpoint | Proves the restored database can serve traffic |

Useful inspection commands:

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
```

## Backup Size Is Not The Same As Memory Size

Administrators often ask whether a 100 GB database needs 100 GB of backup storage.

| Point | Guidance |
| --- | --- |
| Size match | No, backup size is not necessarily equal to memory size |
| Why it differs | Memory includes allocator overhead; backups serialize data differently |
| Extra space | Remote copies and staging can multiply storage use |
| Planning rule | Measure actual backup size and keep one working copy plus one retained copy |

## Backup Frequency And Retention

Choose backup frequency based on recovery objectives:

| Question | Use it to decide |
| --- | --- |
| How much data loss is acceptable? | Backup frequency / recovery point objective |
| How long can recovery take? | Restore target / recovery time objective |
| How many generations are needed? | Retention policy |
| Where are backups stored? | Failure-domain separation |

Practical rule:

- set the schedule by recovery point objective
- set the restore target by recovery time objective
- keep backups off the primary failure domain

## Restore Validation

Do not trust a backup until it has been restored in a controlled environment.

| Check | What to confirm |
| --- | --- |
| Cluster health after restore | The platform is healthy after the job |
| Database availability | The restored database is up |
| Endpoint connectivity | Clients can reach the endpoint |
| Key and data correctness | The restored data matches expectations |
| Access control | The restored database still enforces the expected model |

If the backup came from a secured database, verify the application can connect only through the intended path.

## Restore Workflow

The supported Redis Enterprise restore workflow is:

1. Open the Cluster Manager UI.
2. Go to `Databases` and select the target database or restore target.
3. Select the restore or recover action for the database.
4. Choose the backup artifact to restore.
5. Confirm the restore destination:
   - target cluster
   - target database name
   - target endpoint
6. Review the restore settings:
   - database size
   - persistence mode
   - access control settings
7. Start the restore job.
8. Wait for completion and verify the job is successful.
9. Confirm the restored endpoint is available.

Practical rule:

- restore into a test target first when possible
- keep the restore path documented before an incident
- validate endpoint, data, and access after the job completes

## Cluster Recovery From CCS

Use CCS recovery when the **cluster configuration** itself must be rebuilt.

### What CCS Recovery Does

| Step | Meaning |
| --- | --- |
| Rebuild nodes and storage | Prepare clean nodes with matching size and version |
| Mount persistent storage | Make the CCS recovery files available to the new cluster |
| Load CCS | Restore the cluster configuration from the CCS backup file |
| Create replicas and open the cluster | Bring the cluster back online |

### What You Need

- same number of nodes as the original cluster
- at least the same amount of memory
- the same Redis Enterprise version
- the same install user and paths
- clean persistent storage with the recovery files

The CCS recovery file is typically:

```text
/var/opt/redislabs/persist/ccs/ccs-redis.rdb
```

### Recovery Command

```bash
rladmin cluster recover filename /var/opt/redislabs/persist/ccs/ccs-redis.rdb node_uid 1 rack_id 5
```

### Important Distinction

- **CCS recovery** restores the cluster configuration
- **database recovery** restores the database data from backup, AOF, or RDB files

### Short Operator Flow

1. Install Redis Enterprise on clean nodes.
2. Mount the persistent storage containing `/ccs/ccs-redis.rdb`.
3. Run `rladmin cluster recover filename <ccs-file>`.
4. Wait for the cluster to open.
5. Recover the databases from their persistence files.

## Import and Export

Import/export is for controlled data movement, not disaster recovery.

| Workflow | Use it for |
| --- | --- |
| Import/export | Migrations, refreshes, seeding, and partial dataset movement |
| Backup/restore | Recovery after failure, rollback, and full environment restoration |

### Scope

- database-level import and export
- one file per shard for clustered database exports
- replace or merge behavior depends on the supported workflow

### Preferred Cases

Use import/export when:

- only part of the dataset is needed
- the target database already exists
- you want to seed or refresh a lower environment
- the goal is controlled movement rather than recovery

Use backup/restore when:

- the whole environment must be recovered after corruption or loss
- you need an exact recovery copy
- recovery evidence and retention are required

### Supported Targets

| Target | Notes |
| --- | --- |
| Amazon S3 | Common export/import storage target |
| Azure Blob Storage | Supported cloud target |
| Google Cloud Storage | Supported cloud target |
| FTP or SFTP | Useful for file transfer workflows |
| Local mount point | Must be reachable by the relevant nodes |

### Core Principles

| Check | Why it matters |
| --- | --- |
| Source and target health | Avoid moving data from or into an unhealthy database |
| Version compatibility | Prevent import/export mismatches |
| Export artifact verification | Confirm the file or object exists and is plausible |
| Encryption and access control | Protect the exported data |
| Target headroom | Keep enough memory and storage for the imported dataset |
| Production discipline | Treat imported data as production data until validated |

### SOP Flow

```mermaid
flowchart LR
    A[Check Source and Target Health] --> B[Choose Full or Partial Movement]
    B --> C[Export Data]
    C --> D[Verify Export Artifact]
    D --> E[Transfer to Target]
    E --> F[Import into Target Database]
    F --> G[Validate TTLs, Data, and Access]
```

### SOP Steps

1. Confirm source and target health and version compatibility.
2. Choose full or partial movement.
3. Export the data.
4. Verify the artifact with size, checksum, and naming.
5. Transfer the export to the target location.
6. Import into the target database.
7. Validate TTLs, data, endpoint access, and access control.

### Import And Export Lab

#### Objective

Plan a controlled Redis Enterprise data migration.

#### Prerequisites

- Source and target Redis Enterprise environments
- Cluster Manager UI access on `8443`
- `rladmin` and `redis-cli`
- A defined source and target scope

#### Setup

1. Confirm connectivity, source/target IDs, movement scope, and target capacity.

#### Verification

```text
rladmin status
rladmin info cluster
rladmin status databases
rladmin status shards
redis-cli -h <source-db-endpoint> -p <db-port> PING
redis-cli -h <target-db-endpoint> -p <db-port> PING
```

#### Diagnostics

- verify the source database owns the keys or namespace you plan to move
- verify the target database has enough memory and storage headroom
- confirm TTL and namespace handling before exporting
- confirm whether the import should replace or merge data

#### Tasks

| # | Task |
| --- | --- |
| 1 | Identify the source and target versions |
| 2 | Define the export method |
| 3 | Define TTL handling |
| 4 | Check target capacity |
| 5 | Define validation checks after import |

#### Deliverable

A migration checklist covering export, import, capacity, TTL handling, and validation.

#### Success Criteria

| Check | Expectation |
| --- | --- |
| Placement and capacity | Source and target are ready |
| Compatibility | Versions and workflow are compatible |
| Validation | Imported data can be checked |
| Scope | The move is not treated as recovery |

#### Validate The Imported Database

After import, confirm:

- the endpoint is reachable
- the expected keys exist
- TTLs are preserved where expected
- the application can read the data
- database health is acceptable

Example validation:

```text
redis-cli -h <db-endpoint> -p <db-port> PING
redis-cli -h <db-endpoint> -p <db-port> DBSIZE
redis-cli -h <db-endpoint> -p <db-port> TTL <sample-key>
```

#### Full Vs Partial Data Movement

| Type | When to use it |
| --- | --- |
| Full movement | Moving an entire database or refreshing an environment |
| Partial movement | Moving one tenant, namespace, or selected reference data |

Practical note:

- partial movement needs stricter namespace planning and validation than full movement

#### Common Risks

- export succeeded but the artifact was never verified
- import ran against the wrong target database
- partial import overwrote unrelated keys
- TTLs or application metadata were not preserved as expected
- source and target versions were not checked before the move

## Backup Lab

### Objective

Validate backup, restore, and recovery paths.

### Prerequisites

- A Redis Enterprise test cluster
- Cluster Manager UI access on `8443`
- `rladmin` and `redis-cli`
- A backup artifact or recovery workflow to validate
- Reuse the Chapter 3 lab cluster only if it is safe for backup testing

### Setup

1. Confirm the source, target, and backup path.
2. Confirm the cluster, database placement, and shard layout are healthy.
3. Capture the current status.

   ```text
   rladmin status
   rladmin info cluster
   rladmin status databases
   rladmin status shards
   ```

### Optional: Prepare An SFTP Export Target

Use this when you want to export or import a backup file through SFTP.

1. On the SFTP server, create a writable directory:

   ```bash
   sudo mkdir -p /backup
   sudo chown aio:aio /backup
   sudo chmod 750 /backup
   ```

2. In the Redis Enterprise UI, open `Cluster > Security > Certificates`.
3. Expand `Cluster SSH Public Key`.
4. Copy the cluster SSH public key to the SFTP server user account.
5. Add the public key to `~aio/.ssh/authorized_keys`.
6. Verify the user can log in with SFTP:

   ```bash
   sftp aio@192.168.123.11
   ```

7. Use the SFTP URI format:

   ```text
   sftp://aio@192.168.123.11:22/backup/
   ```

   Exporter uses the private key based authentication to transfer file over sftp. 
   The public can be found Cluster -> Security -> SSH Configuration

Expected result:

- cluster key accepted
- `/backup/` writable by `aio`
- Redis Enterprise can reach the target

If access fails, check the cluster SSH key, folder permissions, manual SFTP login, and URI path.

### Configure Persistence

1. Open the Cluster Manager UI.
2. Go to `Databases` and select the database you will test.
3. Select `Configuration` and then `Edit`.
4. Expand `Durability`.
5. In `Persistence`, choose the mode that matches the use case:
   - `Append-only file (AOF) - fsync every write` for maximum durability
   - `Append-only file (AOF) - fsync every 1 sec` for a balance of durability and performance
   - `Snapshot, every 1 hour` for frequent RDB-style snapshots
   - `Snapshot, every 6 hours` for periodic RDB-style snapshots
   - `Snapshot, every 12 hours` for lower-frequency RDB-style snapshots
   - `None` only when the dataset is disposable
6. Select `Save`.
7. Record the persistence mode in your lab notes.

Expected result:

- persistence matches the recovery goal
- AOF covers finer-grained durability
- snapshot mode covers periodic point-in-time recovery
- `Snapshot` is the Redis Enterprise label for RDB-style persistence

### Configure Backup

1. Open the Cluster Manager UI.
2. Go to `Databases` and select the database you will test.
3. Select `Configuration` and then `Edit`.
4. Expand `Durability`.
5. In `Scheduled backup`, select `Add backup path`.
6. Enter the backup destination details for the supported storage type.
7. Set the backup interval and start time if your policy requires it.
8. Select `Save`.

Expected result:

- backup path saved
- schedule matches the recovery point objective
- storage location is reachable

### Take An On-Demand Backup

1. Open the Cluster Manager UI.
2. Go to `Databases` and select the database you will test.
3. Select the backup or export action for the database.
4. Confirm the backup destination.
5. Start the backup and wait for it to complete.
6. Record the backup timestamp and location.

Expected result:

- backup completes
- artifact exists
- timestamp recorded

### Verification

Confirm the recovery state before restore:

```text
rladmin recover list
rladmin status
redis-cli -h <db-endpoint> -p <db-port> PING
```

### Diagnostics

- artifact exists and is plausible
- target storage permissions are correct
- restore target uses the expected Redis Enterprise version
- `rladmin recover list` shows the expected state

### db1 To db2 Restore Exercise

Use this exercise to validate the backup-and-restore path end to end.

#### Step 1: Take A Backup From `db1`

1. Open the Cluster Manager UI.
2. Go to `Databases`.
3. Select `db1`.
4. Use the database export or backup action available in your Redis Enterprise version.
5. Create an on-demand backup.
6. Record the backup location and timestamp.

Expected result:

- backup completes
- artifact is available
- timestamp is recorded

#### Step 2: Create The Target Database `db2`

1. Open the Cluster Manager UI.
2. Go to `Databases`.
3. Select `Create database`.
4. Create a database named `db2`.
5. Make sure the target version and memory size are compatible with `db1`.

Expected result:

- `db2` is created
- endpoint is available

#### Step 3: Restore The Backup Into `db2`

1. Open the Cluster Manager UI.
2. Go to `Databases`.
3. Select `db2`.
4. Open `Configuration`.
5. Open the additional actions menu.
6. Select `Import`.
7. Choose the backup artifact taken from `db1`.
8. Start the import into `db2`.
9. Wait for the import to complete.

Result:

- import completes
- `db2` matches the backup
- `db1` is unchanged

#### Step 4: Verify The Restore

Run the validation commands against the `db2` endpoint:

```text
redis-cli -h <db2-endpoint> -p <db2-port> PING
redis-cli -h <db2-endpoint> -p <db2-port> DBSIZE
redis-cli -h <db2-endpoint> -p <db2-port> HGETALL user:profile:1
```

## Optimizing Recovery Time

| Action | Effect |
| --- | --- |
| Keep dataset size under control | Shorter backup and restore windows |
| Reduce avoidable fragmentation | Less wasted memory and cleaner recovery behavior |
| Store backups on performant storage | Faster transfer and restore reads |
| Test restore regularly | Confirms the backup actually works |
| Document the exact restore path | Reduces incident-time confusion |

Practical note:

- a fast backup is not enough if the restore is untested
- the real quality measure is how quickly the backup can be restored and validated

## What A Good Backup Program Looks Like

| Program property | What it should do |
| --- | --- |
| Scheduled backups | Create backups on a schedule |
| Storage | Store them in the right place |
| Verification | Verify the artifact exists |
| Restore testing | Restore them in test |
| Access validation | Validate application access after restore |
| Recovery tracking | Record how long recovery takes |
| Retention | Keep only the backup generations required by policy |

## Summary

In Redis Enterprise:

- backup means a platform-managed recovery artifact
- restore means bringing the database back through the supported recovery workflow
- metadata matters as much as the payload
- restore testing is mandatory
- storage planning must account for both data and recovery copies

The goal is not just to create backups. The goal is to prove that a backup can restore a working database within the recovery objective.
