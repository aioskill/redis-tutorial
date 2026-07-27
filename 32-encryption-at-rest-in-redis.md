# Encryption at Rest in Redis

## Purpose

This chapter explains how to protect Redis data when it is stored on disk or in backups.

## Scope

Core Redis deployments do not typically provide a built-in database-content encryption feature for at-rest data in the same way that transport TLS protects traffic in transit.

In practice, at-rest protection is usually provided by:

- encrypted disks or volumes
- operating-system or storage-layer encryption
- encrypted backup storage
- managed platform encryption features

This chapter focuses on the operational decisions an administrator must make.

## What At-Rest Encryption Covers

At-rest protection matters for:

- RDB snapshot files
- AOF files
- backup copies
- exported data files
- any temporary file that contains persisted Redis content

Example target:

- If someone gains access to the underlying storage, the data should still not be readable without the proper keys or decryption controls.

## Common At-Rest Protection Models

### Encrypted Disks or Volumes

The simplest deployment model is to place Redis persistence files on an encrypted disk or volume.

Typical use:

- local SSD encryption
- block device encryption
- VM disk encryption
- cloud volume encryption

Why this fits:

- Redis writes data to a location that is protected by the storage layer
- the Redis process does not need to manage encryption keys directly

### Encrypted Backup Storage

Backups should remain encrypted after they leave the node.

Practical examples:

- encrypted object storage
- encrypted backup repository
- encrypted archive copies stored off-host

Why this fits:

- backups are often copied to a different machine or region
- encryption prevents accidental exposure if backup access is broader than Redis access

### Platform-Managed Encryption

In managed Redis platforms, encryption at rest may be handled by the platform or underlying infrastructure.

Practical note:

- Follow the platform's documented key-management and compliance model.
- Do not assume that a TLS-enabled Redis deployment is also encrypted at rest.

## What Redis Administrators Must Decide

Before enabling a Redis deployment in production, decide:

1. Where persistence files will live.
2. Whether the storage layer is encrypted.
3. Whether backups are encrypted after export.
4. Who controls the encryption keys.
5. How keys are rotated and audited.
6. How restore procedures will work if the storage or backup is encrypted.

## Key Management Considerations

At-rest encryption is only as good as the key-management model.

Practical guidance:

- Use a centralized key-management system when policy requires it.
- Separate key administration from ordinary Redis operations when possible.
- Document how key rotation affects restore and disaster recovery.
- Verify that the backup or restore workflow can still work after key rotation.

Example target:

- The operations team should be able to restore encrypted data without improvising the key process during an incident.

## Operational Workflow

### Step 1: Choose the Storage Model

- encrypted local disk
- encrypted cloud volume
- encrypted backup path
- platform-managed encryption

### Step 2: Place Redis Persistence Files on Protected Storage

Make sure the configured `dir` path and backup destination are on the encrypted storage tier.

### Step 3: Encrypt Backup Copies

If backups are copied off-host, encrypt them before or during transfer as required by policy.

### Step 4: Test Restore

Verify that an encrypted backup can be restored in a clean test environment.

### Step 5: Validate Access Controls

Confirm that only approved operators and services can access the storage or backup location.

## What At-Rest Encryption Does Not Replace

At-rest encryption does not replace:

- TLS in transit
- ACLs and authentication
- secure file permissions
- network segmentation
- proper backup retention

## Common Mistakes

- assuming TLS also protects stored data
- storing backups in an unencrypted shared location
- not testing restore after encryption changes
- ignoring key rotation in disaster recovery planning
- relying on file permissions alone as the only protection

## Verification Checklist

After implementing at-rest protection:

- confirm persistence files are on the intended encrypted storage
- confirm backups are encrypted where required
- confirm restore still works in a controlled test
- confirm key ownership and rotation steps are documented
- confirm audit and access requirements are met

## Summary

Redis at-rest protection is usually implemented by the storage or platform layer, not by a special Redis command.

The administrator's job is to ensure:

- persistence files are stored on protected storage
- backups remain encrypted
- key management is documented and testable
- restore procedures still work during an incident
