# Failure Modes Documentation

## 1. Database Connection Failure
**Trigger:** PostgreSQL down or unreachable.
**Symptoms:** `/health` returns `503 {"status":"degraded","database":"disconnected"}`. All writes return `500`.
**Impact:** Full degradation — no reads or writes.
**Recovery:** Automatic via `restart: always`. Manual: `docker compose restart db`.
**Mitigation:** Per-request connection lifecycle. `/health` tests with `SELECT 1`.

## 2. Redis Cache Failure
**Trigger:** Redis container down.
**Symptoms:** `/health` shows `"cache":"unavailable"`. `X-Cache` header absent.
**Impact:** Gracefully degraded — DB serves all requests directly. Higher latency but **zero errors**.
**Recovery:** `docker compose restart redis`. Cache warms on next requests.
**Design:** Every Redis call wrapped in try/except. App never crashes due to cache.

## 3. Application Process Crash
**Trigger:** OOM, unhandled exception, `docker kill`.
**Symptoms:** Nginx returns `502` for that instance. Other instance continues serving.
**Recovery:** `restart: always` restarts within seconds. Gunicorn 4 workers — single worker crash doesn't kill container.
**Demo:** `docker kill pe-hackathon-app1-1` → traffic flows through app2 → app1 restarts automatically.

## 4. Invalid Input
**Trigger:** Malformed JSON, missing fields, invalid URLs, bad short codes, nonexistent users.
**Symptoms:** `400` with descriptive JSON error. Never a stack trace.
**Handled:** Empty URL, FTP/javascript schemes, no domain, URL > 2048 chars, non-alphanumeric codes, duplicate codes, non-JSON body, malformed JSON, invalid user_id, invalid event_type.

## 5. Accessing Deactivated URLs
**Trigger:** GET/PUT/DELETE/redirect on a soft-deleted URL.
**Symptoms:** All return `404`. URL invisible in listings.
**Design:** Soft-delete (`is_active=False`) preserves audit trail. Events still reference the URL.

## 6. Uniqueness Violations
**Trigger:** Duplicate username, email, or short_code.
**Symptoms:** `400` with descriptive error (e.g., "Username already taken").
**Protection:** Database UNIQUE constraints + application-level checks before insert.

## Resilience Summary
| Layer | Protection |
|-------|-----------|
| Input | URL validation, user validation, event type validation, param bounds |
| Application | Global error handlers (400, 404, 405, 500, unhandled) |
| Cache | Graceful fallback to DB on Redis failure |
| Data | Soft-delete, UNIQUE constraints, FK constraints |
| Process | Gunicorn 4 workers × 2 containers, Docker restart: always |
| Network | Nginx LB across 2 instances |
| Monitoring | /health (DB + Redis), /metrics (latency, errors, CPU, RAM) |
