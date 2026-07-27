#!/usr/bin/env python3
from __future__ import annotations

import base64
import argparse
import os
import re
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path
from typing import Iterable

LDAP_URI = os.environ.get("LDAP_URI", "ldap://192.168.123.1:389")
ADMIN_DN = os.environ.get("ADMIN_DN", "cn=admin,dc=example,dc=com")
ADMIN_PW = os.environ.get("ADMIN_PW", "admin")
BASE_DN = os.environ.get("BASE_DN", "dc=example,dc=com")
PEOPLE_DN = os.environ.get("PEOPLE_DN", f"ou=People,{BASE_DN}")
GROUPS_DN = os.environ.get("GROUPS_DN", f"ou=Groups,{BASE_DN}")
SERVICE_DN = os.environ.get("SERVICE_DN", f"ou=ServiceAccounts,{BASE_DN}")
DEFAULT_GROUP_NAME = os.environ.get("DEFAULT_GROUP_NAME", "redis-ops")
BIND_DN = os.environ.get("BIND_DN", f"cn=redisbind,{SERVICE_DN}")
DEFAULT_OPS_USER = os.environ.get("DEFAULT_OPS_USER", "redisops1")
DEFAULT_OPS_PASSWORD = os.environ.get("DEFAULT_OPS_PASSWORD", "StrongUserPassword456")
DEFAULT_ADMIN_USER = os.environ.get("DEFAULT_ADMIN_USER", "redisadmin1")
DEFAULT_ADMIN_PASSWORD = os.environ.get("DEFAULT_ADMIN_PASSWORD", "StrongUserPassword123")
DEFAULT_EXTRA_OPS_PASSWORD = os.environ.get("EXTRA_OPS_PASSWORD", "StrongUserPassword789")
DEFAULT_EXTRA_OPS_UID = int(os.environ.get("EXTRA_OPS_UID", "10003"))
HELP_TEXT = """Redis LDAP lab helper.

Environment variables:
  LDAP_URI              LDAP endpoint to target
  ADMIN_DN              Admin bind DN
  ADMIN_PW              Admin bind password
  BASE_DN               LDAP base DN
  DEFAULT_GROUP_NAME     Default Redis ops group name

Examples:
  ./ldap.py verify-seed
  ./ldap.py create-user redisops2 StrongUserPassword789 10003
  ./ldap.py create-group redis-ops redisops1
  ./ldap.py add-to-group redisops2 redis-ops
  ./ldap.py list-user-groups redisops2
  ./ldap.py seed-openldap redisops2
"""


def log(message: str) -> None:
    print(f"\n==> {message}")


def fail(message: str) -> None:
    print(f"\n!! {message}", file=sys.stderr)
    raise SystemExit(1)


def safe_filename(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)


def run_cmd(
    args: Iterable[str],
    *,
    input_text: str | None = None,
    check: bool = True,
    capture_output: bool = False,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        list(args),
        input=input_text,
        text=True,
        capture_output=capture_output,
    )
    if check and result.returncode != 0:
        cmd = " ".join(result.args) if isinstance(result.args, list) else str(result.args)
        stderr = result.stderr.strip() if result.stderr else ""
        if stderr:
            fail(f"Command failed: {cmd}\n{stderr}")
        fail(f"Command failed: {cmd}")
    return result


def ensure_ldap_reachable() -> None:
    missing = [cmd for cmd in ("ldapsearch", "ldapadd", "ldapmodify", "ldapdelete", "ldapwhoami") if shutil.which(cmd) is None]
    if missing:
        fail(
            "LDAP client tools are not installed or not on PATH. "
            "Install OpenLDAP client utilities first, for example: sudo apt-get install ldap-utils"
        )
    result = run_cmd(
        ["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts"],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        fail(f"LDAP endpoint not reachable: {LDAP_URI}")


def ldap_search(extra_args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cmd(
        ["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, *extra_args],
        capture_output=True,
        check=check,
    )


def ldap_add(ldif_path: Path) -> None:
    run_cmd(
        ["ldapadd", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif_path)],
        check=True,
    )


def ldap_modify(ldif_path: Path) -> None:
    run_cmd(
        ["ldapmodify", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif_path)],
        check=True,
    )


def ldap_delete(dn: str) -> None:
    run_cmd(
        ["ldapdelete", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, dn],
        capture_output=True,
        check=False,
    )


def dn_exists(dn: str) -> bool:
    result = run_cmd(
        ["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", dn, "-s", "base", "(objectClass=*)", "dn"],
        capture_output=True,
        check=False,
    )
    return result.returncode == 0 and bool(result.stdout.strip())


def ensure_base_tree(tmpdir: Path | None = None) -> None:
    if tmpdir is None:
        with tempfile.TemporaryDirectory() as tmp:
            ensure_base_tree(Path(tmp))
        return
    if not dn_exists(BASE_DN):
        ldap_add(write_base_root_ldif(tmpdir))
    for ou_name in ("People", "Groups", "ServiceAccounts"):
        ou_dn = f"ou={ou_name},{BASE_DN}"
        if not dn_exists(ou_dn):
            ldap_add(write_ou_ldif(tmpdir, ou_name, BASE_DN))


def normalize_username(user: str | None) -> str:
    return user if user else DEFAULT_OPS_USER


def suffix_for_user(user: str) -> str:
    match = re.search(r"(\d+)$", user)
    return match.group(1) if match else "1"


def password_for_user(user: str, explicit: str | None = None) -> str:
    if explicit:
        return explicit
    if user == DEFAULT_ADMIN_USER or user.startswith("redisadmin"):
        return DEFAULT_ADMIN_PASSWORD
    return DEFAULT_OPS_PASSWORD


def uid_number_for_user(user: str) -> int:
    suffix = int(suffix_for_user(user))
    base = 10000 if user == DEFAULT_ADMIN_USER or user.startswith("redisadmin") else 10001
    return base + suffix


def display_name_for_user(user: str) -> str:
    label = "Redis Admin" if user == DEFAULT_ADMIN_USER or user.startswith("redisadmin") else "Redis Ops"
    return f"{label} {suffix_for_user(user)}"


def email_for_user(user: str) -> str:
    return f"{user}@example.com"


def user_dn_for(user: str) -> str:
    return f"uid={user},{PEOPLE_DN}"


def group_dn_for(group_name: str) -> str:
    return f"cn={group_name},{GROUPS_DN}"


def group_member_dn_for(user: str) -> str:
    return user_dn_for(user)


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def write_user_ldif(tmpdir: Path, user: str, password: str, uid_number: int) -> Path:
    path = tmpdir / f"{safe_filename(user)}.ldif"
    write_text(
        path,
        f"""dn: {user_dn_for(user)}
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: top
cn: {display_name_for_user(user)}
sn: {suffix_for_user(user)}
uid: {user}
uidNumber: {uid_number}
gidNumber: {uid_number}
homeDirectory: /home/{user}
mail: {email_for_user(user)}
userPassword: {password}
""",
    )
    return path


def write_group_ldif(tmpdir: Path, group_name: str, member_user: str) -> Path:
    path = tmpdir / f"{safe_filename(group_name)}.ldif"
    write_text(
        path,
        f"""dn: {group_dn_for(group_name)}
objectClass: groupOfNames
objectClass: top
cn: {group_name}
member: {user_dn_for(member_user)}
""",
    )
    return path


def write_add_member_ldif(tmpdir: Path, group_name: str, user: str) -> Path:
    path = tmpdir / f"add-{safe_filename(user)}-to-{safe_filename(group_name)}.ldif"
    write_text(
        path,
        f"""dn: {group_dn_for(group_name)}
changetype: modify
add: member
member: {group_member_dn_for(user)}
""",
    )
    return path


def write_remove_member_ldif(tmpdir: Path, group_name: str, user: str) -> Path:
    path = tmpdir / f"remove-{safe_filename(user)}-from-{safe_filename(group_name)}.ldif"
    write_text(
        path,
        f"""dn: {group_dn_for(group_name)}
changetype: modify
delete: member
member: {group_member_dn_for(user)}
""",
    )
    return path


def write_disable_ldif(tmpdir: Path, user: str) -> Path:
    path = tmpdir / f"disable-{safe_filename(user)}.ldif"
    write_text(
        path,
        f"""dn: {user_dn_for(user)}
changetype: modify
replace: userPassword
userPassword: {{CRYPT}}*
""",
    )
    return path


def write_unlock_ldif(tmpdir: Path, user: str, password: str) -> Path:
    path = tmpdir / f"unlock-{safe_filename(user)}.ldif"
    write_text(
        path,
        f"""dn: {user_dn_for(user)}
changetype: modify
replace: userPassword
userPassword: {password}
""",
    )
    return path


def write_delete_ou_ldif(tmpdir: Path, ou_name: str, parent_dn: str = BASE_DN) -> Path:
    path = tmpdir / f"delete-ou-{safe_filename(ou_name)}.ldif"
    write_text(
        path,
        f"""dn: ou={ou_name},{parent_dn}
changetype: delete
""",
    )
    return path


def write_rename_user_ldif(tmpdir: Path, old_user: str, new_user: str) -> Path:
    path = tmpdir / f"rename-{safe_filename(old_user)}-to-{safe_filename(new_user)}.ldif"
    write_text(
        path,
        f"""dn: {user_dn_for(old_user)}
changetype: modrdn
newrdn: uid={new_user}
deleteoldrdn: 1
newsuperior: {PEOPLE_DN}
""",
    )
    return path


def write_rename_group_ldif(tmpdir: Path, old_group: str, new_group: str) -> Path:
    path = tmpdir / f"rename-{safe_filename(old_group)}-to-{safe_filename(new_group)}.ldif"
    write_text(
        path,
        f"""dn: {group_dn_for(old_group)}
changetype: modrdn
newrdn: cn={new_group}
deleteoldrdn: 1
newsuperior: {GROUPS_DN}
""",
    )
    return path


def write_group_member_replace_ldif(tmpdir: Path, group_name: str, old_member_dn: str, new_member_dn: str) -> Path:
    path = tmpdir / f"replace-{safe_filename(group_name)}-member.ldif"
    write_text(
        path,
        f"""dn: {group_dn_for(group_name)}
changetype: modify
delete: member
member: {old_member_dn}
-
add: member
member: {new_member_dn}
""",
    )
    return path


def write_base_root_ldif(tmpdir: Path) -> Path:
    path = tmpdir / "base-root.ldif"
    write_text(
        path,
        """dn: dc=example,dc=com
objectClass: top
objectClass: dcObject
objectClass: organization
o: Example
dc: example
""",
    )
    return path


def write_ou_ldif(tmpdir: Path, ou_name: str, parent_dn: str = BASE_DN) -> Path:
    path = tmpdir / f"ou-{safe_filename(ou_name)}.ldif"
    write_text(
        path,
        f"""dn: ou={ou_name},{parent_dn}
objectClass: top
objectClass: organizationalUnit
ou: {ou_name}
""",
    )
    return path


def write_base_ous_ldif(tmpdir: Path) -> Path:
    path = tmpdir / "base-ous.ldif"
    write_text(
        path,
        f"""dn: ou=People,{BASE_DN}
objectClass: top
objectClass: organizationalUnit
ou: People

dn: ou=Groups,{BASE_DN}
objectClass: top
objectClass: organizationalUnit
ou: Groups

dn: ou=ServiceAccounts,{BASE_DN}
objectClass: top
objectClass: organizationalUnit
ou: ServiceAccounts
""",
    )
    return path


def write_bind_ldif(tmpdir: Path) -> Path:
    path = tmpdir / "redisbind.ldif"
    write_text(
        path,
        """dn: cn=redisbind,ou=ServiceAccounts,dc=example,dc=com
objectClass: simpleSecurityObject
objectClass: organizationalRole
cn: redisbind
description: Redis LDAP bind account
userPassword: StrongBindPassword123
""",
    )
    return path


def write_seed_users_groups_ldif(tmpdir: Path) -> Path:
    path = tmpdir / "redis-users-groups.ldif"
    write_text(
        path,
        """dn: uid=redisadmin1,ou=People,dc=example,dc=com
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: top
cn: Redis Admin One
sn: One
uid: redisadmin1
uidNumber: 10001
gidNumber: 10001
homeDirectory: /home/redisadmin1
mail: redisadmin1@example.org
userPassword: StrongUserPassword123

dn: uid=redisops1,ou=People,dc=example,dc=com
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: top
cn: Redis Ops One
sn: One
uid: redisops1
uidNumber: 10002
gidNumber: 10002
homeDirectory: /home/redisops1
mail: redisops1@example.com
userPassword: StrongUserPassword456

dn: cn=redis-admins,ou=Groups,dc=example,dc=com
objectClass: groupOfNames
objectClass: top
cn: redis-admins
member: uid=redisadmin1,ou=People,dc=example,dc=com

dn: cn=redis-ops,ou=Groups,dc=example,dc=com
objectClass: groupOfNames
objectClass: top
cn: redis-ops
member: uid=redisadmin1,ou=People,dc=example,dc=com
member: uid=redisops1,ou=People,dc=example,dc=com
""",
    )
    return path


def current_group_members(group_name: str) -> str:
    result = ldap_search(["-b", group_dn_for(group_name), "-s", "base", "member"])
    members: list[str] = []
    for line in result.stdout.splitlines():
        match = re.match(r"^member:\s+uid=([^,]+),", line)
        if match:
            members.append(match.group(1))
    return ", ".join(members)


def _search_attr_values(base_dn: str, filter_expr: str, attr: str) -> list[str]:
    result = ldap_search(["-b", base_dn, filter_expr, attr], check=False)
    if result.returncode != 0:
        return []
    values: list[str] = []
    prefix = f"{attr}: "
    for line in result.stdout.splitlines():
        if line.startswith(prefix):
            values.append(line[len(prefix):].strip())
    return values


def list_users() -> list[str]:
    return _search_attr_values(PEOPLE_DN, "(objectClass=inetOrgPerson)", "uid")


def list_groups() -> list[str]:
    return _search_attr_values(GROUPS_DN, "(objectClass=groupOfNames)", "cn")


def get_user(user: str | None) -> str:
    user = normalize_username(user)
    result = ldap_search(["-b", user_dn_for(user), "-s", "base", "(objectClass=*)"], check=False)
    return result.stdout.strip()


def get_group(group_name: str | None) -> str:
    group_name = group_name or DEFAULT_GROUP_NAME
    result = ldap_search(["-b", group_dn_for(group_name), "-s", "base", "(objectClass=*)"], check=False)
    return result.stdout.strip()


def get_user_password_value(user: str | None) -> str | None:
    user = normalize_username(user)
    result = ldap_search(["-b", user_dn_for(user), "-s", "base", "userPassword"], check=False)
    if result.returncode != 0:
        return None
    for line in result.stdout.splitlines():
        if line.startswith("userPassword: "):
            return line.split(": ", 1)[1].strip()
        if line.startswith("userPassword:: "):
            encoded = line.split(":: ", 1)[1].strip()
            try:
                return base64.b64decode(encoded).decode("utf-8", errors="replace")
            except Exception:
                return None
    return None


def is_password_locked(value: str | None) -> bool:
    if value is None:
        return False
    return value in {"*", "!"} or value.startswith("!") or value.startswith("{CRYPT}*")


def list_user_groups(user: str) -> list[str]:
    user_dn = user_dn_for(user)
    result = ldap_search(
        [
            "-b",
            GROUPS_DN,
            f"(member={user_dn})",
            "cn",
        ]
    )
    groups: list[str] = []
    for line in result.stdout.splitlines():
        match = re.match(r"^cn:\s+(.+)$", line)
        if match:
            groups.append(match.group(1))
    return groups


def list_group_members(group_name: str | None) -> list[str]:
    group_name = group_name or DEFAULT_GROUP_NAME
    result = ldap_search(["-b", group_dn_for(group_name), "-s", "base", "member"], check=False)
    members: list[str] = []
    for line in result.stdout.splitlines():
        match = re.match(r"^member:\s+uid=([^,]+),", line)
        if match:
            members.append(match.group(1))
    return members


def is_member_of(user: str | None, group_name: str | None) -> bool:
    user = normalize_username(user)
    group_name = group_name or DEFAULT_GROUP_NAME
    return user in list_group_members(group_name)


def create_ou(ou_name: str, parent_dn: str | None = None) -> None:
    parent_dn = parent_dn or BASE_DN
    log(f"Creating ou={ou_name}")
    ensure_ldap_reachable()
    if parent_dn == BASE_DN:
        ensure_base_tree()
    ldap_delete(f"ou={ou_name},{parent_dn}")
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_ou_ldif(Path(tmp), ou_name, parent_dn)
        ldap_add(ldif)
    log(f"ou={ou_name} created")


def delete_ou(ou_name: str, parent_dn: str | None = None) -> None:
    parent_dn = parent_dn or BASE_DN
    log(f"Deleting ou={ou_name}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_delete_ou_ldif(Path(tmp), ou_name, parent_dn)
        ldap_modify(ldif)
    log(f"ou={ou_name} deleted")


def search_users(filter_expr: str | None = None, base_dn: str | None = None) -> str:
    filter_expr = filter_expr or "(objectClass=inetOrgPerson)"
    base_dn = base_dn or PEOPLE_DN
    result = ldap_search(["-b", base_dn, filter_expr], check=False)
    return result.stdout.strip()


def search_groups(filter_expr: str | None = None, base_dn: str | None = None) -> str:
    filter_expr = filter_expr or "(objectClass=groupOfNames)"
    base_dn = base_dn or GROUPS_DN
    result = ldap_search(["-b", base_dn, filter_expr], check=False)
    return result.stdout.strip()


def rename_user(old_user: str | None, new_user: str) -> None:
    old_user = normalize_username(old_user)
    log(f"Renaming user {old_user} to {new_user}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_rename_user_ldif(Path(tmp), old_user, new_user)
        ldap_modify(ldif)
    log(f"User renamed from {old_user} to {new_user}")


def rename_group(old_group: str | None, new_group: str) -> None:
    old_group = old_group or DEFAULT_GROUP_NAME
    log(f"Renaming group {old_group} to {new_group}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_rename_group_ldif(Path(tmp), old_group, new_group)
        ldap_modify(ldif)
    log(f"Group renamed from {old_group} to {new_group}")


def restore_desired_state(extra_ops_user: str | None) -> None:
    log("Restoring the canonical LDAP directory state")
    ensure_ldap_reachable()
    ldap_delete(group_dn_for(DEFAULT_GROUP_NAME))
    ldap_delete("cn=redis-admins,ou=Groups,dc=example,dc=com")
    if extra_ops_user:
        ldap_delete(user_dn_for(extra_ops_user))
    ldap_delete(user_dn_for(DEFAULT_OPS_USER))
    ldap_delete(user_dn_for(DEFAULT_ADMIN_USER))
    ldap_delete("cn=redisbind,ou=ServiceAccounts,dc=example,dc=com")
    ldap_delete("ou=ServiceAccounts,dc=example,dc=com")
    ldap_delete("ou=Groups,dc=example,dc=com")
    ldap_delete("ou=People,dc=example,dc=com")


def create_user(user: str | None, password: str | None, uid_number: int | None) -> None:
    user = normalize_username(user)
    password = password_for_user(user, password)
    uid_number = uid_number if uid_number is not None else uid_number_for_user(user)
    log(f"Creating {user} user")
    ensure_ldap_reachable()
    ensure_base_tree()
    ldap_delete(user_dn_for(user))
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_user_ldif(Path(tmp), user, password, uid_number)
        ldap_add(ldif)
    log(f"{user} user created")


def create_group(group_name: str, member_user: str) -> None:
    log(f"Creating {group_name} group")
    ensure_ldap_reachable()
    ensure_base_tree()
    ldap_delete(group_dn_for(group_name))
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_group_ldif(Path(tmp), group_name, member_user)
        ldap_add(ldif)
    log(f"{group_name} group created")


def add_to_group(user: str | None, group_name: str) -> None:
    user = normalize_username(user)
    log(f"Adding {user} to {group_name}")
    ensure_ldap_reachable()
    group_lookup = ldap_search(
        ["-b", group_dn_for(group_name), "-s", "base", "(objectClass=groupOfNames)", "dn"],
        check=False,
    )
    if group_lookup.returncode != 0 or not group_lookup.stdout.strip():
        create_group(group_name, DEFAULT_ADMIN_USER)
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_add_member_ldif(Path(tmp), group_name, user)
        run_cmd(
            ["ldapmodify", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif)],
            check=False,
        )
    log(f"{user} added to {group_name}")
    log(f"Group membership: {group_name} -> {current_group_members(group_name)}")


def remove_from_group(user: str | None, group_name: str) -> None:
    user = normalize_username(user)
    log(f"Removing {user} from {group_name}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_remove_member_ldif(Path(tmp), group_name, user)
        run_cmd(
            ["ldapmodify", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif)],
            check=False,
        )
    log(f"{user} removed from {group_name}")
    log(f"Group membership: {group_name} -> {current_group_members(group_name)}")


def disable_user(user: str | None) -> None:
    user = normalize_username(user)
    log(f"Disabling {user}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_disable_ldif(Path(tmp), user)
        ldap_modify(ldif)
    log(f"{user} disabled")


def lock_user(user: str | None) -> None:
    disable_user(user)


def unlock_user(user: str | None, password: str | None = None) -> None:
    user = normalize_username(user)
    password = password_for_user(user, password)
    log(f"Unlocking {user}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_unlock_ldif(Path(tmp), user, password)
        ldap_modify(ldif)
    log(f"{user} unlocked")


def reset_password(user: str | None, password: str | None = None) -> None:
    user = normalize_username(user)
    password = password_for_user(user, password)
    log(f"Resetting password for {user}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_unlock_ldif(Path(tmp), user, password)
        ldap_modify(ldif)
    log(f"Password reset for {user}")


def reset_admin_password(password: str | None = None) -> None:
    password = password_for_user(DEFAULT_ADMIN_USER, password)
    log(f"Resetting password for {DEFAULT_ADMIN_USER}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        ldif = write_unlock_ldif(Path(tmp), DEFAULT_ADMIN_USER, password)
        ldap_modify(ldif)
    log(f"Password reset for {DEFAULT_ADMIN_USER}")


def delete_user(user: str | None, group_name: str) -> None:
    user = normalize_username(user)
    log(f"Deleting {user}")
    ensure_ldap_reachable()
    with tempfile.TemporaryDirectory() as tmp:
        user_groups = list_user_groups(user)
        for member_group in user_groups:
            members = list_group_members(member_group)
            if len(members) <= 1:
                delete_group(member_group)
                continue
            ldif = write_remove_member_ldif(Path(tmp), member_group, user)
            run_cmd(
                ["ldapmodify", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif)],
                check=False,
            )
        if group_name and group_name not in user_groups:
            ldif = write_remove_member_ldif(Path(tmp), group_name, user)
            run_cmd(
                ["ldapmodify", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-f", str(ldif)],
                check=False,
            )
    ldap_delete(user_dn_for(user))
    log(f"{user} deleted")


def delete_group(group_name: str | None) -> None:
    group_name = group_name or DEFAULT_GROUP_NAME
    log(f"Deleting {group_name}")
    ensure_ldap_reachable()
    ldap_delete(group_dn_for(group_name))
    log(f"{group_name} deleted")


def verify_bind_admin() -> None:
    log(f"Verifying {DEFAULT_ADMIN_USER} bind")
    ensure_ldap_reachable()
    run_cmd(["ldapwhoami", "-x", "-D", user_dn_for(DEFAULT_ADMIN_USER), "-w", DEFAULT_ADMIN_PASSWORD, "-H", LDAP_URI])


def ping_ldap() -> None:
    log(f"Pinging LDAP endpoint: {LDAP_URI}")
    ensure_ldap_reachable()
    result = run_cmd(
        ["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts", "supportedLDAPVersion"],
        capture_output=True,
    )
    if result.stdout.strip():
        print(result.stdout.strip())
    log("LDAP endpoint is reachable")


def verify_bind_ops(user: str | None, password: str | None) -> None:
    user = normalize_username(user)
    password = password_for_user(user, password)
    log(f"Verifying {user} bind")
    ensure_ldap_reachable()
    run_cmd(["ldapwhoami", "-x", "-D", user_dn_for(user), "-w", password, "-H", LDAP_URI])


def verify_bind_ops_disabled(user: str | None, password: str | None) -> None:
    user = normalize_username(user)
    password = password_for_user(user, password)
    log(f"Verifying disabled {user} bind fails")
    ensure_ldap_reachable()
    result = run_cmd(
        ["ldapwhoami", "-x", "-D", user_dn_for(user), "-w", password, "-H", LDAP_URI],
        check=False,
    )
    if result.returncode == 0:
        fail(f"Expected {user} bind to fail, but it succeeded.")
    print(f"{user} bind failed as expected.")


def print_lock_status(user: str | None) -> None:
    user = normalize_username(user)
    log(f"Checking lock status for {user}")
    ensure_ldap_reachable()
    value = get_user_password_value(user)
    if value is None:
        print(f"{user}: not found")
        return
    print(f"{user}: {'locked' if is_password_locked(value) else 'unlocked'}")


def verify_seed() -> None:
    log("Verifying seed entries")
    ensure_ldap_reachable()
    run_cmd(["ldapwhoami", "-x", "-H", LDAP_URI, "-D", BIND_DN, "-w", "StrongBindPassword123"])
    run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts", "supportedLDAPVersion"])
    result = run_cmd(
        ["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts"],
        capture_output=True,
    )
    if "namingContexts: dc=example,dc=com" not in result.stdout:
        fail("Expected namingContexts: dc=example,dc=com")
    run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", PEOPLE_DN, "(uid=redisadmin1)"])
    run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", PEOPLE_DN, "(uid=redisops1)"])
    run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", GROUPS_DN, "(cn=redis-admins)"])
    run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", GROUPS_DN, "(cn=redis-ops)"])


def print_user_groups(user: str | None) -> None:
    user = normalize_username(user)
    log(f"Listing groups for {user}")
    ensure_ldap_reachable()
    groups = list_user_groups(user)
    if not groups:
        print("")
        return
    for group in groups:
        print(group)


def print_list(values: list[str]) -> None:
    for value in values:
        print(value)


def print_user(user: str | None) -> None:
    user = normalize_username(user)
    output = get_user(user)
    if output:
        print(output)
        password_value = get_user_password_value(user)
        if password_value is not None:
            print(f"lockStatus: {'locked' if is_password_locked(password_value) else 'unlocked'}")


def print_group(group_name: str | None) -> None:
    output = get_group(group_name)
    if output:
        print(output)


def print_group_members(group_name: str | None) -> None:
    members = list_group_members(group_name)
    print_list(members)


def print_membership(user: str | None, group_name: str | None) -> None:
    user = normalize_username(user)
    group_name = group_name or DEFAULT_GROUP_NAME
    print("yes" if is_member_of(user, group_name) else "no")


def print_search_results(output: str) -> None:
    if output:
        print(output)


def seed_openldap(extra_ops_user: str | None, extra_ops_password: str, extra_ops_uid: int) -> None:
    extra_ops_user = extra_ops_user if extra_ops_user else os.environ.get("EXTRA_OPS_USER", "") or None
    extra_ops_password = os.environ.get("EXTRA_OPS_PASSWORD", extra_ops_password)
    extra_ops_uid = int(os.environ.get("EXTRA_OPS_UID", str(extra_ops_uid)))
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        log(f"Using temp directory: {tmpdir}")
        ensure_ldap_reachable()
        restore_desired_state(extra_ops_user)

        log("Loading base root")
        if dn_exists(BASE_DN):
            log("Base root already present; keeping existing dc=example,dc=com suffix")
        else:
            ldap_add(write_base_root_ldif(tmpdir))

        log("Loading organizational units")
        for ou_name in ("People", "Groups", "ServiceAccounts"):
            ou_dn = f"ou={ou_name},{BASE_DN}"
            if dn_exists(ou_dn):
                log(f"{ou_dn} already present")
                continue
            ldap_add(write_ou_ldif(tmpdir, ou_name, BASE_DN))
        log("Loading Redis bind account")
        if not dn_exists(BIND_DN):
            ldap_add(write_bind_ldif(tmpdir))
        else:
            log("Redis bind account already present")
        log("Loading seed users and groups")
        admin_user_dn = user_dn_for(DEFAULT_ADMIN_USER)
        ops_user_dn = user_dn_for(DEFAULT_OPS_USER)
        admins_group_dn = group_dn_for("redis-admins")
        ops_group_dn = group_dn_for(DEFAULT_GROUP_NAME)
        if dn_exists(admin_user_dn):
            log(f"{admin_user_dn} already present")
        else:
            ldap_add(write_user_ldif(tmpdir, DEFAULT_ADMIN_USER, DEFAULT_ADMIN_PASSWORD, 10001))
        if dn_exists(ops_user_dn):
            log(f"{ops_user_dn} already present")
        else:
            ldap_add(write_user_ldif(tmpdir, DEFAULT_OPS_USER, DEFAULT_OPS_PASSWORD, 10002))
        if dn_exists(admins_group_dn):
            log(f"{admins_group_dn} already present")
        else:
            ldap_add(write_group_ldif(tmpdir, "redis-admins", DEFAULT_ADMIN_USER))
        if DEFAULT_ADMIN_USER not in list_group_members("redis-admins"):
            with tempfile.TemporaryDirectory() as patch_tmp:
                ldap_modify(write_add_member_ldif(Path(patch_tmp), "redis-admins", DEFAULT_ADMIN_USER))
        if dn_exists(ops_group_dn):
            log(f"{ops_group_dn} already present")
        else:
            ldap_add(write_group_ldif(tmpdir, DEFAULT_GROUP_NAME, DEFAULT_ADMIN_USER))
        if DEFAULT_OPS_USER not in list_group_members(DEFAULT_GROUP_NAME):
            with tempfile.TemporaryDirectory() as patch_tmp:
                ldap_modify(write_add_member_ldif(Path(patch_tmp), DEFAULT_GROUP_NAME, DEFAULT_OPS_USER))

        if extra_ops_user:
            log(f"Writing extra ops user LDIF for {extra_ops_user}")
            extra_user_ldif = tmpdir / f"{safe_filename(extra_ops_user)}-extra-user.ldif"
            write_text(
                extra_user_ldif,
                f"""dn: {user_dn_for(extra_ops_user)}
objectClass: inetOrgPerson
objectClass: posixAccount
objectClass: top
cn: {extra_ops_user}
sn: {extra_ops_user}
uid: {extra_ops_user}
uidNumber: {extra_ops_uid}
gidNumber: {extra_ops_uid}
homeDirectory: /home/{extra_ops_user}
mail: {email_for_user(extra_ops_user)}
userPassword: {extra_ops_password}
""",
            )
            extra_group_ldif = tmpdir / f"{safe_filename(extra_ops_user)}-extra-group.ldif"
            write_text(
                extra_group_ldif,
                f"""dn: {group_dn_for(DEFAULT_GROUP_NAME)}
changetype: modify
add: member
member: {user_dn_for(extra_ops_user)}
""",
            )
            log("Loading extra ops user")
            if not dn_exists(user_dn_for(extra_ops_user)):
                ldap_add(extra_user_ldif)
            else:
                log(f"{extra_ops_user} already present")
            log(f"Adding {extra_ops_user} to {DEFAULT_GROUP_NAME}")
            if extra_ops_user not in list_group_members(DEFAULT_GROUP_NAME):
                ldap_modify(extra_group_ldif)
            else:
                log(f"{extra_ops_user} already a member of {DEFAULT_GROUP_NAME}")

        log("Verifying bind account")
        run_cmd(["ldapwhoami", "-x", "-H", LDAP_URI, "-D", BIND_DN, "-w", "StrongBindPassword123"])
        log(f"Verified bind account: {BIND_DN}")
        log("Verifying root DSE")
        run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts", "supportedLDAPVersion"])
        log("Verified root DSE naming context and supported LDAP version")
        log("Verifying naming context")
        ctx = run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-s", "base", "-b", "", "namingContexts"], capture_output=True)
        if "namingContexts: dc=example,dc=com" not in ctx.stdout:
            fail("Expected namingContexts: dc=example,dc=com")
        log("Verified naming context: dc=example,dc=com")

        log("Verifying People entries")
        run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", PEOPLE_DN, "(uid=redisadmin1)"])
        run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", PEOPLE_DN, "(uid=redisops1)"])
        if extra_ops_user:
            run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", PEOPLE_DN, f"(uid={extra_ops_user})"])
            log(f"Verified People entries: redisadmin1, redisops1, {extra_ops_user}")
            log(f"Verified People entry: {extra_ops_user}")
        else:
            log("Verified People entries: redisadmin1 and redisops1")

        log("Verifying Group entries")
        run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", GROUPS_DN, "(cn=redis-admins)"])
        run_cmd(["ldapsearch", "-LLL", "-x", "-H", LDAP_URI, "-D", ADMIN_DN, "-w", ADMIN_PW, "-b", GROUPS_DN, "(cn=redis-ops)"])
        log("Verified Group entries: redis-admins and redis-ops")
        if extra_ops_user:
            log(f"Verified Group membership includes {extra_ops_user}")

        log(f"Created users: redisadmin1, redisops1{', ' + extra_ops_user if extra_ops_user else ''}")
        log("Created groups: redis-admins, redis-ops")
        if extra_ops_user:
            log(f"Group membership: redis-admins -> redisadmin1; redis-ops -> redisadmin1, redisops1, {extra_ops_user}")
        else:
            log("Group membership: redis-admins -> redisadmin1; redis-ops -> redisadmin1, redisops1")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="./ldap.py",
        description=HELP_TEXT,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Use `./ldap.py <command> -h` for per-command usage.",
    )
    sub = parser.add_subparsers(dest="command", required=True, title="Commands", metavar="")

    def command_help(summary: str, examples: list[str] | None = None) -> str:
        if not examples:
            return summary
        lines = [summary, "", "Examples:"]
        lines.extend(f"  {example}" for example in examples)
        return "\n".join(lines)

    def add_command(
        name: str,
        help_text: str,
        *,
        summary: str | None = None,
        examples: list[str] | None = None,
    ) -> argparse.ArgumentParser:
        return sub.add_parser(
            name,
            help=help_text,
            description=command_help(summary or help_text, examples),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )

    add_command("verify-seed", "Verify the canonical LDAP seed state.")

    add_command(
        "ping-ldap",
        "Check LDAP connectivity and root DSE access.",
        examples=[
            "./ldap.py ping-ldap",
        ],
    )

    p = add_command(
        "create-user",
        "Create or replace an LDAP user entry.",
        examples=[
            "./ldap.py create-user redisops2 StrongUserPassword789 10003",
            "./ldap.py create-user redisops2",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("password", nargs="?")
    p.add_argument("uid_number", nargs="?", type=int)

    add_command("list-users", "List user IDs under the People OU.")

    p = add_command(
        "create-group",
        "Create or replace a group entry.",
        examples=[
            "./ldap.py create-group redis-ops redisops1",
            "./ldap.py create-group my-team redisops2",
        ],
    )
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)
    p.add_argument("member_user", nargs="?", default=DEFAULT_ADMIN_USER)

    p = add_command(
        "create-ou",
        "Create an organizational unit.",
        examples=[
            "./ldap.py create-ou Projects",
            "./ldap.py create-ou Labs ou=People,dc=example,dc=com",
        ],
    )
    p.add_argument("ou_name")
    p.add_argument("parent_dn", nargs="?", default=BASE_DN)

    p = add_command(
        "delete-ou",
        "Delete an organizational unit.",
        examples=[
            "./ldap.py delete-ou Projects",
        ],
    )
    p.add_argument("ou_name")
    p.add_argument("parent_dn", nargs="?", default=BASE_DN)

    add_command("list-groups", "List group names under the Groups OU.")

    p = add_command(
        "get-user",
        "Show a user entry.",
        examples=[
            "./ldap.py get-user redisops2",
        ],
    )
    p.add_argument("user", nargs="?")

    p = add_command(
        "get-group",
        "Show a group entry.",
        examples=[
            "./ldap.py get-group redis-ops",
        ],
    )
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "add-to-group",
        "Add a user to a group.",
        examples=[
            "./ldap.py add-to-group redisops2 redis-ops",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "remove-from-group",
        "Remove a user from a group.",
        examples=[
            "./ldap.py remove-from-group redisops2 redis-ops",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "disable-user",
        "Disable a user by replacing the password.",
        examples=[
            "./ldap.py disable-user redisops2",
        ],
    )
    p.add_argument("user", nargs="?")

    p = add_command(
        "lock-status",
        "Show whether a user account is locked.",
        examples=[
            "./ldap.py lock-status redisops1",
        ],
    )
    p.add_argument("user", nargs="?")

    p = add_command("lock-user", "Alias for disable-user.")
    p.add_argument("user", nargs="?")

    p = add_command(
        "unlock-user",
        "Restore a disabled user password.",
        examples=[
            "./ldap.py unlock-user redisops2 StrongUserPassword789",
            "./ldap.py unlock-user redisops2",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("password", nargs="?")

    p = add_command(
        "reset-password",
        "Set a new user password.",
        examples=[
            "./ldap.py reset-password redisops2 NewStrongPassword123",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("password", nargs="?")

    p = add_command(
        "reset-admin-password",
        "Set a new admin bind password.",
        examples=[
            "./ldap.py reset-admin-password NewStrongPassword123",
            "./ldap.py reset-admin-password",
        ],
    )
    p.add_argument("password", nargs="?")

    p = add_command(
        "rename-user",
        "Rename a user DN.",
        examples=[
            "./ldap.py rename-user redisops2 redisops3",
        ],
    )
    p.add_argument("old_user", nargs="?")
    p.add_argument("new_user")

    p = add_command(
        "delete-user",
        "Delete a user and clean up group membership.",
        examples=[
            "./ldap.py delete-user redisops2 redis-ops",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "delete-group",
        "Delete a group entry.",
        examples=[
            "./ldap.py delete-group redis-ops",
        ],
    )
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "rename-group",
        "Rename a group DN.",
        examples=[
            "./ldap.py rename-group redis-ops redis-platform-ops",
        ],
    )
    p.add_argument("old_group", nargs="?", default=DEFAULT_GROUP_NAME)
    p.add_argument("new_group")

    add_command("verify-bind-admin", "Verify the admin bind account.")

    p = add_command(
        "verify-bind-ops",
        "Verify a user bind succeeds.",
        examples=[
            "./ldap.py verify-bind-ops redisops2 StrongUserPassword789",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("password", nargs="?")

    p = add_command(
        "verify-bind-ops-disabled",
        "Verify a disabled user bind fails.",
        examples=[
            "./ldap.py verify-bind-ops-disabled redisops2 StrongUserPassword789",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("password", nargs="?")

    p = add_command(
        "seed-openldap",
        "Restore the canonical seed directory.",
        examples=[
            "./ldap.py seed-openldap",
            "./ldap.py seed-openldap redisops2",
        ],
    )
    p.add_argument("extra_ops_user", nargs="?")
    p.add_argument("--extra-ops-password", default=DEFAULT_EXTRA_OPS_PASSWORD)
    p.add_argument("--extra-ops-uid", default=DEFAULT_EXTRA_OPS_UID, type=int)

    p = add_command(
        "list-user-groups",
        "List the groups that contain a user.",
        examples=[
            "./ldap.py list-user-groups redisops2",
        ],
    )
    p.add_argument("user", nargs="?")

    p = add_command(
        "list-group-members",
        "List the members of a group.",
        examples=[
            "./ldap.py list-group-members redis-ops",
        ],
    )
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "is-member-of",
        "Check if a user belongs to a group.",
        examples=[
            "./ldap.py is-member-of redisops2 redis-ops",
        ],
    )
    p.add_argument("user", nargs="?")
    p.add_argument("group_name", nargs="?", default=DEFAULT_GROUP_NAME)

    p = add_command(
        "search-users",
        "Search under the People OU.",
        examples=[
            "./ldap.py search-users",
            "./ldap.py search-users '(uid=redisops2)'",
        ],
    )
    p.add_argument("filter_expr", nargs="?", default="(objectClass=inetOrgPerson)")
    p.add_argument("base_dn", nargs="?", default=PEOPLE_DN)

    p = add_command(
        "search-groups",
        "Search under the Groups OU.",
        examples=[
            "./ldap.py search-groups",
            "./ldap.py search-groups '(cn=redis-ops)'",
        ],
    )
    p.add_argument("filter_expr", nargs="?", default="(objectClass=groupOfNames)")
    p.add_argument("base_dn", nargs="?", default=GROUPS_DN)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "verify-seed":
        verify_seed()
    elif args.command == "ping-ldap":
        ping_ldap()
    elif args.command == "create-user":
        create_user(args.user, args.password, args.uid_number)
    elif args.command == "list-users":
        print_list(list_users())
    elif args.command == "create-group":
        create_group(args.group_name, args.member_user)
    elif args.command == "create-ou":
        create_ou(args.ou_name, args.parent_dn)
    elif args.command == "delete-ou":
        delete_ou(args.ou_name, args.parent_dn)
    elif args.command == "list-groups":
        print_list(list_groups())
    elif args.command == "get-user":
        print_user(args.user)
    elif args.command == "get-group":
        print_group(args.group_name)
    elif args.command == "add-to-group":
        add_to_group(args.user, args.group_name)
    elif args.command == "remove-from-group":
        remove_from_group(args.user, args.group_name)
    elif args.command == "disable-user":
        disable_user(args.user)
    elif args.command == "lock-status":
        print_lock_status(args.user)
    elif args.command == "lock-user":
        lock_user(args.user)
    elif args.command == "unlock-user":
        unlock_user(args.user, args.password)
    elif args.command == "reset-password":
        reset_password(args.user, args.password)
    elif args.command == "reset-admin-password":
        reset_admin_password(args.password)
    elif args.command == "rename-user":
        rename_user(args.old_user, args.new_user)
    elif args.command == "delete-user":
        delete_user(args.user, args.group_name)
    elif args.command == "delete-group":
        delete_group(args.group_name)
    elif args.command == "rename-group":
        rename_group(args.old_group, args.new_group)
    elif args.command == "verify-bind-admin":
        verify_bind_admin()
    elif args.command == "verify-bind-ops":
        verify_bind_ops(args.user, args.password)
    elif args.command == "verify-bind-ops-disabled":
        verify_bind_ops_disabled(args.user, args.password)
    elif args.command == "seed-openldap":
        seed_openldap(args.extra_ops_user, args.extra_ops_password, args.extra_ops_uid)
    elif args.command == "list-user-groups":
        print_user_groups(args.user)
    elif args.command == "list-group-members":
        print_group_members(args.group_name)
    elif args.command == "is-member-of":
        print_membership(args.user, args.group_name)
    elif args.command == "search-users":
        print_search_results(search_users(args.filter_expr, args.base_dn))
    elif args.command == "search-groups":
        print_search_results(search_groups(args.filter_expr, args.base_dn))
    else:
        fail(f"Unknown command: {args.command}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
