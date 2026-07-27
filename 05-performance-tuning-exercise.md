# Chapter 5 Lab: Performance Tuning

## Objective

Run a simple benchmark and compare results before and after one tuning change.

## Prerequisites

| Item | Requirement |
| --- | --- |
| Redis target | A non-production Redis instance |
| Benchmark tool | `redis-benchmark`; `memtier_benchmark` if available |
| Host tools | `top`, `vmstat`, `iostat`, or `sysstat` |
| Existing lab instance | If you completed [Chapter 10 Lab](./10-understanding-essential-redis-concepts-exercise.md), you may reuse the same test instance |

## redis-benchmark

| Tool | Summary |
| --- | --- |
| `redis-benchmark` | Built-in Redis load generator for quick throughput and latency checks. |
| Strength | Easy baseline, repeatable tests, common Redis command coverage. |
| Limit | Less representative than a real application workload. |
| Common options | Clients, total requests, pipelining, random key selection, cluster mode, CSV output. |


## Setup

| Step | Action |
| --- | --- |
| 1 | Install the benchmark and host inspection tools on the CentOS 8 test host. |
| 2 | Confirm the Redis endpoint is isolated from production traffic. |
| 3 | Record baseline `INFO` output before benchmarking. |
| 4 | Verify the host has CPU, memory, and I/O inspection tools. |

```bash
sudo yum install -y redis sysstat procps-ng
redis-benchmark --help | head -n 5
```

### Optional tool check

If `memtier_benchmark` is available in your lab image, verify it too:

```bash
memtier_benchmark --help | head -n 5
```

If it is not installed, set it up first. On CentOS 8 this is often done from the EPEL repository or from the lab image provided by the instructor.

Example setup flow:

```bash
sudo yum install -y epel-release
sudo yum install -y memtier_benchmark
memtier_benchmark --help | head -n 5
```

If your environment does not provide a package, use the lab-approved binary or container image instead of inventing a custom build during class.

| Tool | Best for | Strength | Limitation |
| --- | --- | --- | --- |
| `redis-benchmark` | Quick baseline and simple command tests | Easy to run and already available with Redis tooling | Less representative of a real application workload |
| `memtier_benchmark` | Mixed workloads and realistic traffic patterns | Closer to actual read/write ratios and multi-threaded clients | May need separate installation and more setup |

| Rule | Recommendation |
| --- | --- |
| Baseline | Run `redis-benchmark` first. |
| Realism | Run `memtier_benchmark` next if available. |

## Verification

Before benchmarking, confirm the server responds and the baseline is visible:

```text
redis-cli -h <host> -p <port> PING
redis-cli -h <host> -p <port> INFO server
redis-cli -h <host> -p <port> INFO memory
```

## Diagnostics

| Symptom | First check |
| --- | --- |
| Results change between runs | Make sure no other workload is sharing the instance. |
| Throughput is inconsistent | Check host CPU, memory, and storage saturation. |
| Benchmark looks noisy | Rerun with identical parameters before comparing changes. |

## Tool Exercises

### 1. `redis-benchmark` baseline

Run a default benchmark:

```bash
redis-benchmark -h <host> -p <port>
```

Sample output to interpret:

```text
====== PING_INLINE ======
  100000 requests completed in 1.12 seconds
  50 parallel clients
  3 bytes payload
  keep alive: 1
99.00% <= 1 milliseconds
89285.71 requests per second
```

What to note:

| Signal | What to look for |
| --- | --- |
| Throughput | Requests per second |
| Latency | Tail latency distribution |
| Fit | Whether the result meets your workload target |

### 2. `redis-benchmark` with concurrency and pipelining

Run a heavier test:

```bash
redis-benchmark -h <host> -p <port> -c 100 -P 16 -n 100000
```

Sample output to interpret:

```text
====== SET ======
  100000 requests completed in 0.95 seconds
  100 parallel clients
  3 bytes payload
99.00% <= 2 milliseconds
105263.16 requests per second
```

What to note:

| Compare | Why |
| --- | --- |
| Throughput | Check against the baseline |
| Latency | Check whether queueing increased |
| Outcome | Decide whether pipelining helped |

### 3. `redis-benchmark` for selected commands

```bash
redis-benchmark -h <host> -p <port> -t set,get -n 50000 -c 50
```

Sample output to interpret:

```text
====== SET ======
  50000 requests completed in 0.61 seconds
  50 parallel clients
  3 bytes payload
97.00% <= 1 milliseconds
81967.21 requests per second

====== GET ======
  50000 requests completed in 0.45 seconds
  50 parallel clients
  3 bytes payload
98.00% <= 1 milliseconds
111111.11 requests per second
```

What to note:

| Item | Why it matters |
| --- | --- |
| Read/write split | Read and write performance may differ |
| Command mix | Different commands have different costs |
| Single number | One result rarely describes the whole workload |

### 4. `redis-benchmark` with authentication or TLS

```bash
redis-benchmark -h <host> -p <port> --tls --user <user> -a <password> -n 50000
```

What to note:

| Item | Why it matters |
| --- | --- |
| Secure vs non-secure | Compare only when that difference is meaningful |
| Auth model | Use the same model as production clients |

### 5. `redis-cli --latency`

Run a live latency check while another benchmark is active:

```bash
redis-cli -h <host> -p <port> --latency
```

Sample output to interpret:

```text
min: 0, max: 4, avg: 0.25, samples: 1000
```

What to note:

| Field | Meaning |
| --- | --- |
| `min` | Fastest observed latency |
| `max` | Slowest observed latency |
| `avg` | Average latency |
| spikes | Whether load creates visible spikes |

### 6. `memtier_benchmark`

Run a mixed workload:

```bash
memtier_benchmark --server=<host> --port=<port> --protocol=redis --clients=50 --threads=4 --ratio=1:10 --test-time=60
```

Sample output to interpret:

```text
4        Threads
50       Clients
1:1      Ratio
60 sec   Test time
Ops/sec: 81500
Latency: 1.20 ms
```

What to note:

- mixed read/write ratio
- latency under a more realistic workload
- whether the result is more representative than the simplest Redis benchmark

Typical field meanings:

| Field | Meaning |
| --- | --- |
| `Threads` | Worker threads memtier is using |
| `Clients` | Parallel connections active |
| `Ratio` | Read/write mix, such as `1:1` or `1:9` |
| `Ops/sec` | Completed operations per second |
| `Latency` | Average observed latency during the run |

Practical interpretation:

| Rule | Interpretation |
| --- | --- |
| High ops/sec | Useful only if latency stays within target |
| Compare tools | Compare against `redis-benchmark` for the same host and workload style |
| Write-heavy slowdown | Persistence or storage is likely the constraint |

Good vs bad run guide:

| Result pattern | What it usually means | Next action |
| --- | --- | --- |
| High ops/sec, low latency, stable numbers | The host is handling the workload well | Keep the configuration and document the baseline |
| Throughput rises but latency rises sharply too | Queueing or saturation is starting | Reduce concurrency or inspect CPU and storage |
| Write-heavy run is slower | Persistence or storage may be limiting | Check AOF/RDB settings and disk performance |
| Latency is unstable at modest load | The environment may have noise or network issues | Repeat the test and compare host-level metrics |
| CPU or I/O stays high while throughput plateaus | The workload is constrained by the host | Decide whether to tune, scale, or rebalance |

### 7. Host-level tools

Run host-level checks while the benchmark is active:

```bash
vmstat 1
iostat -x 1
top
```

Sample `vmstat` output to interpret:

```text
r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st
2  0      0  84212  12344 156780    0    0    12    18  150  300 35  5 58  2  0
```

What to note:

| Field | Meaning |
| --- | --- |
| `us` / `sy` | CPU pressure |
| `wa` | I/O wait |
| `r` / `b` | Queueing and blocked tasks |

Sample `iostat` output to interpret:

```text
Device            rrqm/s   wrqm/s     r/s     w/s   rMB/s   wMB/s  await  %util
vda                 0.00     1.00    5.00   45.00    0.10    2.50   1.20   75.0
```

What to note:

| Field | Meaning |
| --- | --- |
| `await` | Storage wait time |
| `%util` | Disk saturation risk |
| rising writes | May explain persistence-related latency spikes |


### 8. Tune Cluster Manager UI session timeout

Increase the Cluster Manager UI session timeout in one of these ways:

| Method | Steps |
| --- | --- |
| UI | Go to `https://ca01:8443` > `Cluster > Security > Preferences` > `Edit` > set `Session timeout` > save |
| `rladmin` | `rladmin cluster config cm_session_timeout_minutes <number_of_minutes>` |
| Example | `rladmin cluster config cm_session_timeout_minutes 60` |


## Tasks

| # | Task |
| --- | --- |
| 1 | Run a baseline `redis-benchmark` test. |
| 2 | Run a higher-concurrency `redis-benchmark` test and compare it to the baseline. |
| 3 | Run a command-specific benchmark for `GET` and `SET`. |
| 4 | Run a secure benchmark using the auth or TLS settings used by the environment. |
| 5 | Run `redis-cli --latency` while a benchmark is active. |
| 6 | Run `memtier_benchmark` if available and compare it to `redis-benchmark`. |
| 7 | Run `vmstat`, `iostat`, or `top` and identify the likely bottleneck. |
| 8 | State whether the workload appears CPU-bound, memory-bound, storage-bound, or network-sensitive. |

## Deliverable

Document:

| Item | What to record |
| --- | --- |
| Baseline result | Initial benchmark output |
| Changed parameter | What you changed between runs |
| New result | Output after the change |
| Short interpretation | What the change means |
| Host-level observation | One CPU/memory/I/O note |
| Bottleneck conclusion | CPU-, memory-, storage-, or network-bound |

## Success Criteria

The learner can explain how one workload or configuration change affects Redis performance and identify the likely hardware or platform bottleneck.

## Best-Practices Check

Use these questions to confirm the learner also understands the performance best-practice side of the chapter:

| Question | Expected idea |
| --- | --- |
| Avoid oversized keys | Compact data modeling reduces memory waste |
| Hot keys | They create uneven load and bottlenecks |
| p95 / p99 vs average | Tail latency is the better service-quality signal |
| TTL usage | TTLs help control memory and retention |
| Benchmark before/after | Repeat testing proves whether a tuning change helped |
