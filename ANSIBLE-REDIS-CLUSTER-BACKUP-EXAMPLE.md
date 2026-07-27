# Ansible Example: Redis Cluster Backup

This document provides a sample Ansible playbook for orchestrating Redis cluster backups from replica nodes.

## Purpose

Use Ansible when you want a repeatable way to:

- trigger `BGSAVE` on one backup source per shard
- wait for snapshot completion
- copy the RDB file to a staging location
- record a checksum
- optionally upload the backup to S3

## Files

- Playbook: [`examples/ansible/backup_redis_cluster.yml`](/home/aio/training/redisdocs/examples/ansible/backup_redis_cluster.yml)
- Inventory example: [`examples/ansible/inventory.ini`](/home/aio/training/redisdocs/examples/ansible/inventory.ini)

## Assumptions

The sample playbook assumes:

- one replica node per shard is targeted
- `redis-cli` is available on the target hosts
- the Redis data directory and `dump.rdb` path are known
- AWS CLI is installed if S3 upload is enabled
- privilege escalation is available for file copy into backup staging paths

## How It Works

The playbook performs these steps on each target host:

1. Ensure a backup directory exists.
2. Trigger `BGSAVE`.
3. Poll `INFO persistence` until:
   - `rdb_bgsave_in_progress:0`
   - `rdb_last_bgsave_status:ok`
4. Copy `dump.rdb` into a dated backup path.
5. Generate a SHA-256 checksum.
6. Optionally upload the file to S3.

## Example Run

```text
ansible-playbook -i examples/ansible/inventory.ini examples/ansible/backup_redis_cluster.yml
```

## Variables to Review

Important playbook variables:

- `redis_host`
- `redis_port`
- `backup_root`
- `redis_data_dir`
- `redis_dbfilename`
- `s3_bucket_path`
- `upload_to_s3`

Administrator recommendation:

- Review these values before production use.
- In real environments, move secrets and environment-specific values into `group_vars`, vault, or CI/CD secrets.

## What This Example Does Not Do

This sample is intentionally small. It does not:

- auto-discover cluster topology
- choose replicas dynamically
- back up configuration files
- verify remote object checksum after upload
- restore the backup
- perform cluster-wide reconciliation

Those steps should be added to match the SOP and the environment's operational policy.

## Practical Recommendation

Use this playbook as a starting point, not as a production-ready drop-in.

For production use, extend it to:

- target one approved backup source per shard
- capture config files alongside `dump.rdb`
- write structured backup metadata
- verify the S3 object exists after upload
- integrate restore testing and reconciliation into a separate workflow
