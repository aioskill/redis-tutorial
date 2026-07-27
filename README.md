# Redis Training Documents

This repository contains Redis training material organized by chapter. Each topic is stored in a separate Markdown file for easy reading and maintenance.



## Day Wise Outline

### Day 1: Redis Architecture and Setup Cluster

1. [Introduction](./01-introduction-exercise.md)
2. [Overview of Redis](./02-overview-of-redis-exercise.md)
3. [Redis Architecture](./03-redis-architecture.md)  | [Lab](./03-redis-architecture-exercise.md)
4. [Redis Insight Tool](./04-redis-insight-tool.md)
5. [Redis 8 Lab Environment and Docker Cluster Setup](./33-redis-8-lab-environment-and-docker-cluster-setup.md)

### Day 2: Working with Data Types and Use Cases

1. [Redis Data Types and Operations](./10-redis-data-types-and-operations.md)
2. [Creating Real-Time Applications](./11-real-time-applications.md)
3. [Redis Real-Time Use Cases](./12-real-time-use-cases-exercise.md)
4. [Fraud and Anomaly Detection](./13-fraud-and-anomaly-detection-exercise.md)
5. [Usage of Modules](./15-usage-of-modules.md)
6. [Java with Spring Boot](./25-java-with-spring-boot.md)
7. [Python with Redis](./examples/python/ch26_python_with_redis.ipynb)
8. [Semantic Search and RAG](./27-semantic-search-rag.md)
9. [Image Similarity and Dedup](./28-image-dedup.md)
10. [Scraper Job Queue](./29-scraper-job-queue.md)

### Day 3: Performance Tuning and Patching

1. [Performance Tuning](./05-performance-tuning.md)
2. [Configuration of Alerts in Redis Enterprise](./06-configuration-of-alerts-in-redis-enterprise.md)
3. [Top Monitoring Metrics for Redis Enterprise](./07-top-monitoring-metrics.md)
4. [Patching and Upgrade](./09-patching-upgrade.md)
5. [Metrics and Alerts](./14-metrics-and-alerts.md)
6. [Find Shard for Key](./20-find-shard-for-key-exercise.md)
7. [Scaling Redis Database](./21-scaling-redis-database.md)
8. [Redis Configurations](./24-redis-configurations.md)
9. [Reducing Memory Use in Redis](./30-reducing-memory-use-in-redis.md)
10. [Scaling Redis for Reads, Writes, and Complex Queries](./31-scaling-redis-for-reads-writes-and-complex-queries.md)

### Day 4: Backup, Restore, Import, Export

1. [Backup and Restore](./17-backup-restore.md)
2. [Import and Export](./17-backup-restore.md#import-and-export)

### Day 5: Redis Security

1. [Redis Authentication Models](./16-ldap-setup-and-authentication-in-redis.md)
2. [Data Encryption](./22-data-encryption.md)
3. [Handling ACLs](./23-handling-acls.md)
4. [Encryption at Rest in Redis](./32-encryption-at-rest-in-redis.md)

## Additional Reference

- [Redis FAQ](./FAQ.md)
- [Benchmark Report Template](./BENCHMARK-REPORT-TEMPLATE.md)
- [Redis CLI Commands Guide](./REDIS-CLI-COMMANDS-GUIDE.md)
- [Redis CLI Commands Lab](./REDIS-CLI-COMMANDS-LAB.md)
- [Redis in Practice: Developer's Guide](./REDIS-IN-PRACTICE-DEVELOPERS-GUIDE.md)
- [Redis Lua Cheat Sheet](./REDIS-LUA-CHEATSHEET.md)
- [Redis Vector Database Use Cases](./REDIS-VECTOR-DATABASE-USE-CASES.md)
- [Redis Software Binary Utilities Guide](./REDIS-SOFTWARE-BIN-UTILITIES-GUIDE.md)
- [Redis Software High Availability Database with rladmin Exercise](./REDIS-SOFTWARE-HA-DATABASE-WITH-RLADMIN-EXERCISE.md)
- [Ansible Redis Cluster Backup Example](./ANSIBLE-REDIS-CLUSTER-BACKUP-EXAMPLE.md)
- [Redis 4-Node Cluster Setup Guide with TLS and ACL](./REDIS-4-NODE-CLUSTER-SETUP-WITH-TLS-ACL-GUIDE.md)
- [Chapter 3 Lab: Understanding the Redis Architecture and Redis Software Cluster Extension](./03-understanding-the-redis-architecture-exercise.md)
- [Chapter Solutions](./LAB-SOLUTIONS.md)
- [Quiz Answer Key](./QUIZ-ANSWER-KEY.md)
- [Redis Software 4-Node Install Playbook](./examples/ansible/install_redis_software.yml)
- [Redis Software 4-Node Uninstall Playbook](./examples/ansible/uninstall_redis_software.yml)
- [Redis Software 4-Node Ansible Inventory](./examples/ansible/inventory.ini)

## Abbreviations

- `ACL`: Access Control List
- `AOF`: Append Only File
- `CPU`: Central Processing Unit
- `DN`: Distinguished Name
- `EX`: Expire time in seconds used with Redis commands such as `SET`
- `I/O`: Input/Output
- `LDAP`: Lightweight Directory Access Protocol
- `LRU`: Least Recently Used
- `LFU`: Least Frequently Used
- `OK`: Healthy or successful status indicator
- `OPS`: Operations per second
- `p95`: 95th percentile latency
- `p99`: 99th percentile latency
- `RAM`: Random Access Memory
- `RDB`: Redis Database snapshot file
- `SLA`: Service Level Agreement
- `TCP`: Transmission Control Protocol
- `TLS`: Transport Layer Security
- `TTL`: Time To Live



On the host machine run the install playbook

```bash
ansible-playbook -i examples/ansible/inventory.ini examples/ansible/install_redis_software.yml
```