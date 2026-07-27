# Redis Benchmark Report Template

Use this template to document Redis benchmark runs consistently. It is intended for lab exercises, tuning reviews, capacity planning, and pre-production validation.

## 1. Test Summary

- Test name:
- Date:
- Performed by:
- Environment:
- Purpose of test:
- Redis version:
- Deployment type:
  Example: Standalone, primary-replica, cluster

## 2. Target System Details

- Hostname or cluster name:
- Operating system:
- CPU details:
- Total memory:
- Storage type:
  Example: SSD, NVMe, cloud block storage
- Network location:
  Example: same host, same LAN, cross-region

## 3. Redis Configuration Snapshot

- Persistence mode:
  Example: RDB, AOF, both, disabled
- TLS enabled:
- Authentication enabled:
- `maxmemory`:
- Eviction policy:
- Replication enabled:
- Cluster enabled:
- Modules enabled:

## 4. Benchmark Tool Details

- Tool used:
  Example: `redis-benchmark`, `memtier_benchmark`, `redis-cli --latency`
- Tool version:
- Command used:

```text
Paste the full benchmark command here
```

- Test duration:
- Number of requests:
- Concurrent clients:
- Pipeline depth:
- Read/write ratio:
- Data size assumptions:

## 5. Workload Description

- Commands tested:
- Key size:
- Value size:
- Dataset size:
- Local or remote benchmark:
- Special conditions:
  Example: TLS enabled, background save active, replica sync active

## 6. Redis Benchmark Results

### Throughput

- Requests per second:
- Peak throughput observed:
- Sustained throughput observed:

### Latency

- Average latency:
- p95 latency:
- p99 latency:
- Maximum latency:

### Errors

- Connection failures:
- Rejected commands:
- Timeouts:
- Other errors:

## 7. Host-Level Observations

### CPU

- Average CPU usage:
- Peak CPU usage:
- Notes:

### Memory

- Average memory usage:
- Peak memory usage:
- Fragmentation observations:
- Evictions observed:

### Storage

- Disk utilization:
- I/O wait:
- Persistence impact observed:

### Network

- Network throughput:
- Packet loss or retransmits if known:
- Latency concerns:

## 8. Interpretation

### Overall Assessment

- Did the benchmark meet the target goal?
- Was throughput acceptable?
  Example check: Did the system sustain the planned peak workload plus reserve headroom?
- Was latency acceptable?
  Example check: Did average, p95, and p99 stay within the agreed service target?
- Was the result stable over time?
  Example check: Did throughput and latency remain consistent during the test instead of degrading after a short burst?

### Likely Bottleneck

- CPU-bound
- Memory-bound
- Storage-bound
- Network-sensitive
- Application-pattern issue
- No clear bottleneck observed

### Reasoning

Write a short explanation of why the above bottleneck conclusion was chosen.

## 9. Recommendations

- Recommended configuration changes:
- Recommended infrastructure changes:
- Recommended application changes:
- Recommended follow-up tests:

## 10. Before and After Comparison

Use this section when testing a tuning change.

| Metric | Baseline | Updated Test | Change |
|---|---|---|---|
| Requests per second |  |  |  |
| Average latency |  |  |  |
| p95 latency |  |  |  |
| p99 latency |  |  |  |
| CPU usage |  |  |  |
| Memory usage |  |  |  |

## 11. Final Conclusion

Summarize:

- Whether the system is ready for the intended workload
- The biggest risk found
- The next action that should be taken
