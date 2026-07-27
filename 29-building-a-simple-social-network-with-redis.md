# Building a Simple Social Network with Redis

## Scope

This chapter shows how Redis can support a simple social-network-style application:

- user profiles
- status updates
- home timelines
- followers and following lists
- streaming and filtering of updates

The goal is to show the data model and read/write flow, not to build a full social product.

## Why Redis Fits Social-Network Patterns

Redis is a good fit for social-style workloads because it can:

- keep user state compact
- store recent activity quickly
- rank or order content for timelines
- maintain follower/following sets
- support fan-out or filtered delivery patterns

## Social Model Overview

```mermaid
flowchart TD
    A[User profile] --> B[Status update]
    B --> C[Followers list]
    C --> D[Home timeline]
    B --> E[Filtered stream]
    E --> D
```

## Users and Statuses

Store user profile data in a hash.

Example:

```text
HSET user:1001 name "Asha" bio "Redis developer" location "Pune"
HSET user:1002 name "Bob" bio "Platform engineer" location "Bengaluru"
```

Store each status update as a small record, then reference it from timelines or indexes.

Example status key:

- `status:<id>`

Example status data:

```text
HSET status:9001 user_id 1001 body "Learning Redis patterns" ts 1716717200
```

Why this fits:

- user profile data changes infrequently and fits well in a hash
- status records are compact and easy to reference by ID

Example target:

- The application should be able to fetch profile details quickly and store the latest status updates without rewriting large documents.

## Home Timeline

The home timeline is the ordered list of statuses a user sees when they open the app.

### Simple Pattern

Use a sorted set to keep recent or ranked timeline items.

Example:

```text
ZADD timeline:home:1001 1716717200 status:9001
ZADD timeline:home:1001 1716717260 status:9002
ZREVRANGE timeline:home:1001 0 9
```

Why this fits:

- sorted sets can order items by time or rank
- the application can fetch the latest entries quickly
- the timeline remains easy to trim and paginate

### Fan-Out Pattern

When a user posts a new status:

1. store the status record
2. identify followers
3. add the status to each follower’s timeline

This can be done in application code or with a background worker.

Example target:

- A follower should see new content appear in their home timeline without scanning every user record.

## Followers and Following Lists

Use sets to track relationship membership.

Example:

```text
SADD followers:1001 1002 1003
SADD following:1002 1001 1004
SMEMBERS followers:1001
SMEMBERS following:1002
```

Why this fits:

- membership checks are fast
- sets are ideal for “who follows whom”
- union or intersection can answer social relationship questions quickly

Example target:

- The system should be able to list followers or following users without scanning a large relational table each time.

## Posting or Deleting a Status Update

When a user posts a status:

1. write the status record
2. add the status ID to the author’s own timeline
3. fan it out to follower timelines if the design uses fan-out

When a status is deleted:

1. remove the status record
2. remove the status ID from the visible timelines or mark it deleted
3. leave audit logic to the application if needed

Why this fits:

- Redis makes it easy to update multiple small structures quickly
- the application controls whether deletes are hard deletes or soft deletes

Example target:

- Deleting a status should remove it from the user-visible timeline model and not leave orphaned display entries.

## Streaming API

If the application needs real-time feed delivery, Redis can also support a stream-based pattern.

### Data to be Streamed

Store updates in a stream:

```text
XADD stream:status * user_id 1001 body "Learning Redis patterns"
XADD stream:status * user_id 1002 body "Building a timeline"
```

### Serving the Data

Consumers can read from the stream and apply filtering or fan-out logic.

Example:

```text
XREAD COUNT 10 STREAMS stream:status 0
```

### Filtering Streamed Messages

Filter by:

- followed users
- location
- language
- topic tags

Why this fits:

- streams are better than Pub/Sub when the feed must be retained
- the application can replay or filter records later
- consumer groups can process the feed in controlled batches

Example target:

- The system should be able to consume status updates reliably and then filter them for the right audience.

## Practical Timeline Design

When building a simple Redis-backed social network:

- use hashes for profiles and status metadata
- use sets for followers and following lists
- use sorted sets for timelines and recent posts
- use streams when you need durable event handling

## Operational Notes

- Keep profile hashes small and focused.
- Use timestamps or scores to order timelines.
- Trim timelines so they do not grow forever.
- Decide whether your model is fan-out-on-write or fan-out-on-read.
- Use Streams when the feed must not be lost.

## Common Mistakes

- storing all profile and status data in one key
- using Pub/Sub for a timeline that must be replayable
- allowing timeline lists or sets to grow without trimming
- forgetting to remove deleted content from the timeline view
- mixing follower lists and timeline data in the same structure

## Summary

Redis can support a simple social network by combining:

- hashes for user data
- sets for follower relationships
- sorted sets for timeline ordering
- streams for durable feed delivery

This gives you a compact and fast model for user profiles, status updates, and home timelines.

