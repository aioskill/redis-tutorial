# Redis Lua Cheat Sheet

## When To Use Lua

Use Lua when you need:

- atomic read-modify-write logic
- conditional updates
- rate limiting
- short server-side decision making

Do not use Lua when:

- a normal Redis command is enough
- the script would scan large data sets
- the script would run for a long time
- the logic is better kept in application code

## Core Commands

- `EVAL` runs a script directly
- `EVALSHA` runs a cached script by SHA1
- `SCRIPT LOAD` stores a script and returns its SHA1
- `SCRIPT EXISTS` checks whether a script is cached
- `SCRIPT FLUSH` removes cached scripts
- `SCRIPT KILL` stops a running script in safe cases

## Key Rule

- Put Redis key names in `KEYS`
- Put non-key values in `ARGV`

Example:

```text
EVAL "return redis.call('GET', KEYS[1])" 1 app:flag
```

## Basic Script Template

```text
EVAL "
local value = redis.call('GET', KEYS[1])
if not value then
  redis.call('SET', KEYS[1], ARGV[1])
  return ARGV[1]
end
return value
" 1 app:mode safe
```

## Common Patterns

### Atomic Counter With TTL

```text
EVAL "
local value = redis.call('INCR', KEYS[1])
if value == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return value
" 1 rate:login:192.168.1.10 60
```

### Conditional Update

```text
EVAL "
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
local limit = tonumber(ARGV[1])
if current < limit then
  redis.call('INCR', KEYS[1])
  return 1
end
return 0
" 1 quota:user:1001 10
```

### Simple Lock

```text
EVAL "
if redis.call('EXISTS', KEYS[1]) == 0 then
  redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2])
  return 1
end
return 0
" 1 lock:job:1001 token-abc 30
```

### Search a List

```text
EVAL "
local items = redis.call('LRANGE', KEYS[1], 0, -1)
local matches = {}
for _, v in ipairs(items) do
  if string.find(v, ARGV[1], 1, true) then
    table.insert(matches, v)
  end
end
return matches
" 1 mylist error
```

## Return Values

- string: `return 'ok'`
- number: `return 1`
- table: `return {1, 2, 3}`
- Redis reply: `return redis.call('PING')`

## Lua Pattern Matching

- `string.find(value, pattern)` uses Lua patterns
- `string.find(value, text, 1, true)` does a plain substring search

Use the plain substring form when you want literal matching.

## Cluster Notes

- Scripts that touch multiple keys must use keys in the same hash slot
- Use hash tags to keep related keys together

Example:

```text
rate:{user:1001}:daily
rate:{user:1001}:hourly
```

## Best Practices

- keep scripts short
- avoid large loops
- use deterministic logic
- validate key types before writing
- cache scripts with `SCRIPT LOAD`
- prefer `EVALSHA` for repeat use
- test in staging before production

## Common Checks

- `SCRIPT EXISTS <sha1>`
- `SCRIPT LOAD "<script>"`
- `EVALSHA <sha1> <numkeys> ...`
- `SCRIPT FLUSH`

## Quick Decision Guide

- one-step update: use a normal Redis command
- multi-step atomic logic: use Lua
- large read/search jobs: use application code or a search index
- queueing with ack/retry: prefer Streams

## Summary

Lua is best for short, atomic, server-side Redis logic. It is not a replacement for a search engine, batch processor, or application architecture.
