# Deployment guide — CloudPilot AI

## Environments

| Env | Compose file | Notes |
|-----|--------------|-------|
| Development | `docker-compose.yml` | Bind mounts, Vite HMR, `--reload` |
| Production | `docker-compose.prod.yml` | Multi-stage images, nginx SPA, migrate job |

Full Docker reference: [architecture/docker.md](architecture/docker.md)  
CI/CD: [architecture/ci-cd.md](architecture/ci-cd.md)

## Prerequisites

- Docker Engine + Compose v2
- For bare-metal: Python 3.12, Node 22, PostgreSQL 16, Redis 7

## Development deploy

```bash
cp .env.example .env
docker compose up --build
```

Services: frontend `:5173`, API `:8000`, Postgres `:5432`, Redis `:6379`, Celery worker + beat.

Observability stack:

```bash
docker compose --profile observability up --build
```

Prometheus `:9090`, Grafana `:3000`, Jaeger `:16686`.

## Production deploy

### 1. Configure secrets

```bash
cp .env.production.example .env.production
```

Required:

- `SECRET_KEY` — `openssl rand -hex 32`
- `POSTGRES_PASSWORD` — strong password

Recommended:

- `CORS_ORIGINS` — public frontend origin(s)
- `REDIS_PASSWORD`
- `SECURITY_HSTS_ENABLED=true` behind HTTPS
- `AWS_*` if collecting live cloud data

### 2. Start stack

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production up --build -d
```

| Service | Role |
|---------|------|
| `migrate` | One-shot `alembic upgrade head` |
| `backend` | uvicorn (2 workers), port `8000` |
| `frontend` | nginx SPA + `/api` proxy, port `8080` |
| `celery_worker` / `celery_beat` | Background jobs |
| `postgres` / `redis` | Data plane (internal network) |

Volumes: `postgres_data`, `redis_data`, `report_data`, `model_data`.

### 3. Verify

```bash
curl -fsS http://localhost:8000/api/v1/health/ready
curl -fsS http://localhost:8080/
```

Open http://localhost:8080 — API is same-origin via nginx (`VITE_API_BASE_URL=/api/v1`).

### 4. Migrations later

```bash
docker compose -f docker-compose.prod.yml --env-file .env.production run --rm migrate
```

## GitHub Actions deploy

1. Push to `main` → **Docker** workflow builds/pushes `ghcr.io/<owner>/cloudpilot-backend` and `…-frontend`
2. **Deploy** workflow writes a deploy manifest; SSH deploy runs if environment secrets exist:

| Secret | Purpose |
|--------|---------|
| `DEPLOY_HOST` | SSH host |
| `DEPLOY_USER` | SSH user |
| `DEPLOY_SSH_KEY` | Private key |
| `DEPLOY_PATH` | Remote directory with compose / `scripts/deploy.sh` |
| `GHCR_PULL_TOKEN` | Optional PAT for private packages |

Create GitHub Environments `staging` and `production` (optional protection rules).  
Variable `APP_URL` sets the environment URL in the Actions UI.

Manual: **Actions → Deploy → Run workflow**.

## Image tags

- `latest` on default branch  
- `sha-<short>`  
- Semver on git tags `v*`

## TLS / reverse proxy

Terminate TLS at a load balancer or host nginx. Forward `X-Forwarded-For` / `X-Forwarded-Proto` so rate limiting and HSTS behave correctly. Backend production uvicorn enables `--proxy-headers`.

## Rollback

1. Redeploy previous image tag (`IMAGE_TAG=1.2.3` or `sha-…`)
2. If a migration must roll back: `alembic downgrade -1` (test first; prefer forward fixes)

## Health for orchestrators

- Liveness: `GET /api/v1/health/live`
- Readiness: `GET /api/v1/health/ready` (Postgres + Redis required)
