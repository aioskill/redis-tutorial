# Handling Database ACLs and Access Verification in Redis Enterprise

## What ACLs Provide

Redis Enterprise uses Redis ACLs at the database level to define what commands or key patterns an authenticated user can access.

## Scope

This chapter focuses on practical Redis Enterprise database ACL administration only:

- designing database-local users
- creating and updating ACL users for database access
- verifying allowed and denied access
- saving and maintaining ACL changes safely

Note:

- The database ACL examples in this chapter require a Redis 6+ compatible database endpoint with ACL support.
- LDAP authentication, cluster sign-in, and built-in user-to-role mapping are covered in Chapter 21.
- This chapter starts after authentication and focuses on what an authenticated database user can do.
- Redis Enterprise database endpoints allow ACL inspection and `ACL DRYRUN` validation from `redis-cli`, but ACL user creation and deletion are done through the Cluster Manager UI or REST API.

## Benefits

- Stronger security than a shared password model
- Separation of duties
- Better auditing and operational control
- Safer application-specific access patterns

## ACL Design Principles

### ACL Role Model

```mermaid
flowchart LR
    Admin[Admin User] --> Full[Administrative Commands]
    App[Application User] --> AppScope[Limited App Commands and Keys]
    Read[Read Only User] --> ReadScope[Read Commands Only]
    Ops[Operations User] --> OpsScope[Maintenance Commands]
```

- Create separate users for applications and administrators
- Grant only required commands
  Recommendation: Start with the minimum command set and expand only when a real need is confirmed.
- Restrict key access where possible
  Recommendation: Use key patterns or scoped access rules so one application cannot affect unrelated data.
- Disable dangerous commands for non-admin users
  Recommendation: Reserve administrative or destructive commands for tightly controlled operational roles.

## Example Policy Model

- Read-only user for reporting
  Recommendation: Allow only read commands and only on the keys needed for reporting.
- Application user with limited write access
  Recommendation: Scope command and key access to that application's own dataset.
- Operations user for maintenance commands
  Recommendation: Permit required diagnostic and maintenance actions without giving unrestricted superuser access.
- Emergency administrator account with strong controls
  Recommendation: Protect it with strong secrets, limited distribution, and mandatory audit review after use.

## Administrator Guide: Create ACL Users and Verify Access

This section provides a practical runbook for creating database ACL users and verifying that their access matches the intended security policy.

The safest model is:

- create separate users by role
- grant only the commands and key patterns each role needs
- test both successful and denied actions
- save the ACL configuration after validation

## ACL Building Blocks

Common ACL elements include:

- `on` or `off`
  Meaning: enable or disable the user
- `><password>`
  Meaning: set a password for the user
- `~pattern`
  Meaning: allow access to matching keys
- `+@category`
  Meaning: allow a command category
- `+command`
  Meaning: allow a specific command
- `-@category` or `-command`
  Meaning: explicitly remove access

Example interpretation:

- `~app1:*` limits the user to keys that begin with `app1:`
- `+@read` allows read-category commands
- `-flushall` explicitly blocks a dangerous command

Redis Enterprise note:

- Use these ACL rules when you define the database user in the Cluster Manager UI or REST API.
- Do not expect `ACL SETUSER` or `ACL DELUSER` to work directly on a Redis Enterprise database endpoint.

### Step 1: Inspect Existing ACL Configuration

Administrative commands:

```text
redis-cli ACL LIST
redis-cli ACL USERS
redis-cli ACL GETUSER default
```

Practical recommendation:

- Review the existing users before adding new ones so naming, role boundaries, and command scopes remain consistent.

### Step 2: Define a Read-Only User

Example use case:

- reporting service
- dashboard queries
- operational read access without write permissions

Meaning:

- user name: `reporting`
- password: `StrongReportingPassword123`
- keys: `report:*`
- commands: `+@read -@write -@dangerous`

Practical note:

- Create or update the user in the Redis Enterprise UI or REST API, then verify it with the commands below.

### Step 3: Define an Application User with Scoped Write Access

Example use case:

- one application needs read and write access only to its own key prefix

Meaning:

- user name: `appuser`
- password: `StrongAppPassword123`
- keys: `app1:*`
- commands: `+@read +@write -@dangerous -flushall -flushdb`

Example note:

- If the application does not need all write-category commands, replace `+@write` with a smaller list such as `+get +set +del +expire`.

Practical note:

- Create or update the user in the Redis Enterprise UI or REST API, then verify it with the commands below.

### Step 4: Define an Operations User

Example use case:

- operations staff need diagnostic commands but should not have unrestricted administrative access

Practical recommendation:

- Give operations staff the smallest useful maintenance set first, then expand only when an operational gap is confirmed.

Example policy:

- user name: `opsuser`
- password: `StrongOpsPassword123`
- keys: `*`
- commands: `+ping +info +config|get +slowlog|get +slowlog|len +client|list -config|set -@dangerous`

Practical note:

- Create or update the user in the Redis Enterprise UI or REST API, then verify it with `ACL GETUSER` and `ACL DRYRUN`.

### Step 5: Define an Administrative User

Example use case:

- tightly controlled administrative account for trusted operators

Practical recommendation:

- Use a small number of admin users, store the secret in an approved secret-management system, and rotate it under formal control.

Example policy:

- user name: `redisadmin`
- password: `VeryStrongAdminPassword123`
- keys: `*`
- commands: `+@all`

Practical note:

- Create or update the user in the Redis Enterprise UI or REST API, then verify it with `ACL GETUSER`.

### Step 6: Review the Created User

Administrative commands:

```text
redis-cli ACL GETUSER reporting
redis-cli ACL GETUSER appuser
redis-cli ACL GETUSER opsuser
redis-cli ACL GETUSER redisadmin
```

What to verify:

- the user is `on`
- the expected key patterns are present
- the intended command categories or commands are present
- unexpected commands are not allowed

Additional validation:

```text
redis-cli ACL DRYRUN reporting PING
redis-cli ACL DRYRUN reporting SET report:daily value
redis-cli ACL DRYRUN appuser SET app1:session:100 ok
redis-cli ACL DRYRUN appuser FLUSHALL
redis-cli ACL DRYRUN opsuser INFO
redis-cli ACL DRYRUN opsuser CONFIG SET maxmemory 1gb
```

Expected result:

- the allowed command tests should return `OK`
- the denied command tests should return an error

### Step 7: Verify Allowed Access

Use `redis-cli --user` and `--pass` to authenticate as each role.

Alternative form:

```text
redis-cli
AUTH <username> <password>
ACL WHOAMI
```

Practical note:

- `ACL WHOAMI` is useful during testing because it confirms which authenticated user Redis believes is active.

### Example: Verify Read-Only User

```text
redis-cli --user reporting --pass StrongReportingPassword123 GET report:daily
redis-cli --user reporting --pass StrongReportingPassword123 SET report:daily value
```

Expected result:

- `GET` should succeed if the key exists
- `SET` should be denied

### Example: Verify Application User

```text
redis-cli --user appuser --pass StrongAppPassword123 SET app1:session:100 ok
redis-cli --user appuser --pass StrongAppPassword123 GET app1:session:100
redis-cli --user appuser --pass StrongAppPassword123 GET otherapp:key
redis-cli --user appuser --pass StrongAppPassword123 FLUSHALL
```

Expected result:

- `SET` and `GET` for `app1:*` should succeed
- access to `otherapp:key` should be denied
- `FLUSHALL` should be denied

### Example: Verify Operations User

```text
redis-cli --user opsuser --pass StrongOpsPassword123 INFO
redis-cli --user opsuser --pass StrongOpsPassword123 SLOWLOG GET
redis-cli --user opsuser --pass StrongOpsPassword123 CONFIG GET maxmemory
redis-cli --user opsuser --pass StrongOpsPassword123 CONFIG SET maxmemory 1gb
```

Expected result:

- diagnostics should succeed
- configuration changes should be denied if not explicitly granted

### Step 8: Save ACL Changes

If Redis Enterprise is configured to persist ACL changes through its supported database configuration workflow, save the current ACL state after validation.

Administrative commands:

```text
redis-cli ACL LIST
```

Practical note:

- Use the Cluster Manager UI or REST API to persist the database ACL changes.
- `redis-cli` is useful here for inspection, not for saving or mutating ACL users on the database endpoint.

### Step 9: Disable or Rotate a User

Use cases:

- disable access during an incident
- rotate credentials on schedule
- delete obsolete users after migration

Practical note:

- Use the Cluster Manager UI or REST API to disable, rotate, or delete the database ACL user.
- After the change, re-run `ACL GETUSER`, `ACL WHOAMI`, and the positive/negative access tests to confirm the new state.

### Practical ACL Verification Checklist

For each ACL user, verify:

1. authentication succeeds with the expected username and password
2. allowed commands succeed
3. forbidden commands are denied
4. forbidden key patterns are denied
5. the user can access only the intended data scope
6. the ACL definition is saved and backed up after approval

Example target:

- Every user should pass at least one positive test and one negative test before the ACL change is closed.

## Operational Practices

- Store credentials securely
  Recommendation: Use approved secret management rather than embedding passwords in code or local files.
- Rotate secrets regularly
  Recommendation: Rotate on a defined schedule and whenever compromise is suspected.
  Example target: Many teams rotate service credentials on a fixed schedule such as every 60 to 90 days, adjusted to internal policy.
- Review ACLs during change and audit cycles
  Recommendation: Treat ACL definitions as governed configuration, not ad hoc production edits.
- Test access after any ACL update
  Recommendation: Validate both allowed and denied actions so misconfiguration is caught immediately.

## Final Administrative Checklist

- successful authentication works for each intended user
  Recommendation: Test each role using real credentials in a controlled environment.
- command restrictions behave correctly
  Recommendation: Verify the exact command boundaries expected for each role, not just one sample command.
- unauthorized access attempts are denied
  Recommendation: Include at least one negative command test and one negative key-pattern test for each user class.
- ACL definitions are persisted correctly
  Recommendation: Confirm the ACL file or configuration source is updated after approval.
- audit visibility is in place
  Recommendation: Make sure denied actions and authentication failures are visible to operators and auditors.

## Common Risks

- Overly broad command permissions
  Recommendation: Excessive access defeats the purpose of ACL-based separation.
- Shared credentials across applications
  Recommendation: Shared identities make auditing weak and incident response harder.
- ACL changes made directly in production without validation
  Recommendation: Apply changes through a controlled process with peer review and testing where possible.

## Summary

ACLs are a core Redis security control. They should be designed around least privilege, application isolation, and routine review.
