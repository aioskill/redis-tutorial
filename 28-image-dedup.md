# Image Similarity and Dedup

## Scope

This chapter covers two related vector-search use cases:

- image similarity search
- deduplication and near-duplicate detection

It focuses on the practical data model and decision flow used when Redis is part of a vector-enabled media or content workflow.

Practical note:

- these patterns depend on a Redis distribution or module set that supports vector indexing and similarity search
- the operational model is still useful even if the exact command syntax varies by product

## Why Redis Fits These Use Cases

Redis is useful here when the application needs:

- low-latency similarity checks
- metadata filtering
- frequent content updates
- fast top-N retrieval of nearest matches
- operational integration with content or media workflows

Common examples include:

- product image matching
- duplicate media detection
- similar design asset discovery
- near-duplicate content review
- deduplication of support articles or product descriptions

## Shared Workflow

Most image and deduplication workflows follow the same pattern:

1. Convert the image or document into an embedding.
2. Store the embedding with metadata in Redis.
3. Search for nearby vectors at query time.
4. Compare the returned candidates with the threshold for “similar enough.”
5. Take the appropriate action: display, merge, flag, or reject.

```mermaid
flowchart TD
    A[Image or content] --> B[Embedding generation]
    B --> C[Store vector + metadata]
    C --> D[Similarity search]
    D --> E{Above threshold?}
    E -->|Yes| F[Mark as similar or duplicate]
    E -->|No| G[Store as new item]
```

## Common Data Model

Keep the content record separate from the embedding but link them by ID.

Example structure:

- `media:<id>` hash for source metadata
- `media:<id>:variant:<n>` hash for derived or chunked content
- vector index for the embeddings

Example metadata fields:

- source
- content_type
- file_name
- checksum
- created_at
- tags
- owner

Example target:

- The application should be able to locate a similar item and also explain which stored record it matched.

## Image Similarity Search

Image similarity search finds visually similar images rather than exact matches.

### Typical Workflow

1. Convert the image into an embedding using the application’s model pipeline.
2. Store the embedding with image metadata.
3. Query Redis with a new image embedding.
4. Return the top-N visually similar images.
5. Apply metadata filters such as product category or content type.

### Practical Examples

- product image matching
- duplicate media detection
- similar design asset discovery
- catalog enrichment

### Why This Fits

- visually similar items can be found even if the files are not identical
- the application can mix vector similarity with metadata filters
- low-latency retrieval helps when users are browsing media interactively

Example target:

- An uploaded product image should return the most visually similar catalog images within a small result set.

## Deduplication and Near-Duplicate Detection

Deduplication compares new content against existing content to see whether it is effectively the same or very similar.

### Typical Workflow

1. Generate an embedding for the new content.
2. Search for nearest matches in Redis.
3. Compare the top candidate score against a deduplication threshold.
4. If the score is high enough, flag it as a duplicate or near-duplicate.
5. If not, store it as a new record.

### Practical Examples

- duplicate support tickets
- similar knowledge articles
- near-duplicate product descriptions
- repeated media assets

### Why This Fits

- duplicate detection is a similarity problem
- Redis can return the top candidate very quickly
- the application can decide whether a candidate is a hard duplicate or just a similar record

Example target:

- A new support article should be flagged if it is nearly identical to an existing article before it is published.

## Threshold and Decision Design

Similarity search usually needs a threshold.

Common decision outcomes:

- `new`
- `similar`
- `duplicate`

Practical note:

- The threshold should be tested with real sample data rather than guessed.
- False positives can block valid content, and false negatives can allow clutter.

## Practical Retrieval Design

When building these applications:

- store the raw content or reference path separately from the embedding
- keep metadata on every item
- define what “duplicate” means for the business
- use metadata filters to reduce false matches
- return the source record or asset ID with the result

## Operational Notes

- Recompute embeddings when the source content changes.
- Use a clear threshold policy for duplicate detection.
- Measure query latency and candidate quality before production rollout.
- Decide whether the dedup action is advisory, manual-review, or automatic.
- Keep the embedding source version in metadata if the model may change over time.

## Common Mistakes

- treating every high-similarity result as a duplicate without a threshold policy
- storing only the vector and not the source metadata
- forgetting to re-embed after content changes
- using similarity search without a business rule for what to do next
- confusing exact duplicate detection with semantic similarity

## Summary

Redis can support image similarity search and deduplication when the application needs to compare content by meaning or visual likeness rather than exact binary identity.

The core pattern is:

- embed the content
- store the vector and metadata
- search for nearest matches
- compare against a threshold
- flag, merge, or accept the item based on the result
