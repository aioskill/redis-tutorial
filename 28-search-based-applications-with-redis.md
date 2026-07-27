# Search-Based Applications with Redis

## Scope

This chapter covers search-oriented application patterns that can be built with Redis primitives:

- sorted indexes
- ranked result retrieval
- non-numeric sorting strategies
- ad targeting
- job search matching

The focus is on search support patterns that can be implemented with core Redis data structures, especially sets, hashes, and sorted sets.

## Why Redis Fits Search-Based Applications

Redis works well for certain search-style problems because it can:

- keep sorted candidate sets close to the application
- rank or reorder results quickly
- intersect or combine sets of candidates
- cache lookups and metadata
- answer top-N queries efficiently

Redis is not a full replacement for a dedicated text search engine when you need:

- stemming
- tokenization
- phrase search
- fuzzy search
- relevance ranking across large document collections

## Search Model Overview

```mermaid
flowchart TD
    A[Search request] --> B[Build candidate set]
    B --> C[Filter by tags, location, or category]
    C --> D[Apply ranking or score]
    D --> E[Return top-N results]
```

## Searching in Redis

Redis search-oriented applications usually work in two phases:

1. Build a candidate set using sets or sorted sets.
2. Rank or filter the candidates before returning the top results.

This is often enough for:

- dashboards
- recommendations
- ads
- job matching
- category-based lookup
- recent or popular items

Example target:

- The application should narrow a large dataset to a small, relevant result set without scanning every record on each request.

## Sorted Indexes

Sorted sets are the core building block for many Redis search patterns.

### Basic Pattern

Store a result ID as the member and a score as the sort value:

```text
ZADD search:articles 1001 article:1
ZADD search:articles 950 article:2
ZADD search:articles 1200 article:3
ZREVRANGE search:articles 0 9 WITHSCORES
```

Why this fits:

- the application can rank results quickly
- top-N retrieval is efficient
- scores can represent popularity, recency, relevance, or priority

### Sorting Search Results

Use a hash for metadata and a sorted set for ranking:

```text
HSET article:1 title "Redis patterns" category "database" author "Asha"
HSET article:2 title "Cache design" category "architecture" author "Bob"
ZADD search:articles 100 article:1 80 article:2
```

When the application needs the top matches:

1. read the ranked IDs from the sorted set
2. fetch the metadata from hashes
3. display the top results

This split keeps ranking separate from object storage.

### Non-Numeric Sorting with ZSETs

Redis sorted sets sort by numeric score, but the score can represent a ranking decision rather than a literal measurement.

Common examples:

- recency score
- popularity score
- relevance score
- priority score
- combined weighted score

Example:

```text
ZADD search:products 0.91 product:1001
ZADD search:products 0.88 product:1002
ZADD search:products 0.76 product:1003
```

In practice:

- the score may come from a business rule or an application scoring function
- a higher score means a better match
- the application can sort by that score without recomputing the whole dataset each time

Example target:

- The application should be able to return the best matches in a predictable order using one or more business scores.

## Ad Targeting

Ad targeting is a classic Redis search-style use case.

### Basic Model

Store ads in hashes and target criteria in sets or sorted sets.

Example data model:

- `ad:<id>` hash for ad metadata
- `target:interest:<topic>` set for candidate ads
- `target:geo:<region>` set for geo-restricted ads
- `target:score` sorted set for final ranking

Example:

```text
SADD target:interest:redis ad:1 ad:3
SADD target:geo:in ad:1 ad:2
SINTER target:interest:redis target:geo:in
ZADD target:score 120 ad:1 80 ad:2 140 ad:3
```

Search flow:

1. find the candidates that match the audience
2. rank them by score or priority
3. return the top ads

Why this fits:

- ad selection often starts with filters and ends with ranking
- Redis can intersect candidate sets quickly
- the final score is easy to keep in a sorted set

Example target:

- The system should choose the highest-priority matching ad without a full table scan on each request.

## Job Search

Job search is another natural fit for set and sorted-set indexing.

### Basic Model

Store job details in a hash and keep searchable indexes in sets.

Example:

```text
HSET job:1001 title "Redis Engineer" location "Pune" level "senior" type "full-time"
HSET job:1002 title "Platform Engineer" location "Bengaluru" level "mid" type "contract"

SADD index:location:pune job:1001
SADD index:level:senior job:1001
SADD index:type:full-time job:1001
```

Search flow:

1. choose the filters such as location, level, and type
2. intersect the matching sets
3. rank the final candidate IDs
4. fetch the job details from hashes

Example:

```text
SINTER index:location:pune index:level:senior index:type:full-time
```

Why this fits:

- filtering by structured attributes is fast with sets
- the application can combine filters before retrieving the final records
- ranking can be layered on top with a sorted set if needed

Example target:

- A job search page should return filtered and ranked results without repeated large-database scans.

## Practical Search Design

When building search-style features with Redis:

- use hashes for the record body
- use sets for exact filter membership
- use sorted sets for ranking
- keep the search index separate from the display record
- refresh indexes when records change

## Operational Notes

- Use `SINTER`, `SUNION`, or `SDIFF` for candidate filtering.
- Use `ZREVRANGE` or `ZRANGE` for ranked retrieval.
- Keep your index keys consistent and predictable.
- If the search need becomes full text or fuzzy search, use a dedicated search engine or a Redis Search module rather than forcing a set-only design.

## Common Mistakes

- trying to implement full-text search with only lists
- storing the entire searchable record only in one key without an index layer
- mixing ranking data and record data in the same structure
- using sorted sets without a clear scoring rule
- forgetting to update search indexes when the source record changes

## Summary

Redis can support search-oriented applications very effectively when the search problem is structured:

- sets are good for exact filters
- hashes are good for record data
- sorted sets are good for ranking

This makes Redis a practical choice for search-style features such as ads, jobs, dashboards, and other candidate-filtering and ranking workflows.

