#!/usr/bin/env python3
"""Generate random user profiles, load them into Redis, or look them up.

Defaults:
  - 1000 profiles
  - keys: user:profile:<id>
  - values: Redis hashes with profile fields
  - optional note field with random variable-length content

Examples:
  python3 examples/python/user_profiles.py import --host 192.168.123.11 --port 12000 --count 1000
  python3 examples/python/user_profiles.py count --host 192.168.123.11 --port 12000
  python3 examples/python/user_profiles.py list-keys --host 192.168.123.11 --port 12000
  python3 examples/python/user_profiles.py show-all --host 192.168.123.11 --port 12000
  python3 examples/python/user_profiles.py lookup --host 192.168.123.11 --port 12000 --key user:profile:1
"""

from __future__ import annotations

import argparse
import os
import random
import string
import sys
from dataclasses import dataclass
from typing import Iterable, TypeVar

import redis
# Used to detect Redis Cluster redirect responses and retry with cluster-aware connections.
from redis.exceptions import MovedError


FIRST_NAMES = [
    "Aarav", "Asha", "Ishaan", "Mira", "Rohan", "Anika", "Vikram", "Neha",
    "Kabir", "Pooja", "Sanjay", "Priya", "Arjun", "Sneha", "Nina", "Rahul",
]

LAST_NAMES = [
    "Sharma", "Patel", "Iyer", "Reddy", "Kapoor", "Gupta", "Nair", "Mehta",
    "Khan", "Singh", "Bose", "Chopra", "Desai", "Joshi", "Menon", "Verma",
]

CITIES = [
    "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Pune", "Chennai",
    "Kolkata", "Ahmedabad", "Jaipur", "Kochi",
]

COUNTRIES = ["IN", "SG", "US", "AE", "GB", "DE", "FR"]
ROLES = ["admin", "analyst", "ops", "support", "viewer", "developer"]
STATUSES = ["active", "pending", "inactive"]
T = TypeVar("T")


@dataclass(frozen=True)
class Profile:
    user_id: int
    first_name: str
    last_name: str
    email: str
    city: str
    country: str
    role: str
    status: str
    age: int
    score: int
    note: str = ""

    @property
    def key(self) -> str:
        return f"user:profile:{self.user_id}"

    def to_mapping(self) -> dict[str, str]:
        mapping = {
            "user_id": str(self.user_id),
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": f"{self.first_name} {self.last_name}",
            "email": self.email,
            "city": self.city,
            "country": self.country,
            "role": self.role,
            "status": self.status,
            "age": str(self.age),
            "score": str(self.score),
        }
        if self.note:
            mapping["note"] = self.note
        return mapping

    @classmethod
    def from_mapping(cls, key: str, mapping: dict[str, str], prefix: str = "user:profile:") -> "Profile":
        user_id_text = key.removeprefix(prefix)
        if not user_id_text.isdigit():
            raise ValueError(f"Key {key!r} does not match expected profile key prefix {prefix!r}")
        return cls(
            user_id=int(user_id_text),
            first_name=mapping["first_name"],
            last_name=mapping["last_name"],
            email=mapping["email"],
            city=mapping["city"],
            country=mapping["country"],
            role=mapping["role"],
            status=mapping["status"],
            age=int(mapping["age"]),
            score=int(mapping["score"]),
            note=mapping.get("note", ""),
        )


def random_suffix(rng: random.Random, length: int = 6) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(rng.choice(alphabet) for _ in range(length))


def random_note(rng: random.Random, max_size: int) -> str:
    if max_size <= 0:
        return ""
    alphabet = string.ascii_letters + string.digits
    length = rng.randint(1, max_size)
    return "".join(rng.choice(alphabet) for _ in range(length))


def make_profile(user_id: int, rng: random.Random, note_max_size: int = 0) -> Profile:
    first_name = rng.choice(FIRST_NAMES)
    last_name = rng.choice(LAST_NAMES)
    city = rng.choice(CITIES)
    country = rng.choice(COUNTRIES)
    role = rng.choice(ROLES)
    status = rng.choice(STATUSES)
    age = rng.randint(18, 70)
    score = rng.randint(0, 1000)
    email = f"{first_name.lower()}.{last_name.lower()}{random_suffix(rng)}@example.com"
    note = random_note(rng, note_max_size)
    return Profile(
        user_id=user_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        city=city,
        country=country,
        role=role,
        status=status,
        age=age,
        score=score,
        note=note,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate random user profiles, load them into Redis, or look them up."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_connection_args(cmd: argparse.ArgumentParser) -> None:
        cmd.add_argument("--host", default=os.getenv("REDIS_HOST", "127.0.0.1"))
        cmd.add_argument("--port", type=int, default=int(os.getenv("REDIS_PORT", "6379")))
        cmd.add_argument("--db", type=int, default=int(os.getenv("REDIS_DB", "0")))
        cmd.add_argument("--username", default=os.getenv("REDIS_USERNAME"))
        cmd.add_argument("--password", default=os.getenv("REDIS_PASSWORD"))
        cmd.add_argument("--tls", action="store_true", default=os.getenv("REDIS_TLS", "").lower() in {"1", "true", "yes"})
        cmd.add_argument("--prefix", default="user:profile:")

    import_parser = subparsers.add_parser("import", help="Generate random profiles and insert them into Redis.")
    add_connection_args(import_parser)
    import_parser.add_argument("--count", type=int, default=1000)
    import_parser.add_argument("--start-id", type=int, default=1)
    import_parser.add_argument("--batch-size", type=int, default=100)
    import_parser.add_argument("--seed", type=int, default=None, help="Optional random seed for reproducible data.")
    import_parser.add_argument(
        "--note-max-size",
        type=int,
        default=0,
        help="Optional maximum size in bytes for a random note field. Set to 0 to disable.",
    )
    import_parser.add_argument("--replace", action="store_true", help="Overwrite existing keys if present.")

    count_parser = subparsers.add_parser("count", help="Count profile keys in Redis.")
    add_connection_args(count_parser)

    list_keys_parser = subparsers.add_parser("list-keys", help="Print all profile keys in Redis.")
    add_connection_args(list_keys_parser)

    show_all_parser = subparsers.add_parser("show-all", help="Print each profile key and value as a dictionary.")
    add_connection_args(show_all_parser)

    delete_parser = subparsers.add_parser("delete-all", help="Delete all profile keys from Redis.")
    add_connection_args(delete_parser)
    delete_parser.add_argument("--batch-size", type=int, default=200)

    lookup_parser = subparsers.add_parser("lookup", help="Fetch one profile by key and print the reconstructed object.")
    add_connection_args(lookup_parser)
    lookup_parser.add_argument("--key", required=True, help="Redis key to fetch, for example user:profile:1")

    return parser.parse_args()


def connect(args: argparse.Namespace, cluster: bool = False) -> redis.Redis:
    connection_kwargs = {
        "host": args.host,
        "port": args.port,
        "decode_responses": True,
    }
    if args.username:
        connection_kwargs["username"] = args.username
    if args.password:
        connection_kwargs["password"] = args.password
    if args.tls:
        connection_kwargs["ssl"] = True
    # https://redis.readthedocs.io/en/stable/connections.html
    if cluster:
        try:
            from redis.cluster import RedisCluster
        except ImportError as exc:  # pragma: no cover - depends on redis-py version
            raise RuntimeError("Cluster support is unavailable in the installed redis package") from exc
        return RedisCluster(**connection_kwargs)
    connection_kwargs["db"] = args.db
    return redis.Redis(**connection_kwargs)


def batched(iterable: Iterable[T], batch_size: int) -> Iterable[list[T]]:
    batch: list[T] = []
    for item in iterable:
        batch.append(item)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def lookup_profile(client: redis.Redis, key: str, prefix: str) -> Profile:
    profile_data = client.hgetall(key)
    if not profile_data:
        raise KeyError(f"Profile key not found: {key}")
    return Profile.from_mapping(key, profile_data, prefix=prefix)


def execute_import_batch(client: redis.Redis, batch: list[Profile], args: argparse.Namespace) -> None:
    pipe = client.pipeline(transaction=False)
    for profile in batch:
        key = f"{args.prefix}{profile.user_id}"
        if args.replace:
            pipe.delete(key)
        pipe.hset(key, mapping=profile.to_mapping())
    pipe.execute()


def profile_keys(client: redis.Redis, prefix: str) -> list[str]:
    return list(client.scan_iter(match=f"{prefix}*"))


def profile_records(client: redis.Redis, prefix: str) -> list[tuple[str, dict[str, str]]]:
    records: list[tuple[str, dict[str, str]]] = []
    for key in client.scan_iter(match=f"{prefix}*"):
        records.append((key, client.hgetall(key)))
    return records


def import_profiles(args: argparse.Namespace) -> int:
    """Import profiles and transparently retry in cluster mode if Redis redirects writes."""
    rng = random.Random(args.seed)
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    profiles = (
        make_profile(user_id, rng, args.note_max_size)
        for user_id in range(args.start_id, args.start_id + args.count)
    )
    total = 0

    for batch in batched(profiles, args.batch_size):
        try:
            execute_import_batch(client, batch, args)
        except MovedError:
            if cluster_mode:
                raise
            print(
                "INFO: Redis redirected the write to another shard; retrying import in cluster mode.",
                file=sys.stderr,
            )
            client = connect(args, cluster=True)
            client.ping()
            cluster_mode = True
            execute_import_batch(client, batch, args)
        total += len(batch)
        print(f"Inserted {total}/{args.count} profiles", flush=True)

    print(
        f"Done. Inserted {args.count} profiles into Redis at {args.host}:{args.port} "
        f"(db={args.db}, tls={args.tls})."
    )
    return 0


def lookup_profile_command(args: argparse.Namespace) -> int:
    """Look up a single profile and transparently retry in cluster mode if Redis redirects."""
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        profile = lookup_profile(client, args.key, args.prefix)
    except MovedError:
        if cluster_mode:
            raise
        client = connect(args, cluster=True)
        client.ping()
        cluster_mode = True
        try:
            profile = lookup_profile(client, args.key, args.prefix)
        except (KeyError, ValueError, redis.RedisError) as exc:
            print(f"ERROR: could not load profile from {args.key!r}: {exc}", file=sys.stderr)
            return 1
    except (KeyError, ValueError, redis.RedisError) as exc:
        print(f"ERROR: could not load profile from {args.key!r}: {exc}", file=sys.stderr)
        return 1

    print(profile)
    return 0


def count_profiles_command(args: argparse.Namespace) -> int:
    """Count profile keys and transparently retry in cluster mode if Redis redirects."""
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        count = sum(1 for _ in client.scan_iter(match=f"{args.prefix}*"))
    except MovedError:
        if cluster_mode:
            raise
        client = connect(args, cluster=True)
        client.ping()
        cluster_mode = True
        count = sum(1 for _ in client.scan_iter(match=f"{args.prefix}*"))
    print(count)
    return 0


def list_keys_command(args: argparse.Namespace) -> int:
    """Print all profile keys and transparently retry in cluster mode if Redis redirects."""
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        keys = profile_keys(client, args.prefix)
    except MovedError:
        if cluster_mode:
            raise
        client = connect(args, cluster=True)
        client.ping()
        cluster_mode = True
        keys = profile_keys(client, args.prefix)

    for key in keys:
        print(key)
    return 0


def show_all_command(args: argparse.Namespace) -> int:
    """Print each profile key and value as a dictionary, retrying in cluster mode if Redis redirects."""
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        records = profile_records(client, args.prefix)
    except MovedError:
        if cluster_mode:
            raise
        client = connect(args, cluster=True)
        client.ping()
        cluster_mode = True
        records = profile_records(client, args.prefix)

    for key, value in records:
        print({"key": key, "value": value})
    return 0


def delete_all_profiles_command(args: argparse.Namespace) -> int:
    """Delete all profile keys and transparently retry in cluster mode if Redis redirects."""
    client = connect(args)
    cluster_mode = False

    try:
        client.ping()
    except redis.RedisError as exc:
        print(f"ERROR: could not connect to Redis at {args.host}:{args.port}: {exc}", file=sys.stderr)
        return 1

    try:
        keys = profile_keys(client, args.prefix)
    except MovedError:
        if cluster_mode:
            raise
        client = connect(args, cluster=True)
        client.ping()
        cluster_mode = True
        keys = profile_keys(client, args.prefix)
    if not keys:
        print(f"No profile keys found with prefix {args.prefix!r}")
        return 0

    deleted = 0
    for batch in batched((key for key in keys), args.batch_size):
        try:
            pipe = client.pipeline(transaction=False)
            for key in batch:
                pipe.delete(key)
            pipe.execute()
        except MovedError:
            if cluster_mode:
                raise
            client = connect(args, cluster=True)
            client.ping()
            cluster_mode = True
            pipe = client.pipeline(transaction=False)
            for key in batch:
                pipe.delete(key)
            pipe.execute()
        deleted += len(batch)
        print(f"Deleted {deleted}/{len(keys)} profiles", flush=True)

    print(f"Done. Deleted {len(keys)} profile keys from Redis at {args.host}:{args.port}.")
    return 0


def main() -> int:
    args = parse_args()
    if args.command == "import":
        return import_profiles(args)
    if args.command == "lookup":
        return lookup_profile_command(args)
    if args.command == "count":
        return count_profiles_command(args)
    if args.command == "list-keys":
        return list_keys_command(args)
    if args.command == "show-all":
        return show_all_command(args)
    if args.command == "delete-all":
        return delete_all_profiles_command(args)
    print(f"ERROR: unknown command {args.command!r}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
