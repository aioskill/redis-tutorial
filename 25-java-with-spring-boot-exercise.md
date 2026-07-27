# Chapter 25 Lab: Using Redis from a Java Application with Spring Boot

## Objective

Build a small Spring Boot application that uses Redis for caching, object storage, TTL-based state, leaderboards, and live notifications.

## Prerequisites

- Java 17 or later
- Maven 3.8+ or Gradle
- A running Redis instance reachable from the development machine
- Basic Spring Boot familiarity
- If you completed [Chapter 3 Lab](./03-understanding-the-redis-architecture-exercise.md), you may reuse that Redis endpoint
- If you store Java objects in Redis, know which serialization format your application uses so the data can be read back consistently after code changes

## Setup

### Step 1: Create or Open a Spring Boot Project

Include these dependencies:

- Spring Web
- Spring Data Redis
- Spring Cache

Maven dependency example:

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-data-redis</artifactId>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-web</artifactId>
</dependency>
```

### Step 2: Configure Redis Connectivity

Set `application.yml`:

```yaml
spring:
  data:
    redis:
      host: ca01
      port: 6379
      timeout: 2000ms
```

If your Redis server requires authentication, add the approved password or ACL settings used in your lab environment.

### Step 3: Enable Redis and Caching Support

Add `@EnableCaching` to your main application class if you plan to use Spring Cache annotations.

```java
@SpringBootApplication
@EnableCaching
public class DemoApplication {
    public static void main(String[] args) {
        SpringApplication.run(DemoApplication.class, args);
    }
}
```

## Verification

Before coding the use cases, verify the Redis endpoint:

```bash
redis-cli -h ca01 -p 6379 PING
```

Expected result:

```text
PONG
```

## Diagnostics

If the application cannot connect:

- verify the Redis host and port
- verify firewall rules
- verify authentication if the server uses ACLs or a password
- verify the Spring Boot app can resolve the Redis host name

If the application starts but Redis operations fail:

- verify the correct Redis data type is used
- verify the Redis key prefix is consistent
- verify serialization settings if Java objects are stored

## Tasks

Complete each task below in a working Spring Boot application.

### 1. Cache a Product Lookup

Implement a service method that stores a product name in Redis with a TTL and reads it back.

Steps:

1. Use a string key such as `product:name:<id>`.
2. Store the product name with a 10-minute TTL.
3. Read the value back from Redis.
4. Confirm the key expires automatically.

Required validation:

- show the Redis key with `redis-cli`
- confirm `TTL` decreases over time

### 2. Store User Profile State in a Hash

Implement a service method that saves a user profile as a Redis hash.

Steps:

1. Store fields such as `name`, `city`, and `role`.
2. Read back the full profile.
3. Update one field only.
4. Confirm the other fields remain unchanged.

Required validation:

```text
HGETALL user:profile:1001
HSET user:profile:1001 city "Mumbai"
```

### 3. Create a Login Token with TTL

Implement a token service that generates a token and stores it in Redis with a short expiry.

Steps:

1. Generate a UUID token.
2. Store the token as a key with a 15-minute TTL.
3. Validate the token by reading it back.
4. Confirm it disappears after expiry.

Required validation:

- show the token key in Redis
- confirm the key disappears when expired

### 4. Build a Leaderboard

Implement a sorted-set leaderboard for three users.

Steps:

1. Store scores with `ZADD`.
2. Read the top players with reverse range.
3. Update one user score.
4. Confirm the ranking changes.

Required validation:

```text
ZADD game:leaderboard 1200 user1 980 user2 1500 user3
ZREVRANGE game:leaderboard 0 2 WITHSCORES
```

### 5. Publish a Live Notification

Implement a publisher that sends a message to a Redis channel.

Steps:

1. Publish a notification message.
2. Subscribe to the same channel using `redis-cli`.
3. Confirm the message arrives on connected subscribers only.
4. Explain why this is a Pub/Sub use case and not a durable queue.

Required validation:

```text
SUBSCRIBE notifications
PUBLISH notifications "Order 1001 is ready"
```

### 6. Use Spring Cache for a Read-Heavy Method

Annotate a method with `@Cacheable`.

Steps:

1. Create a method that simulates a slow lookup.
2. Add `@Cacheable(value = "customers", key = "#customerId")`.
3. Call the method twice with the same ID.
4. Confirm the second call is faster or returns from cache.

## Deliverable

Submit:

- the `application.yml` Redis settings
- the service class names used for each use case
- one command or screenshot showing each Redis data structure in use
- one sentence explaining why each Redis structure fits the use case

## Success Criteria

The learner can connect a Spring Boot app to Redis and use the right Redis structure for caching, grouped state, TTL-based data, ranking, and live notifications.
