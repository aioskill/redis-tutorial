# Using Redis from a Java Application (Spring Boot)

## Scope

This chapter shows how to use Redis from a Spring Boot application with practical examples.

It focuses on:

- dependency setup
- configuration
- string values and cache-style reads
- hashes for object-style data
- TTL-based keys
- sorted sets for leaderboards
- a simple publish/subscribe example

## Why Spring Boot and Redis Work Well Together

Spring Boot gives you a simple application model, and Redis provides fast low-latency data access.

Common uses include:

- caching
- session data
- profile and metadata storage
- counters
- leaderboards
- live notifications

## Add the Dependency

For Maven, add Spring Data Redis:

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-data-redis</artifactId>
</dependency>
```

If you want Redis caching through Spring Cache, also enable caching in your application.

## Basic Configuration

Example `application.yml`:

```yaml
spring:
  data:
    redis:
      host: <db-endpoint>
      port: <db-port>
      timeout: 2000ms
```

Practical note:

- Spring Boot usually uses Lettuce by default for Redis connectivity.
- If your Redis Enterprise database uses authentication or TLS, configure those settings here as well.
- Point the application at the database endpoint shown in the Cluster Manager UI, not the Cluster Manager UI port itself.

## Enable Caching

If you want to use Spring Cache annotations:

```java
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;

@SpringBootApplication
@EnableCaching
public class DemoApplication {
    public static void main(String[] args) {
        SpringApplication.run(DemoApplication.class, args);
    }
}
```

## Use Case 1: Cache a Product Lookup

Use a Redis string value for a simple cache entry.

### Service Example

```java
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;
import java.time.Duration;

@Service
public class ProductCacheService {
    private final StringRedisTemplate redisTemplate;

    public ProductCacheService(StringRedisTemplate redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    public void cacheProductName(String productId, String productName) {
        redisTemplate.opsForValue().set("product:name:" + productId, productName, Duration.ofMinutes(10));
    }

    public String getProductName(String productId) {
        return redisTemplate.opsForValue().get("product:name:" + productId);
    }
}
```

### Why This Fits

- `STRING` is a good fit for one value per key.
- TTL makes cache entries expire automatically.
- This pattern is common for read-heavy lookups.

## Use Case 2: Store Session or User State in a Hash

Use a Redis hash for grouped attributes.

### Service Example

```java
import org.springframework.data.redis.core.HashOperations;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import java.util.Map;

@Service
public class UserProfileService {
    private final HashOperations<String, String, String> hashOps;

    public UserProfileService(RedisTemplate<String, String> redisTemplate) {
        this.hashOps = redisTemplate.opsForHash();
    }

    public void saveProfile(String userId, Map<String, String> profile) {
        hashOps.putAll("user:profile:" + userId, profile);
    }

    public Map<String, String> getProfile(String userId) {
        return hashOps.entries("user:profile:" + userId);
    }
}
```

### Example Redis Commands

```text
HSET user:profile:1001 name "Asha" city "Pune" role "admin"
HGETALL user:profile:1001
```

### Why This Fits

- `HASH` keeps related fields together.
- It is easier to read and update one field without rewriting the whole object.

## Use Case 3: Store a Login Token with TTL

Use Redis for temporary state that should disappear automatically.

### Service Example

```java
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;
import java.time.Duration;
import java.util.UUID;

@Service
public class LoginTokenService {
    private final StringRedisTemplate redisTemplate;

    public LoginTokenService(StringRedisTemplate redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    public String createToken(String userId) {
        String token = UUID.randomUUID().toString();
        redisTemplate.opsForValue().set("login:token:" + token, userId, Duration.ofMinutes(15));
        return token;
    }

    public String validateToken(String token) {
        return redisTemplate.opsForValue().get("login:token:" + token);
    }
}
```

### Why This Fits

- TTL makes token expiry automatic.
- Redis is a good fit for short-lived session-style state.

## Use Case 4: Build a Leaderboard

Use a sorted set to store scores and ranking.

### Service Example

```java
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import java.util.Set;

@Service
public class LeaderboardService {
    private final RedisTemplate<String, String> redisTemplate;

    public LeaderboardService(RedisTemplate<String, String> redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    public void updateScore(String userId, double score) {
        redisTemplate.opsForZSet().add("game:leaderboard", userId, score);
    }

    public Set<String> topPlayers() {
        return redisTemplate.opsForZSet().reverseRange("game:leaderboard", 0, 9);
    }
}
```

### Example Redis Commands

```text
ZADD game:leaderboard 1200 user1 980 user2 1500 user3
ZREVRANGE game:leaderboard 0 2 WITHSCORES
```

### Why This Fits

- `SORTED SET` is designed for rank order.
- It is a natural fit for top-N queries.

## Use Case 5: Publish Live Notifications

Use Redis Pub/Sub for short-lived messages that go to connected listeners.

### Publisher Example

```java
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Service;

@Service
public class NotificationPublisher {
    private final StringRedisTemplate redisTemplate;

    public NotificationPublisher(StringRedisTemplate redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    public void publish(String message) {
        redisTemplate.convertAndSend("notifications", message);
    }
}
```

### Subscriber Example

```java
import org.springframework.data.redis.connection.Message;
import org.springframework.data.redis.connection.MessageListener;
import org.springframework.stereotype.Component;

@Component
public class NotificationListener implements MessageListener {
    @Override
    public void onMessage(Message message, byte[] pattern) {
        System.out.println("Received: " + new String(message.getBody()));
    }
}
```

### Why This Fits

- Pub/Sub is useful for live fan-out.
- It is best for transient notifications, not replayable event storage.

## Use Case 6: Use Spring Cache Annotations

Spring Cache gives a clean abstraction when you want Redis as a cache backend.

```java
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class CustomerService {

    @Cacheable(value = "customers", key = "#customerId")
    public String loadCustomerName(String customerId) {
        return "Customer-" + customerId;
    }
}
```

Practical note:

- This is useful when the application only needs the final cached value and not direct command-level control.
- Use direct Redis operations when you need TTL control, custom data structures, or fine-grained updates.

## Operational Notes

- Keep key names consistent, such as `app:entity:id`.
- Set TTLs where data is temporary.
- Avoid storing very large objects in one key when the model can be split.
- Monitor serialization overhead if you store complex Java objects.
- Validate cache behavior in staging before enabling it in production.

## Common Mistakes

- Using Redis as a primary database without designing for persistence and recovery
- Storing too much unrelated data in one hash
- Using Pub/Sub for messages that must be replayed later
- Forgetting TTLs on temporary keys
- Ignoring serialization format when objects change between application versions

## Summary

Spring Boot can use Redis cleanly for caching, session data, leaderboards, live notifications, and other low-latency workflows.

The right Redis structure depends on the use case:

- `STRING` for single values and cache entries
- `HASH` for grouped attributes
- `SORTED SET` for ranking
- `PUB/SUB` for live notifications
- TTL-backed keys for temporary state
