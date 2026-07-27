# Usage of Modules

## Scope

This chapter explains Redis modules, why they matter in Redis Enterprise, and how to validate them.

Note:

- module availability depends on the Redis distribution or platform
- not every deployment supports the same module set

## Where to Download Modules

Use the source that matches your Redis platform.

### Official Redis Module Sources

For Redis distributions that require downloads, start with the official Redis pages:

- https://redis.io/downloads/

For module packages and release information, use:

- https://download.redis.io/redis-stable/modules/

Key points:

- Use official Redis downloads, not third-party mirrors.
- Match the module version to the Redis server and support policy.

### Redis Enterprise

In Redis Enterprise, modules are usually managed through the platform package, catalog, or approved upload workflow, not by manually loading a `.so` file.

## What Redis Modules Are

Redis modules add capabilities beyond the built-in command set, such as search, JSON, time series, graph, or probabilistic structures.

## Why Use Modules

- Add specialized functionality without changing the application architecture
- Move logic closer to the data
- Support richer query and analytics patterns

## Typical Module Categories

### How Modules Extend Redis

```mermaid
flowchart LR
    Core[Core Redis Engine] --> Types[Native Data Types]
    Core --> Modules[Optional Modules]
    Modules --> Search[Search]
    Modules --> JSON[JSON]
    Modules --> TS[Time Series]
    Modules --> Prob[Probabilistic Structures]
```

- Search and indexing
- JSON document handling
- Time-series processing
- Bloom filter families
- Graph workloads where supported

### Redis Search In Brief

Redis Search adds indexed querying on top of Redis data structures. Use it when you need:

- full-text search over document content
- exact-match filtering with tag fields
- numeric range filtering and sorting
- index metadata inspection for operational validation

Key points:

- Search is for document-style lookup more expressive than key lookup.
- Treat it as a platform capability with version and compatibility checks.

### Probabilistic Data Structures In Brief

Redis probabilistic data structures give compact approximate answers instead of exact membership or counts. Use them when you need:

- fast membership checks with Bloom filters
- low-memory probabilistic tracking for large item sets
- a pre-check before a more expensive lookup or write path

Key points:

- They trade exactness for efficiency.
- Bloom filters can say an item may exist, but cannot guarantee it.
- Validate sizing and operational impact before use.

## Deployment Considerations

- Confirm Redis version compatibility
- Verify vendor support and lifecycle status
- Check memory overhead
- Review backup and restore impact
- Test upgrades in staging first
- Keep steady-state memory below about 80 percent of safe capacity and avoid persistent p95 latency regression

Treat module choice as a platform decision, because supportability, backups, and upgrades can change materially once a module is production-facing.

## Operational Risks

- Modules can increase memory use
- New commands can affect backup, replication, or persistence behavior
- Bad version combinations can break startup or runtime behavior
- Monitoring, backup, and restore checks may need updates

## Best Practices

- Load only approved modules
- Track module versions in change records
- Benchmark module-heavy workloads separately
- Document module-specific backup and recovery steps
- Keep a tested rollback plan

## Validation

After a module is enabled:

- confirm the module is loaded
- verify the commands are available
- run a small functional test
- monitor memory and latency
- functional checks should pass with no unexpected errors, and resource growth should stay within agreed service limits

## Summary

Modules extend Redis significantly, but they should be treated as production dependencies with explicit support, compatibility testing, backup awareness, and operational validation. Time series modules still need deliberate retention, label design, and rollout discipline.

## Exercises

The exercises below restore the lab material from chapter history.

### Practical Lab: JSON Module in Redis Enterprise

Use this checklist after the JSON module is enabled.

#### 1. Confirm Module Availability

1. Confirm in Cluster Manager that the database has the approved JSON module.
2. Verify you are using the intended test database.
3. Capture the module inventory or database config page if available.

```text
MODULE LIST
```

Expected result: the JSON module appears in the module list.

#### 2. Create The JSON Document

Create a JSON document with nested fields and an array:

```text
JSON.SET item:1 $ '{"name":"Noise-cancelling Bluetooth headphones","description":"Wireless Bluetooth headphones with noise-cancelling technology","connection":{"wireless":true,"type":"Bluetooth"},"price":99.98,"stock":25,"colors":["black","silver"]}'
```

Meaning:

- `JSON.SET` stores the document at root path `$`
- nested objects and arrays become part of the document

Keep JSON keys and paths consistent, and model one Redis key per document.

#### 3. Read JSON Data

Read the full document:

```text
JSON.GET item:1 $
```

Read a nested field:

```text
JSON.GET item:1 $.connection
```

Expected result: `JSON.GET` returns the stored document or the requested path.

#### 4. Update JSON Values

Increment a numeric field:

```text
JSON.NUMINCRBY item:1 $.stock -1
```

Append a value to an array:

```text
JSON.ARRAPPEND item:1 $.colors '"blue"'
```

Expected result:

- `JSON.NUMINCRBY` changes the numeric field in place
- `JSON.ARRAPPEND` extends the array and returns the new length

When appending a string to a JSON array, wrap it as `'"value"'`.

#### 5. Delete JSON Data

Delete a nested object:

```text
JSON.DEL item:1 $.connection
```

Delete the whole document:

```text
JSON.DEL item:1 $
```

Expected result:

- `JSON.DEL` removes the targeted path
- deleting the root removes the key

Use the command matrix below as a quick reminder:

Command matrix:

- `JSON.SET`
  - creates or replaces JSON documents and fields
  - example:

    ```text
    JSON.SET item:1 $ '{"name":"speaker","stock":10}'
    ```
- `JSON.GET`
  - reads a full document or a path
  - example:

    ```text
    JSON.GET item:1 $.name
    ```
- `JSON.NUMINCRBY`
  - increments numeric values
  - example:

    ```text
    JSON.NUMINCRBY item:1 $.stock -1
    ```
- `JSON.ARRAPPEND`
  - appends values to an array
  - example:

    ```text
    JSON.ARRAPPEND item:1 $.tags '"wireless"'
    ```
- `JSON.DEL`
  - deletes a JSON path or the full document
  - example:

    ```text
    JSON.DEL item:1 $.stock
    ```

#### 6. End-to-End Validation

Confirm the full JSON workflow:

1. create a document
2. read a nested field
3. update a numeric field
4. append to an array
5. delete a nested object
6. verify the remaining document

```text
JSON.SET item:2 $ '{"name":"speaker","price":25.99,"stock":10,"tags":["audio","office"]}'
JSON.GET item:2 $
JSON.NUMINCRBY item:2 $.stock -2
JSON.ARRAPPEND item:2 $.tags '"wireless"'
JSON.DEL item:2 $.price
JSON.GET item:2 $
```

Expected result:

- the document can be created
- nested values can be read
- numeric values can be updated
- arrays can be appended
- selected paths can be deleted
- the remaining document matches the expected state

### Practical Lab: Search Module in Redis Enterprise

Use this checklist after the search module is enabled.

#### 1. Confirm Module Availability

1. Confirm in Cluster Manager that the database has the approved search module.
2. Verify you are using the intended test database.
3. Capture the module inventory or database config page if available.

```text
MODULE LIST
```

Expected result: the search module appears in the module list.

#### 2. Create The Search Index

Create an index on hash documents with text, tag, and numeric fields:

```text
FT.CREATE idx:products ON HASH PREFIX 1 doc: SCHEMA title TEXT WEIGHT 5.0 description TEXT category TAG SORTABLE price NUMERIC SORTABLE in_stock NUMERIC SORTABLE
```

Meaning:

- `title` and `description` are full-text searchable fields
- `category` is a tag field for exact-match filtering
- `price` and `in_stock` are numeric fields for range filtering and sorting

Use `TEXT` for free-form text, `TAG` for exact categories, and `NUMERIC` for price or quantity ranges.

#### 3. Add Documents

Add product documents as Redis hashes:

```text
HSET doc:1001 title "Wireless Headphones" description "Noise-cancelling Bluetooth headphones" category audio price 99.98 in_stock 25
HSET doc:1002 title "Portable Speaker" description "Bluetooth speaker for office and travel" category audio price 59.50 in_stock 12
HSET doc:1003 title "Desk Lamp" description "Adjustable LED lamp for desk use" category office price 39.99 in_stock 18
```

Expected result:

- the hash keys are created under the `doc:` prefix
- the search index ingests the new documents

#### 4. Search Documents

Search by text:

```text
FT.SEARCH idx:products headphones
```

Search by tag:

```text
FT.SEARCH idx:products @category:{audio}
```

Search by numeric range:

```text
FT.SEARCH idx:products @price:[50 100]
```

Expected result:

- text queries return matching product documents
- tag queries return exact category matches
- numeric queries return documents within the requested range

`FT.SEARCH` is for full-text and field-filtered document retrieval; use `TAG` for exact categories and `NUMERIC` for ranges.

Use the command matrix below as a quick reference:

Command matrix:

- `FT.CREATE`
  - creates the search index and defines the indexed fields
  - example:

    ```text
    FT.CREATE idx:products ON HASH PREFIX 1 doc: SCHEMA title TEXT description TEXT category TAG price NUMERIC in_stock NUMERIC
    ```
- `FT.SEARCH`
  - searches documents by text, tag, and numeric field filters
  - example:

    ```text
    FT.SEARCH idx:products "@category:{audio} headphones"
    ```
- `FT.INFO`
  - returns index statistics and schema details
  - example:

    ```text
    FT.INFO idx:products
    ```
- `FT.DROPINDEX`
  - removes the index and, with `DD`, optionally deletes the underlying documents
  - example:

    ```text
    FT.DROPINDEX idx:products DD
    ```

#### 5. Inspect Index Metadata

Check index information:

```text
FT.INFO idx:products
```

This typically helps verify:

- document count
- schema fields
- index size
- indexing status

Expected result:

- the document count reflects the number of indexed hashes
- the schema shows the `TEXT`, `TAG`, and `NUMERIC` fields you defined

#### 6. Delete Documents Or Drop The Index

Delete one document key:

```text
DEL doc:1002
```

Search again to confirm the document is gone:

```text
FT.SEARCH idx:products speaker
```

Drop the index when you are done:

```text
FT.DROPINDEX idx:products DD
```

Expected result:

- deleting the document key removes it from the searchable dataset
- dropping the index cleans up the search metadata and, with `DD`, removes the documents too

#### 7. End-To-End Validation

Confirm the full search workflow:

1. create an index
2. add documents
3. search by text
4. search by tag
5. search by numeric range
6. inspect index metadata
7. delete a document
8. drop the index

```text
FT.CREATE idx:validation ON HASH PREFIX 1 doc: SCHEMA title TEXT description TEXT category TAG price NUMERIC in_stock NUMERIC
HSET doc:2001 title "Office Chair" description "Ergonomic chair for desk work" category office price 149.99 in_stock 7
HSET doc:2002 title "Wireless Mouse" description "Compact Bluetooth mouse" category office price 29.99 in_stock 30
FT.SEARCH idx:validation chair
FT.SEARCH idx:validation @category:{office}
FT.SEARCH idx:validation @price:[20 150]
FT.INFO idx:validation
DEL doc:2002
FT.SEARCH idx:validation mouse
FT.DROPINDEX idx:validation DD
```

Expected result:

- the index can be created
- the documents can be added
- text, tag, and numeric searches return the expected results
- index metadata reflects the indexed dataset
- deleting a document removes it from subsequent searches
- dropping the index cleans up the lab data

### Practical Lab: Probabilistic Data Structures Module in Redis Enterprise

Use this checklist after the probabilistic data structures module is enabled.

#### 1. Confirm Module Availability

1. Confirm in Cluster Manager that the database has the approved probabilistic data structures module.
2. Verify you are using the intended test database.
3. Capture the module inventory or database config page if available.

```text
MODULE LIST
```

Expected result: the probabilistic data structures module appears in the module list.

#### 2. Create The Bloom Filter

Create a Bloom filter with an expected capacity and false-positive rate:

```text
BF.RESERVE bf:users 0.01 1000
```

Meaning:

- `0.01` is the target false-positive rate
- `1000` is the expected capacity

Size the filter for the expected working set, keep the false-positive rate low enough, and remember that Bloom filters cannot prove absence.

#### 3. Add Items

Add one or more items to the Bloom filter:

```text
BF.ADD bf:users alice
BF.MADD bf:users bob carol dave
```

Expected result:

- the filter records the items
- the add command returns whether the item was newly observed or already present

Use Bloom filters when you want a fast membership check before a more expensive lookup.

#### 4. Check Membership

Check one item:

```text
BF.EXISTS bf:users alice
```

Check multiple items:

```text
BF.MEXISTS bf:users alice eve frank
```

Expected result:

- known inserted items should return `1`
- items that were not added should usually return `0`
- a `1` result means the item may exist, not that it definitely exists

#### 5. Inspect Metadata

Check filter information:

```text
BF.INFO bf:users
```

This typically helps verify:

- capacity
- size
- number of filters
- items inserted
- expansion factor

Expected result:

- the capacity reflects the expected design
- the size remains within the planned memory budget
- the inserted item count matches the data you loaded

Use the command matrix below as a quick reference:

Command matrix:

- `BF.RESERVE`
  - creates the Bloom filter with the chosen false-positive rate and capacity
  - example:

    ```text
    BF.RESERVE bf:users 0.01 1000
    ```
- `BF.ADD` / `BF.MADD`
  - adds one or more items to the filter
  - examples:

    ```text
    BF.ADD bf:users alice
    BF.MADD bf:users bob carol dave
    ```
- `BF.EXISTS` / `BF.MEXISTS`
  - checks whether one or more items may exist in the filter
  - examples:

    ```text
    BF.EXISTS bf:users alice
    BF.MEXISTS bf:users alice eve frank
    ```
- `BF.INFO`
  - returns filter statistics and sizing details
  - example:

    ```text
    BF.INFO bf:users
    ```
- `DEL`
  - removes the Bloom filter key when you are done with the lab
  - example:

    ```text
    DEL bf:users
    ```

#### 6. Delete The Filter

Remove the Bloom filter when the exercise is complete:

```text
DEL bf:users
```

Expected result:

- the filter key is removed from Redis
- membership checks on that key no longer work

#### 7. End-To-End Validation

Confirm the full probabilistic-data-structures workflow:

1. create a Bloom filter
2. add items
3. check membership
4. inspect metadata
5. delete the filter

```text
BF.RESERVE bf:validation 0.01 100
BF.MADD bf:validation alice bob carol
BF.EXISTS bf:validation alice
BF.MEXISTS bf:validation alice dave
BF.INFO bf:validation
DEL bf:validation
```

Expected result:

- the Bloom filter can be created
- items can be added successfully
- membership checks return the expected results
- metadata reflects the filter configuration
- the filter can be removed cleanly

## Lab

### Objective

Check understanding of why Redis modules require careful validation in Redis Enterprise, and how the common module families differ in practice.

### Prerequisites

- Completion of the modules chapter is recommended before answering
- A Redis Enterprise database with the module enabled
- If you are checking module sources separately, use the official Redis downloads page or the platform-approved module catalog, not third-party package mirrors

### Setup

- No setup is required for this quiz

### Verification

- Review the module compatibility and operational impact sections before answering
- Confirm you are using a Redis Enterprise database with the module enabled

### Diagnostics

- If you are unsure, revisit the chapter sections on module availability, platform-managed module activation, and upgrade impact

### Questions

1. What is a Redis module?
2. Name two reasons to use a module.
3. Why must module compatibility be checked before enabling it?
4. How can modules affect performance or memory usage?
5. Why should module changes be tested in staging first?

### Practical Lab: Time Series Module in Redis Enterprise

Use this checklist after the module is enabled.

#### 1. Confirm Module Availability

1. Confirm in the Cluster Manager UI that the database is configured with the approved module.
2. Verify the database you are using is the intended module-enabled test database.
3. If your platform exposes a module inventory or database configuration page, capture that evidence.

```text
MODULE LIST
```

Expected result:

- the time-series module should appear in the module list

#### 2. Create The Series

Create the time series with retention and labels:

```text
TS.CREATE ts:cpu:server01 RETENTION 604800000 LABELS host server01 metric cpu env prod
```

Meaning:

- `RETENTION 604800000` keeps samples for 7 days in milliseconds
- `LABELS` attach searchable metadata

Practical recommendation:

- define retention intentionally
- keep the naming pattern and label model consistent

#### 3. Add Samples

Add samples with automatic and explicit timestamps:

```text
TS.ADD ts:cpu:server01 * 62.5
```

Add a sample with an explicit timestamp:

```text
TS.ADD ts:cpu:server01 1712300000000 64.2
```

Add multiple samples:

```text
TS.MADD ts:cpu:server01 1712300000000 61.1 ts:cpu:server01 1712300060000 63.4
```

Expected result:

- samples arrive in the expected time order
- the write rate stays within the tested capacity of the environment

#### 4. Read Data

Read the latest sample:

```text
TS.GET ts:cpu:server01
```

Read a time range:

```text
TS.RANGE ts:cpu:server01 1712300000000 1712303600000
```

Read a reversed time range:

```text
TS.REVRANGE ts:cpu:server01 1712303600000 1712300000000
```

Expected result:

- `TS.GET` returns the most recent sample
- `TS.RANGE` returns samples for the requested time window

#### 5. Aggregate By Time Window

Get average CPU usage in 5-minute buckets:

```text
TS.RANGE ts:cpu:server01 1712300000000 1712303600000 AGGREGATION avg 300000
```

Other useful aggregations often include:

- `min`
- `max`
- `sum`
- `count`
- `last`

Practical recommendation:

- use aggregation for dashboards and reports instead of pulling every raw sample

#### 6. Query By Labels

Find time series keys by label filters:

```text
TS.QUERYINDEX metric=cpu env=prod
```

Example series:

```text
TS.CREATE ts:cpu:server01 RETENTION 604800000 LABELS host server01 metric cpu env prod
```

Label meaning:

- `host=server01`
- `metric=cpu`
- `env=prod`

Note:

- `metric` and `env` are example label names, not reserved Redis keywords.
- `TS.QUERYINDEX` matches labels exactly; wildcard patterns like `host=server*` are not supported.
- Supported filter forms include:
  - `label=value`
  - `label!=value`
  - `label=(value1,value2,...)`
  - `label!=(value1,value2,...)`
  - `label=`
  - `label!=`

OR-style example:

```text
TS.QUERYINDEX env=(prod,staging)
```

This returns series whose `env` label is either `prod` or `staging`.

Note:

- when you use multiple label filters together, Redis matches all of them, so `metric=cpu env=(prod,staging)` means CPU series in either production or staging.

Expected result:

- the query returns only the keys whose labels match both conditions

Use the commands below based on the problem you are solving:

Command matrix:

- `TS.QUERYINDEX`
  - filters by labels
  - returns matching series keys
  - example:

    ```text
    TS.QUERYINDEX metric=cpu env=prod
    ```
- `TS.RANGE` / `TS.REVRANGE`
  - reads one series
  - can filter by timestamp or value
  - can aggregate samples
  - examples:

    ```text
    TS.RANGE ts:cpu:server01 1712300000000 1712303600000 FILTER_BY_VALUE 0 100
    TS.REVRANGE ts:cpu:server01 1712303600000 1712300000000 AGGREGATION avg 300000
    ```
- `TS.MRANGE` / `TS.MREVRANGE`
  - filters multiple series by labels
  - can aggregate and group results
  - examples:

    ```text
    TS.MRANGE - + FILTER metric=cpu env=prod
    TS.MREVRANGE - + FILTER metric=cpu env=(prod,staging)
    ```
- `TS.DEL`
  - deletes samples from one series by timestamp range
  - does not use label filters
  - example:

    ```text
    TS.DEL ts:cpu:server01 1712300000000 1712300600000
    ```

#### 7. Create Downsampling Rules

Create the destination series:

```text
TS.CREATE ts:cpu:server01:avg_5m RETENTION 2592000000 LABELS host server01 metric cpu rollup avg_5m env prod
```

Create a rule that rolls raw values into 5-minute averages:

```text
TS.CREATERULE ts:cpu:server01 ts:cpu:server01:avg_5m AGGREGATION avg 300000
```

Practical recommendation:

- use raw series for short retention and downsampled series for longer retention to control memory growth
- validate that the destination rollup key exists before creating the rule, otherwise the rule creation will fail

#### 8. Inspect Metadata

Check series information:

```text
TS.INFO ts:cpu:server01
```

This typically helps verify:

- retention
- chunk information
- labels
- memory usage

### Success Criteria

- the module is enabled and visible in the database
- the time series can be created and written to
- read and range queries return the expected samples
- label queries return the expected matching series
- downsampling rules produce a rollup series
- metadata inspection confirms labels and retention
