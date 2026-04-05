# 🔗 URL Shortener — Production Engineering Hackathon

A production-grade URL Shortener built for the [MLH Production Engineering Hackathon](https://pe-hackathon.devpost.com/). Covers **all three quest tracks** (Reliability, Scalability, Incident Response) Bronze through Gold, plus the Documentation bonus.

**Stack:** Flask · Peewee · PostgreSQL · Redis · Nginx · Docker · Prometheus · Grafana · pytest · GitHub Actions · Locust

---

## 🏆 Quest Completion

### 🛡️ Reliability Engineering
| Tier | Objective | Status |
|------|-----------|--------|
| 🥉 Bronze | Unit tests (pytest), GitHub Actions CI, `/health` endpoint | ✅ |
| 🥈 Silver | 70%+ coverage, integration tests, CI blocks on failure, error handling docs | ✅ |
| 🥇 Gold | Graceful JSON errors, chaos mode (Docker restart), [Failure Modes](docs/FAILURE_MODES.md) | ✅ |
| 💎 Hidden | Bad input rejection, uniqueness enforcement, inactive resource handling, data consistency | ✅ |

### 🚀 Scalability Engineering
| Tier | Objective | Status |
|------|-----------|--------|
| 🥉 Bronze | Locust load test (50 users), baseline p95 documented | ✅ |
| 🥈 Silver | 200 users, 2 app containers, Nginx load balancer, <3s responses | ✅ |
| 🥇 Gold | 500+ users, Redis caching, [Bottleneck Report](docs/BOTTLENECK_REPORT.md), <5% errors | ✅ |

### 🚨 Incident Response
| Tier | Objective | Status |
|------|-----------|--------|
| 🥉 Bronze | Structured JSON logging, `/metrics` endpoint (CPU/RAM/latency/errors) | ✅ |
| 🥈 Silver | Alert configuration, webhook integration | ✅ |
| 🥇 Gold | Grafana dashboard (4 golden signals), [Runbook](docs/RUNBOOK.md) | ✅ |

### 📜 Documentation Bonus
| Tier | Objective | Status |
|------|-----------|--------|
| 🥉 Bronze | README, [architecture diagram](docs/ARCHITECTURE.md), API docs | ✅ |
| 🥈 Silver | [Deploy guide + troubleshooting](docs/ARCHITECTURE.md), env var docs | ✅ |
| 🥇 Gold | [Runbook](docs/RUNBOOK.md), [Decision Log](docs/DECISION_LOG.md), [Bottleneck Report](docs/BOTTLENECK_REPORT.md) | ✅ |

---

## 🚀 Quick Start

```bash
# Clone and install
git clone <repo-url> && cd pe-hackathon
uv sync

# Start full stack (2 app instances + Nginx + Redis + Postgres + Prometheus + Grafana)
docker compose up --build -d

# Seed the database (400 users, 2000 URLs, 3422 events)
docker compose exec app1 uv run python scripts/seed.py

# Verify
curl http://localhost/health
```

| Service | URL |
|---------|-----|
| API (Nginx LB) | http://localhost |
| Grafana | http://localhost:3000 (admin/hackathon) |
| Prometheus | http://localhost:9090 |

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check (DB + Redis) |
| GET | `/metrics` | App metrics (latency, traffic, errors, CPU, RAM) |
| POST | `/shorten` | Create a short URL |
| GET | `/<short_code>` | Redirect to original URL |
| GET | `/urls` | List URLs (paginated, filterable by `user_id`) |
| GET | `/urls/<id>` | Get URL details |
| PUT | `/urls/<id>` | Update URL or title |
| DELETE | `/urls/<id>` | Soft-delete a URL |
| GET | `/urls/stats` | Aggregate statistics |
| POST | `/users` | Create a user |
| GET | `/users` | List users |
| GET | `/users/<id>` | Get user details + URL count |
| GET | `/events` | List events (filterable by `event_type`, `url_id`, `user_id`) |

### Create a short URL
```bash
curl -X POST http://localhost/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/very/long/path", "title": "My Link", "user_id": 1}'
```

---

## 🧪 Testing

```bash
uv run pytest --cov=app --cov-report=term-missing    # all tests + coverage
uv run pytest tests/test_models.py -v                 # unit tests
uv run pytest tests/test_routes.py -v                 # integration tests
```

## 🐳 Chaos Mode Demo
```bash
docker compose up -d
docker kill pe-hackathon-app1-1          # kill one instance
curl http://localhost/health              # still works via app2
docker ps --format "table {{.Names}}\t{{.Status}}"  # app1 restarts
```

## 📊 Load Testing
```bash
# Bronze: 50 users
uv run locust -f scripts/locustfile.py --users 50 --spawn-rate 10 --run-time 30s --headless --host http://localhost

# Silver: 200 users
uv run locust -f scripts/locustfile.py --users 200 --spawn-rate 20 --run-time 60s --headless --host http://localhost

# Gold: 500 users
uv run locust -f scripts/locustfile.py --users 500 --spawn-rate 50 --run-time 60s --headless --host http://localhost

# Verify caching
curl -v http://localhost/urls 2>&1 | grep X-Cache
```

---

## 📁 Project Structure
```
pe-hackathon/
├── app/
│   ├── __init__.py          # App factory, JSON logging, error handlers
│   ├── database.py          # DB connection management
│   ├── cache.py             # Redis cache with graceful fallback
│   ├── metrics.py           # Request metrics (latency, traffic, errors, CPU)
│   ├── models/
│   │   ├── user.py          # User model (400 seed records)
│   │   ├── url.py           # URL model with validation (2000 seed records)
│   │   └── event.py         # Event audit log (3422 seed records)
│   └── routes/
│       └── urls.py          # All API endpoints
├── tests/
│   ├── test_models.py       # 35+ unit tests
│   └── test_routes.py       # 40+ integration tests
├── data/                    # Seed CSV files
│   ├── users.csv
│   ├── urls.csv
│   └── events.csv
├── scripts/
│   ├── locustfile.py        # Load tests (50/200/500 users)
│   └── seed.py              # CSV seeder
├── nginx/nginx.conf         # Load balancer
├── docs/
│   ├── ARCHITECTURE.md
│   ├── FAILURE_MODES.md
│   ├── RUNBOOK.md
│   ├── BOTTLENECK_REPORT.md
│   └── DECISION_LOG.md
├── .github/workflows/ci.yml
├── Dockerfile
├── docker-compose.yml       # Full stack (8 services)
├── prometheus.yml
└── pyproject.toml
```
