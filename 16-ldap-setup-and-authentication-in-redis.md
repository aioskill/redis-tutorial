# Redis Authentication: Built-in and LDAP Delegation

## Purpose

Redis Enterprise supports two authentication paths:

- built-in Redis authentication using local users, roles, and ACLs
- delegated authentication using LDAP for centralized identity and role mapping

In the lab, the built-in Redis user is `builtin-db-user`, and the delegated LDAP login user is `redisops2`.

## Important Scope Note

This chapter assumes:

- an open source LDAP provider such as OpenLDAP
- a Redis management platform that supports LDAP authentication, such as Redis Software or Redis Enterprise

Practical note:

- A basic Redis deployment by itself does not provide native LDAP authentication in the same way an enterprise management plane does.

## Built-in Authentication Flow

Built-in authentication uses Redis Enterprise users and roles directly:

1. Create a local user in Redis Enterprise.
2. Assign a local role to that user.
3. Attach the role to the target database ACL.
4. Authenticate to the database with the local Redis username and password.

This path does not depend on LDAP. It is the native Redis Enterprise authentication model.

## Delegated LDAP Authentication Flow

Redis Enterprise uses LDAP in two related places:

- Cluster Manager sign-in
- database access control

The integration flow is:

1. Redis Enterprise maps the login name to an LDAP distinguished name.
2. Redis Enterprise binds to LDAP with that DN and password.
3. Redis Enterprise looks up the user’s LDAP group memberships.
4. Redis Enterprise matches those groups to local roles.
5. Redis Enterprise grants access when the mapped role authorizes the target resource.

For cluster administration, the user must belong to an LDAP group mapped to an administrative role.

For database access, the user must belong to an LDAP group mapped to a database ACL role.

Cluster login and database login are related but separate:

- cluster login controls access to the Redis Enterprise UI and admin APIs
- database login controls access to a specific Redis database endpoint
- LDAP users prove the directory bind and group lookup flow.
- Delegated database access is controlled by the LDAP user’s group membership and mapped role.

In this lab, the authorization query uses `member=%D` so Redis Enterprise can match the user’s distinguished name against the `member` attribute in `groupOfNames` entries.

![Redis Enterprise LDAP delegation flow](https://redis.io/docs/latest/images/rs/access-control-ldap-diagram.png)

## What To Configure In Redis Enterprise

For built-in authentication, set:

- local users
- local roles
- database ACLs for those roles

For delegated LDAP authentication, set:

- LDAP server URI and connection details
- bind credentials
- authentication and authorization query details
- LDAP groups that will be mapped to Redis Enterprise roles

Then finish the delegated LDAP integration by:

- mapping LDAP groups to Redis Enterprise access control roles
- updating database ACLs for the target databases
- testing sign-in with a real LDAP user

In this lab, use `groupOfNames` entries with a `member` attribute so the Redis Enterprise authorization query can match `member=%D`.

## Summary

Use built-in authentication when you want Redis Enterprise local users and roles to control access directly. Use LDAP delegation when you want Redis Enterprise to authenticate users against a directory service and authorize them through mapped LDAP groups and roles.

## Lab

### Objective

Verify both authentication paths in the same Redis Enterprise environment:

- built-in Redis authentication with a local database user
- delegated LDAP authentication with directory-backed users and mapped roles

### Lab Reference

Use [examples/docker-compose/docker-compose.yml](/home/aio/training/redisdocs/examples/docker-compose/docker-compose.yml).

That compose file includes:

- `directory-service` for the directory server
- `directory-admin-ui` for browser-based directory management

Useful endpoints:

- LDAP server: `ldap://192.168.123.1:389`
- LDAPS server: `ldaps://192.168.123.1:636`
- directory admin UI: `http://192.168.123.1:6443`

Default admin login for the lab compose file:

- DN: `cn=admin,dc=example,dc=com`
- password: `admin`

### Run Locations

- Docker host: start the support-services stack here with `docker compose up -d`.
- `ca01`: run the LDAP client commands here with `ldapwhoami`, `ldapsearch`, `ldapadd`, or `ldapmodify`.
- `https://ca01:8443`: configure Redis Enterprise LDAP integration and database access here.

### Lab Checklist

This lab has two separate authentication paths:

- built-in Redis authentication for a local database user
- delegated LDAP authentication for directory-backed users and roles

The usernames are intentionally different:

- built-in Redis auth uses `builtin-db-user`
- delegated LDAP auth uses `redisops2`

#### Built-In Authentication: Create Redis ACL, Role, And Local User

- Action:
  - Open `Access Control > Redis ACLs`.
  - Create a Redis ACL named `builtin-db-acl` with `+@all`.
  - Open `Access Control > Roles`.
  - Create a role named `builtin-db-member`.
  - Leave `Cluster management role` as `None`.
  - Add the `builtin-db-acl` ACL and attach it to the target database.
  - Open `Access Control > Users`.
  - Add a user named `builtin-db-user` with password `BuiltinDbPassword123`.
  - Assign the `builtin-db-member` role.
- Expected result: a built-in Redis user exists and is allowed to connect to the target database.

#### Built-In Authentication: Validate

- Action:
  ```bash
  redis-cli -h 192.168.123.11 -p 12000 --user builtin-db-user -a 'BuiltinDbPassword123' PING
  ```
- Expected result: `redis-cli` returns `PONG` with the built-in Redis user.


## LDAP Authentication

__Checklist__

  - Confirm the LDAP directory is reachable from the Redis Enterprise cluster.
  - Seed or verify the expected LDAP users, groups, and bind account in the directory.
  - Configure LDAP in Access Control => LDAP => Configuration.
  - Create Redis Enterprise roles for the LDAP groups you want to map: ldap-db-member
  - Map LDAP group (cn=redis-ops,ou=Groups,dc=example,dc=com) to Redis Enterprise role (ldap-db-member).
  - Verify the user redisops2 is part of the LDAP group
  - Attach the mapped LDAP role to the target database ACL.
  - Enable Using ACL only on the database if you want LDAP-backed access only.
  - Test a positive login with a real LDAP user.
  - Verify the UI login, ldapwhoami, and Redis access behave as expected.
  - For login issues check this log /var/opt/redislabs/log/authentication_service.log

[Step by step process with shots](https://docs.google.com/presentation/d/1vEl_NQTKyMKSl1f11d1B7qw2Xw5-ctP7PDuH055bzBE/edit?usp=sharing)

#### Start Support Services

- Action: run `docker compose up -d` on the Docker host.
- Expected result: `directory-service` and `directory-admin-ui` are running.

```sh
cd ~/redisdocs/examples/docker-compose
docker compose up -d
docker compose ps
```


On ubuntu base machine intall openldaplients. The last command tests whether ldapclient is 
working and able to make communication with directory service
```sh
sudo update 
sudo apt update 
sudo apt-get install ldap-utils -y
ldapsearch -x -H ldap://192.168.123.1:389 -s base -b "" namingContexts
```


#### Seed OpenLDAP

- Action: run `./ldap.py seed-openldap` to restore the LDAP baseline and seed the LDAP login user for this lab.
- Expected result: the base suffix, OUs, bind account, `redisadmin1`, `redisbind`, `redis-admins`, and `redis-ops` exist in LDAP.
- Note: the lab uses `redisops1` as the delegated LDAP login user so it stays separate from the built-in Redis user.

#### Verify The Seed Directory

- Action:
  ```bash
  ldapwhoami -x -D "cn=redisbind,ou=ServiceAccounts,dc=example,dc=com" -w StrongBindPassword123 -H ldap://192.168.123.1:389
  ldapsearch -x -H ldap://192.168.123.1:389 -s base -b "" namingContexts supportedLDAPVersion
  ldapwhoami -x -D "uid=redisadmin1,ou=People,dc=example,dc=com" -w StrongUserPassword123 -H ldap://192.168.123.1:389
  ldapwhoami -x -D "uid=redisops2,ou=People,dc=example,dc=com" -w StrongUserPassword789 -H ldap://192.168.123.1:389
  ```
- Expected result: `ldapwhoami` succeeds for `redisbind`, `redisadmin1`, and `redisops2`, and `ldapsearch` returns the seed entries.


#### Confirm the LDAP group actually contains redisops2
```sh
  ldapsearch -x -H ldap://192.168.123.1:389 \
    -D "cn=admin,dc=example,dc=com" -w admin \
    -b "cn=redis-ops,ou=Groups,dc=example,dc=com" member
```

#### Delegated LDAP Authentication: Configure LDAP

- Action:
  - Open `Access Control > LDAP > Configuration` in the Cluster Manager UI.
  - Set the LDAP server host to `192.168.123.1`.
  - Set the LDAP server port to `389`.
  - Set the protocol to `ldap`.
  - Set the bind Distinguished Name (DN) to `cn=admin,dc=example,dc=com`.
  - Set the bind password to `admin`.
  - Set the authentication query base to scope to wholeSubtree `ou=People,dc=example,dc=com` and filter to `(uid=%u)`
  - Set the group query base to scope wholeSubtree, `ou=Groups,dc=example,dc=com` and filter to `(member=%D)`.
  - Save and enable LDAP.
- Expected result: the LDAP configuration is enabled and Redis Enterprise can bind to the directory.

#### Optional: Configure LDAP With The REST API

- LDAP cluster configuration uses `/v1/cluster/ldap`
  - `GET /v1/cluster/ldap` reads the current LDAP configuration
  - `PUT /v1/cluster/ldap` updates the LDAP configuration
- LDAP group-to-role mapping uses `/v1/ldap_mappings`
  - `GET /v1/ldap_mappings` lists mappings
  - `POST /v1/ldap_mappings` creates a mapping
  - `PUT /v1/ldap_mappings/{uid}` updates a mapping
  - `DELETE /v1/ldap_mappings/{uid}` removes a mapping

- Example Action:
  ```bash
  ADMIN_CREDENTIALS="<admin-user>:<admin-password>"
  
  curl -k -u "$ADMIN_CREDENTIALS" https://ca01:9443/v1/cluster/ldap
  curl -k -u "$ADMIN_CREDENTIALS" https://ca01:9443/v1/ldap_mappings
  ```
- Expected result: the API returns the current LDAP configuration and any saved LDAP mappings.
- Note: use the UI for guided setup, and use the REST API when you want to automate or inspect LDAP settings programmatically.

#### Delegated LDAP Authentication: Create Roles

- Action:
  - Open `Access Control > Roles`.
  - Create a role named `ldap-cluster-admin` with `Cluster management role: Admin` and no database ACLs.
  - Create a role named `ldap-db-member` with `Cluster management role: None`.
  - Attach the Redis ACL used by the target database to `ldap-db-member`.
- Expected result: the LDAP-backed roles exist and are ready to be mapped.

#### Delegated LDAP Authentication: Map Groups

- Action:
  - Open `Access Control > LDAP > Mapping`.
  - Map `cn=redis-admins,ou=Groups,dc=example,dc=com` to `ldap-cluster-admin`.
  - Map `cn=redis-ops,ou=Groups,dc=example,dc=com` to `ldap-db-member`.
- Expected result: the LDAP group-to-role mappings are saved and visible in the mapping list.

#### Delegated LDAP Authentication: Attach Database Access

- Action: open the target database `Security` settings and enable `Using ACL only`.
- Expected result: the database ACL includes the LDAP-backed role, and the default user is not left open.

#### Delegated LDAP Authentication: Validate Positive Path

- Action:
  ```bash
  ldapwhoami -x -D "uid=redisadmin1,ou=People,dc=example,dc=com" -w StrongUserPassword123 -H ldap://192.168.123.1:389
  ldapwhoami -x -D "uid=redisops2,ou=People,dc=example,dc=com" -w StrongUserPassword789 -H ldap://192.168.123.1:389
  redis-cli -h 192.168.123.11 -p 12000 --user redisops2 -a 'StrongUserPassword789' PING
  ```
- Expected result: `redisadmin1` can sign in to the Cluster Manager UI, `redisops2` binds to LDAP, and `redis-cli` returns `PONG` with the LDAP-backed user.
- Note: Redis Enterprise maps the LDAP group `cn=redis-ops,ou=Groups,dc=example,dc=com` to a role, but the login test uses the LDAP user `redisops2` so it stays distinct from the built-in Redis user.

#### Delegated LDAP Authentication: Remove User From Group

- Action: run `./ldap.py remove-from-group redisops2 redis-ops` to remove `redisops2` from `redis-ops`.
- Expected result: `redisops2` is no longer a member of `redis-ops`.


Because of the cache, user may still be able to login. To enforce immediate revocation  1, temporarily reduce cache_ttl

```sh
  curl -k -u "$ADMIN_CREDENTIALS" \
    -X PUT https://ca01:9443/v1/cluster/ldap \
    -H 'Content-Type: application/json' \
    -d '{
      "cache_ttl": 0
    }'
  curl -k -u "$ADMIN_CREDENTIALS" https://ca01:9443/v1/cluster/ldap  
```



#### Delegated LDAP Authentication: Disable User

- Action: run `./ldap.py lock-user redisops2` to disable `redisops2` without deleting the LDAP entry.
- Expected result: the `redisops2` account is disabled in LDAP.
- Note: to delete the LDAP user entirely, run `./ldap.py delete-user redisops2 redis-ops`.

#### Delegated LDAP Authentication: Verify Disabled User Is Rejected

- Action:
  ```sh
  ldapwhoami -x -D "uid=redisops2,ou=People,dc=example,dc=com" -w StrongUserPassword789 -H ldap://192.168.123.1:389
  redis-cli -h 192.168.123.11 -p 12000 --user redisops2 -a 'StrongUserPassword789' PING
  ```
- Expected result: the bind fails with `Invalid credentials (49)` after the account is disabled.

#### Inspect The Directory Tree

- Action: open `http://192.168.123.1:6443` in a browser.
- Expected result: the browser shows the same entries created from the LDAP commands.

### Success Criteria

The lab is complete when all of the following are true:

- `redis-cli -h 192.168.123.11 -p 12000 --user builtin-db-user -a 'BuiltinDbPassword123' PING` returns `PONG`.
- `redisadmin1` can sign in to the Cluster Manager UI through LDAP.
- `redis-cli -h 192.168.123.11 -p 12000 --user redisops2 -a 'StrongUserPassword789' PING` returns `PONG` before the user is disabled.
- `redisops2` is rejected with `Invalid credentials (49)` after disablement, and `redis-cli` with `redisops2` fails after disablement.
- The LDAP groups are mapped to the Redis Enterprise roles.

### Troubleshooting

- If `redis-cli` with `builtin-db-user` returns `WRONGPASS`, verify the local user exists and the `builtin-db-member` role is attached to the target database ACL.
- If `ldapwhoami` fails for `redisadmin1` or `redisops2`, fix the LDAP directory entries or the LDAP query settings in `Access Control > LDAP > Configuration`.
- If `redis-cli` with `redisops2` returns `WRONGPASS`, verify that LDAP is enabled, the LDAP group mapping exists, and the role is attached to the target database ACL.
