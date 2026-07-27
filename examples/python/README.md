# Python Examples

This directory contains small Python utilities for generating or loading sample data into Redis.

## Notebook Exercises

- [Chapter 26: Python with Redis](./ch26_python_with_redis.ipynb)

## User Profile Loader

`user_profiles.py` creates random user profile data, stores it in Redis hashes, and can look up a stored profile by key.
It can also add a random `note` field up to a configured maximum size so you can test larger, more variable values.

If the target endpoint returns a Redis Cluster redirect, the loader automatically retries with a cluster-aware connection.

### Install

```bash
python3 -m pip install -r examples/python/requirements.txt
```

### Run

```bash
python3 examples/python/user_profiles.py import --host 192.168.123.11 --port 12000 --count 1000
```

To include a variable-size note field:

```bash
python3 examples/python/user_profiles.py import \
  --host 192.168.123.11 \
  --port 12000 \
  --count 1000 \
  --note-max-size 5000
```

### Count loaded profiles

```bash
python3 examples/python/user_profiles.py count \
  --host 192.168.123.11 \
  --port 12000
```

### Delete all profile keys

```bash
python3 examples/python/user_profiles.py delete-all \
  --host 192.168.123.11 \
  --port 12000
```

### Redis Enterprise / TLS example

```bash
python3 examples/python/user_profiles.py import \
  --tls \
  --host 192.168.123.11 \
  --port 12000 \
  --username default \
  --password '<password>' \
  --count 1000
```

### Look up one profile by key

```bash
python3 examples/python/user_profiles.py lookup \
  --host 192.168.123.11 \
  --port 12000 \
  --key user:profile:1
```

### Useful flags

- `import` subcommand flags:
  - `--count`: number of profiles to generate, default `1000`
  - `--start-id`: first numeric user id, default `1`
  - `--prefix`: Redis key prefix, default `user:profile:`
  - `--batch-size`: number of records to write per pipeline batch, default `100`
  - `--note-max-size`: maximum size in bytes for a random `note` field, default `0` skips the field
  - `--replace`: overwrite keys if they already exist
  - `--seed`: generate reproducible data
- shared connection flags:
  - `--tls`: enable TLS when connecting to Redis
  - `--username` / `--password`: Redis auth credentials
- `lookup` subcommand flags:
  - `--key`: fetch one Redis hash by key and print the reconstructed profile object
- `count` subcommand:
  - prints how many profile keys match the prefix
- `delete-all` subcommand:
  - deletes all profile keys that match the prefix

### Output

The script prints progress while loading data and ends with a summary of how many profiles were inserted.
