# Docker — CloudPilot AI

## Layout

| Path | Role |
|------|------|
| `docker/backend.Dockerfile` | API + Celery (`development` / `production` targets) |
| `docker/frontend.Dockerfile` | Vite dev / nginx production |
| `docker/entrypoints/backend.sh` | Wait for Postgres; optional Alembic |
| `docker/nginx/frontend.conf` | SPA + `/api` reverse proxy |
| `docker-compose.yml` | Local development |
| `docker-compose.prod.yml` | Production |
| `.env.example` | Dev env template |
| `.env.production.example` | Prod env template |

## Development

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL / port |
|---------|------------|
| Frontend (Vite) | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |
| Celery worker / beat | (internal) |

Backend auto-runs `alembic upgrade head` on start (`RUN_MIGRATIONS=1`).

### Observability profile

```bash
docker compose --profile observability up --build
```

Adds Prometheus (`:9090`), Grafana (`:3000`), Jaeger (`:16686`), OTel collector.

## Production

```bash
cp .env.production.example .env.production
# Set SECRET_KEY and POSTGRES_PASSWORD (required)

docker compose -f docker-compose.prod.yml --env-file .env.production up --build -d
```

| Service | Port (default) |
|---------|----------------|
| Frontend (nginx) | **8080** → SPA; proxies `/api` → backend |
| Backend | 8000 (optional direct access) |
| Postgres / Redis | internal network only |

One-shot `migrate` service applies Alembic before API/workers start. Report PDFs and ML artifacts persist in named volumes (`report_data`, `model_data`).

### Production image notes

- Backend runs as non-root (`uid 10001`), JSON logs, uvicorn `--workers 2`
- Frontend builds with `VITE_API_BASE_URL=/api/v1` (same-origin via nginx)
- Prod Python deps: `backend/requirements.prod.txt` (no pytest/moto)

## Useful commands

```bash
# Logs
docker compose logs -f backend celery_worker

# Shell
docker compose exec backend bash

# Migrate only (prod)
docker compose -f docker-compose.prod.yml --env-file .env.production run --rm migrate

# Tear down (keep volumes)
docker compose down
```

## Environment variables

See `.env.example` / `.env.production.example`. Compose overrides `POSTGRES_HOST=postgres` and `REDIS_HOST=redis` so containers talk on the Docker network regardless of localhost values in `.env`.
