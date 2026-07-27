# Redis Lua Scripting

## Purpose

Redis supports Lua scripting so you can run multiple Redis commands as one atomic server-side operation. This is useful when the application needs to read data, decide what to do, and then update Redis without another client interleaving changes in the middle.

## Scope

This chapter focuses on practical Redis scripting for developers and operators:

- `EVAL` and `EVALSHA`
- script keys and arguments
- return values
- atomic behavior
- scripting best practices
- cluster considerations
- common operational risks

## Why Use Lua in Redis

Lua scripts are useful when you need:

- atomic read-modify-write behavior
- conditional updates
- rate limiting
- queue or lock coordination
- compact server-side logic

Practical rule:

- Use Lua when a multi-step Redis update must happen as one unit
- Use normal commands when the logic is simple enough and atomicity is not a problem

## How Redis Executes Lua

Redis runs the entire script on the server in one atomic step. While the script is running, other clients do not interleave commands into the middle of the script.

Important properties:

- the script sees a consistent Redis state for the keys it reads
- the script should be short and deterministic
- the script should not contain long-running loops
- the script should avoid external I/O

## Core Commands

### `EVAL`

Run a Lua script directly.

Example:

```text
EVAL "return 'hello'" 0
```

### `EVALSHA`

Run a previously loaded script by SHA1 hash.

Typical flow:

```text
SCRIPT LOAD "return 'hello'"
SCRIPT EXISTS <sha1>
EVALSHA <sha1> 0
```

### `SCRIPT` Commands

Useful supporting commands:

- `SCRIPT LOAD`
- `SCRIPT EXISTS`
- `SCRIPT FLUSH`
- `SCRIPT KILL`

## Keys and Arguments

Redis passes keys and arguments into Lua through `KEYS` and `ARGV`.

- `KEYS[1]`, `KEYS[2]`, etc. hold Redis key names
- `ARGV[1]`, `ARGV[2]`, etc. hold non-key parameters

Example:

```text
EVAL "
local current = redis.call('GET', KEYS[1])
if not current then
  redis.call('SET', KEYS[1], ARGV[1])
  return ARGV[1]
end
return current
" 1 app:config:mode safe
```

Practical note:

- keep all actual Redis keys in `KEYS`
- keep values, thresholds, and other parameters in `ARGV`

## Return Values

Lua scripts can return:

- a string
- a number
- a table
- a Redis command response

Examples:

```text
EVAL "return 1" 0
EVAL "return {1,2,3}" 0
EVAL "return redis.call('PING')" 0
```

## Common Patterns

### Atomic Counter with Expiration

Use this pattern for rate limiting or temporary counters.

```text
EVAL "
local value = redis.call('INCR', KEYS[1])
if value == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return value
" 1 rate:login:192.168.1.10 60
```

What this does:

- increments the counter
- sets the TTL only when the key is created
- keeps the entire sequence atomic

### Conditional Update

Use this pattern when the update should happen only if a condition is true.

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

### Simple Lock Pattern

Lua is often used to check and update lock state atomically.

```text
EVAL "
if redis.call('EXISTS', KEYS[1]) == 0 then
  redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2])
  return 1
end
return 0
" 1 lock:job:1001 token-abc 30
```

### Searching a List

You can search a list from Lua by reading the list and filtering the values in the script.

Example:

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

What this does:

- reads the full list with `LRANGE`
- searches each element in Lua using a plain substring match
- returns only the values that match the pattern

Practical warning:

- this is acceptable only for small lists
- large lists can make the script slow and block Redis while it runs
- if you need frequent pattern search, use a better data model than `LIST`

Better data models for search:

- `SET` when you need exact membership checks
- `HASH` when you need field-based lookup on structured records
- `STREAM` when you need ordered event history
- an application-side index when you need custom prefix or token search
- a Redis search/indexing feature when you need real text or pattern search

Practical rule:

- use `LIST` for ordered sequence processing, not for searchable text collections

## Best Practices

- keep scripts short
- use deterministic logic
- validate key names and argument counts
- prefer one purpose per script
- cache scripts with `SCRIPT LOAD` and `EVALSHA` when appropriate
- test scripts in staging before production

Operational caution:

- a bad script can block Redis while it runs
- long scripts can increase latency for all clients
- scripts that touch large data sets can create operational risk

## Clustered Database Considerations

In a clustered Redis Enterprise database, a Lua script runs on one shard at a time, so related keys should be designed to land together when a script needs to touch more than one key.

Practical implication:

- if a script touches multiple keys, keep those keys in the same shard group by using a shared hash tag when the database design requires it

Example:

```text
rate:{user:1001}:daily
rate:{user:1001}:hourly
```

The hash tag `{user:1001}` keeps the related keys together.

## Debugging and Verification

Helpful checks:

- `SCRIPT EXISTS <sha1>`
- `SCRIPT FLUSH`
- `EVALSHA` after loading the script

If a script fails:

- check syntax first
- check that the keys exist or are in the expected type
- check whether the script is using the correct key names
- check whether the related keys are designed to be handled together by the database shard layout

## When Not to Use Lua

Do not use Lua when:

- a normal Redis command is enough
- the logic is better handled in the application layer
- the script would need expensive loops or large scans
- the same behavior can be achieved more simply with transactions or data modeling

## Summary

Lua scripting gives Redis atomic server-side logic for cases where a single command is not enough. Use it for short, deterministic, operationally safe scripts, and avoid using it as a substitute for application design or batch processing.
