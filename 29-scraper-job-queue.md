# Scraper Job Queue

## Scope

This chapter shows a practical scraper-service architecture where Redis is used as the job queue.

The flow is:

- an API server accepts scrape requests
- Redis stores pending jobs
- worker processes pull jobs from Redis and perform the scraping
- results are stored in Redis, Postgres, files, or another result store

## Why Redis Fits This Pattern

Redis is a good fit for a scraper queue because it gives:

- fast enqueue and dequeue operations
- simple worker coordination
- blocking consumption when workers wait for new jobs
- optional TTL or retry support for temporary job state

Typical use cases:

- website scraping jobs
- data extraction pipelines
- periodic site checks
- URL enrichment tasks
- content harvesting workflows

## Architecture Overview

```mermaid
flowchart LR
    A[API server] --> B[Redis job queue]
    B --> C[Worker 1]
    B --> D[Worker 2]
    C --> E[Result store]
    D --> E[Result store]
```

## End-to-End Flow

1. A client submits a scrape request to the API server.
2. The API server validates the request and stores a job in Redis.
3. Worker processes consume jobs from Redis.
4. A worker performs the scrape.
5. The worker stores the result in the chosen result store.
6. The API or client later reads the result from the store.

Example target:

- The scraping path should stay asynchronous so the API request does not wait for the remote website to finish responding.

## Queue Design

For a simple queue, Redis lists are easy to use.

Example queue key:

- `scrape:jobs`

Example job payload:

```text
RPUSH scrape:jobs "https://example.com/product/1001"
RPUSH scrape:jobs "https://example.com/product/1002"
```

Worker pull:

```text
BLPOP scrape:jobs 0
```

Why this fits:

- jobs are processed in FIFO order
- workers wait efficiently using blocking pop
- the queue is simple to explain and operate

Example target:

- The worker should receive jobs in enqueue order and should not busy-wait for work.

## API Server Responsibilities

The API server should:

1. Validate the scrape request.
2. Create a job ID.
3. Store the job payload and metadata.
4. Push the job to the Redis queue.
5. Return the job ID to the client.

Example metadata model:

- `scrape:job:<id>` hash for job details
- `scrape:jobs` list for pending job IDs or URLs

Example commands:

```text
HSET scrape:job:1001 url "https://example.com/product/1001" status queued created_at 1716718000
RPUSH scrape:jobs 1001
HGETALL scrape:job:1001
```

## Worker Responsibilities

The worker should:

1. Pull a job from Redis.
2. Read the job metadata.
3. Perform the scrape.
4. Store the result.
5. Mark the job as completed or failed.

Example status flow:

```text
HSET scrape:job:1001 status running
HSET scrape:job:1001 status done result_key result:1001
```

Why this fits:

- Redis keeps the queue and job state fast
- the worker can update status as the job moves through the pipeline
- the application can inspect failed or in-progress jobs later

## Result Store Options

The result store can be:

- Redis
- Postgres
- files
- object storage

### Redis Result Store

Use Redis when the result is short-lived or needs to be read quickly.

Example:

```text
HSET result:1001 title "Sample Product" price "19.99" status "ok"
```

### Postgres Result Store

Use Postgres when the result needs relational reporting, joins, or long-term storage.

### File-Based Result Store

Use files when the result is a large blob or report artifact.

Practical note:

- Redis is the queue and coordination layer in this design, but not necessarily the final system of record for the scraped content.

## Retry and Failure Handling

Scraper jobs fail for common reasons:

- network timeout
- site anti-bot behavior
- invalid URL
- transient server failure

Recommended pattern:

1. Mark the job as failed.
2. Record the failure reason.
3. Increment a retry counter.
4. Requeue only if the retry policy allows it.

Example fields:

- `status`
- `attempts`
- `last_error`
- `updated_at`

Example target:

- The queue should keep failures visible so operators can inspect them without losing job history.

## Operational Notes

- Keep queue payloads small.
- Store the larger job metadata separately from the queue item when needed.
- Track job status so operators know what is pending, running, failed, or complete.
- Define a retry policy before the scraper is used in production.
- If jobs must not be lost, consider Streams or an additional durability layer.

## Common Mistakes

- putting the entire scraped document directly into the queue item
- not tracking job status separately from queue membership
- using Pub/Sub for scrape work that must not be lost
- not defining a retry policy
- not separating the queue from the final result store

## Summary

Redis is a practical job queue for a scraper service when the API should accept requests quickly and workers should process them asynchronously.

The standard pattern is:

- API server accepts the request
- Redis stores the pending work
- workers pull and process jobs
- results are saved in the appropriate result store
