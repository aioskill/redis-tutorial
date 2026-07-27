# Chapter 23 Lab: Handling Database ACLs in Redis Enterprise

## Objective

Design a simple Redis Enterprise ACL model using least privilege.

## Prerequisites

- Access to a Redis Enterprise database endpoint that supports ACLs
- A Redis Enterprise database endpoint where you can define local ACL users in the Cluster Manager UI or REST API and test command permissions
- Chapter 21 already covers LDAP and built-in authentication; this lab starts at database ACL authorization

## Setup

1. Confirm the Redis Enterprise environment supports ACLs.
2. Confirm you have permission to create test users and delete them afterward.
   Note: on Redis Enterprise, create and delete database ACL users in the UI or REST API, then verify them with `redis-cli`.
3. Decide the names of your application, read-only, and operations users before creating them.
4. Capture the current ACL state before making changes.

   ```text
   redis-cli ACL LIST
   redis-cli ACL USERS
   redis-cli ACL GETUSER default
   ```

## Verification

Check the current ACL state before starting:

```text
redis-cli ACL LIST
redis-cli ACL USERS
redis-cli ACL GETUSER default
```

## Diagnostics

If an ACL test fails unexpectedly:

- verify you authenticated with the intended username
- verify the key pattern matches the test key
- confirm the command you tested is actually allowed for that role
- confirm you are connected to the intended database endpoint

## Tasks

1. Define an application user with limited command access in the UI.
2. Define a read-only user in the UI.
3. Define an operations user with broader maintenance rights in the UI.
4. Test that each user can perform only the expected commands.
5. Record one example of an access denial that proves the restriction works.

6. Include the ACL policy values you applied in the UI, for example:

   ```text
   lab-ro: user name `lab-ro`, password `ReadOnlyPass123`, keys `lab:*`, commands `+@read -@write`
   lab-app: user name `lab-app`, password `AppPass123`, keys `app:*`, commands `+@all -FLUSHALL -FLUSHDB`
   lab-ops: user name `lab-ops`, password `OpsPass123`, keys `*`, commands `+@admin +@read +@write`
   ```

7. Include at least one positive and one negative login test:

   ```text
   redis-cli --user lab-ro --pass ReadOnlyPass123 PING
   redis-cli --user lab-ro --pass ReadOnlyPass123 SET lab:test "x"
   ```

8. Verify the defined users from the database endpoint:

   ```text
   redis-cli ACL LIST
   redis-cli ACL USERS
   redis-cli ACL GETUSER lab-ro
   redis-cli ACL GETUSER lab-app
   redis-cli ACL GETUSER lab-ops
   redis-cli ACL WHOAMI
   redis-cli ACL DRYRUN lab-ro PING
   redis-cli ACL DRYRUN lab-ro SET lab:test x
   redis-cli ACL DRYRUN lab-app SET app:one ok
   redis-cli ACL DRYRUN lab-app FLUSHALL
   redis-cli ACL DRYRUN lab-ops INFO
   redis-cli ACL DRYRUN lab-ops CONFIG SET maxmemory 1gb
   ```

## Deliverable

Submit:

- User roles
- Intended permissions
- Test results

## Success Criteria

The learner can separate access by role and verify that unauthorized actions are blocked.
