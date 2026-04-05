# Architecture

## System Diagram
```
                    ┌──────────┐
                    │  Client  │
                    └────┬─────┘
                         │ :80
                    ┌────▼─────┐
                    │  Nginx   │  Round-robin LB
                    └──┬───┬───┘
                 ┌─────┘   └─────┐
            ┌────▼────┐    ┌────▼────┐
            │  App 1  │    │  App 2  │  Flask + Gunicorn (4w each)
            │  :5000  │    │  :5000  │
            └──┬──┬───┘    └──┬──┬───┘
               │  │           │  │
          ┌────┘  └────┬──────┘  └────┐
     ┌────▼────┐  ┌────▼────┐   ┌────▼────────┐
     │ Postgres│  │  Redis  │   │ Prometheus   │
     │  :5432  │  │  :6379  │   │  :9090       │
     └─────────┘  └─────────┘   └──────┬───────┘
                                  ┌────▼────┐
                                  │ Grafana │
                                  │  :3000  │
                                  └─────────┘
```

## Data Model
- **Users** (400 rows): id, username, email, created_at
- **URLs** (2000 rows): id, user_id (FK→Users), short_code (unique), original_url, title, is_active, created_at, updated_at
- **Events** (3422 rows): id, url_id (FK→URLs), user_id (FK→Users), event_type (created/updated/deleted), timestamp, details (JSON)

## Environment Variables
| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql://localhost:5432/hackathon_db` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `FLASK_ENV` | Environment | `development` |
| `SECRET_KEY` | Flask secret | `dev-secret` |

## Deploy Guide
```bash
# Docker (production)
docker compose up --build -d

# Seed data
docker compose exec app1 uv run python scripts/seed.py

# Local development
uv sync && createdb hackathon_db && cp .env.example .env && uv run python run.py
uv run python scripts/seed.py data/users.csv data/urls.csv data/events.csv
```

## Troubleshooting
| Problem | Check | Fix |
|---------|-------|-----|
| 502 Bad Gateway | `docker compose ps` | `docker compose up -d app1 app2` |
| Slow responses | `curl localhost/metrics` | `docker compose restart redis` |
| DB errors | `docker compose exec db pg_isready` | `docker compose restart db` |
| Tests failing | GitHub Actions logs | `uv run pytest -v` locally |
