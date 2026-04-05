# Runbook: In Case of Emergency

## Alert: Service Down (Health Check Failing)
**Severity:** P1 — Immediate

### Diagnosis
```bash
docker compose ps                          # which containers are up?
docker compose logs --tail=50 app1 app2    # crash reason?
docker compose exec db pg_isready          # DB alive?
```

### Resolution
- **App down:** Should auto-restart. If not: `docker compose up -d app1 app2`
- **DB down:** `docker compose restart db` → wait 10s → `docker compose restart app1 app2`
- **Nginx down:** `docker compose restart nginx`

### Verify
```bash
curl http://localhost/health
# → {"status":"ok","database":"connected","cache":"connected"}
```

---

## Alert: High Error Rate (>5%)
**Severity:** P2 — 15 min response

### Diagnosis
```bash
curl -s http://localhost/metrics | python3 -m json.tool
docker compose logs --tail=100 app1 | grep ERROR
```

### Resolution
- **400 errors:** Client-side issue (bad input). Check if bots are hitting the API.
- **500 errors:** Check logs for exceptions. Common: DB pool exhausted → restart apps.
- **502 errors:** App instances crashing. Check `docker compose ps` for restart counts.

---

## Alert: High Latency (p95 > 3s)
**Severity:** P2

### Diagnosis
```bash
curl -s http://localhost/metrics | python3 -m json.tool | grep -E "latency|cache"
```

### Resolution
- **Cache not working:** `docker compose restart redis`
- **DB slow:** Check row counts, add indexes if needed
- **Overloaded:** Add app3 to docker-compose, update nginx upstream

---

## Alert: Redis Down
**Severity:** P3 — App still works, just slower

```bash
docker compose restart redis
```
App auto-reconnects. No data loss.

---

## Rollback
```bash
git log --oneline -5
git checkout <good-commit>
docker compose build && docker compose up -d
```

## Escalation
| Severity | Response | Action |
|----------|----------|--------|
| P1 | Immediate | Fix or rollback |
| P2 | 15 min | Diagnose within 1 hour |
| P3 | 1 hour | Monitor, fix next session |
