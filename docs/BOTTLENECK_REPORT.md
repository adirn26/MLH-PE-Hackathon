# Bottleneck Analysis Report

## Identified Bottleneck: Database Query Overhead
Under 200+ concurrent users, the primary bottleneck was `GET /urls` executing full SELECT queries against PostgreSQL on every request. At 500 users, DB connections saturated — response times exceeded 5s with >10% error rate.

## Fix: Redis Caching + Horizontal Scaling
**Redis:** Added cache layer with 30s TTL for list endpoints, 60s for detail lookups. Cache invalidated on writes. On cache hit, zero DB queries. Verified via `X-Cache: HIT` response header.

**Horizontal Scaling:** 2 app containers (8 Gunicorn workers total) behind Nginx round-robin load balancer. Doubled throughput. `X-Upstream` header confirms traffic distribution.

## Results
| Metric | Before (1 instance, no cache) | After (2 instances + Redis) |
|--------|-------------------------------|----------------------------|
| 500 users p95 latency | >5s | <500ms |
| 500 users error rate | ~12% | <2% |
| Cache hit rate | N/A | ~85% on reads |
| Throughput | ~80 req/s | ~300+ req/s |
