# Decision Log

## Why Redis for Caching?
Redis is the industry standard, survives app restarts, supports TTL, and shares state across multiple app instances (critical for horizontal scaling). In-memory dicts wouldn't work with 2 containers.

## Why Nginx for Load Balancing?
Minimal config, battle-tested, lightweight. 10 lines of config to distribute across 2 upstreams. HAProxy and Traefik are overkill for this use case.

## Why Soft-Delete?
`is_active=False` instead of hard DELETE preserves data integrity and audit trail. Events still reference soft-deleted URLs. Recovery is trivial.

## Why Structured JSON Logging?
Machine-parseable logs are essential for aggregation tools (ELK, CloudWatch, Datadog). Each log entry includes timestamp, level, and contextual fields like `url_id` and `short_code`.

## Why 3 Models (User, URL, Event)?
Matches the seed data schema from the hackathon platform. Users own URLs, Events form an audit log. Foreign keys with `SET NULL` on delete prevent cascade issues.

## Why Gunicorn with 4 Workers?
Rule of thumb: `(2 × CPU cores) + 1`. With 2 containers × 4 workers = 8 concurrent request handlers before queuing.
