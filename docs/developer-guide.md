# Developer guide — CloudPilot AI

## Repo map

```text
cloud-cost optimizer/
  backend/          # FastAPI + ML + Celery
  frontend/         # React SPA
  docker/           # Dockerfiles, nginx, entrypoints, monitoring
  docs/             # This documentation
  scripts/          # Local helper scripts (Celery, etc.)
  .github/workflows # CI, security, Docker, deploy
```

## First-time setup

```bash
cp .env.example .env
cp .env backend/.env

# Postgres + Redis running locally or via:
# docker compose up -d postgres redis

cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev
```

Optional workers:

```powershell
.\scripts\run_celery_worker.ps1
.\scripts\run_celery_beat.ps1
```

## Coding standards

### Backend

- Python 3.12+, type hints on public APIs
- Lint/format: **Ruff** (`backend/ruff.toml`)

```bash
cd backend
ruff check app tests alembic
ruff format app tests alembic
```

- Services own business logic; routers stay thin
- Org scope every query with `organization_id`
- Do not commit secrets; use `.env` (gitignored)

### Frontend

- TypeScript strict via project `tsc -b`
- Lint: **Oxlint** (`npm run lint`)
- Prefer existing UI primitives under `components/ui`
- API calls through `src/lib/api.ts` (axios + auth interceptor)

## Testing

See [architecture/testing.md](architecture/testing.md).

```bash
# Backend
cd backend
pytest -m unit -q
pytest -q --cov=app

# Frontend unit
cd frontend
npm test
npm run test:coverage

# E2E
npm run build
npx playwright install chromium
npm run test:e2e
```

Markers: `unit`, `api`, `integration`.

## Useful URLs

| What | URL |
|------|-----|
| SPA | http://localhost:5173 |
| Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/api/v1/health/ready |
| Metrics | http://localhost:8000/metrics |

## Configuration

Settings load from env / `.env` via `app.core.config.Settings`.  
Templates: `.env.example`, `.env.production.example`.  
Performance-related knobs: [architecture/performance.md](architecture/performance.md).

## Database changes

1. Edit SQLAlchemy models under `backend/app/models`
2. `alembic revision --autogenerate -m "describe_change"`
3. Review the migration; adjust indexes/constraints
4. `alembic upgrade head`
5. Document notable changes in [database.md](database.md)

## ML artifacts

Training writes under `backend/saved_models/<family>/vN/`.  
Never overwrite an existing `vN`. Activate via API or registry service.  
See [ml/README.md](ml/README.md).

## Debugging tips

- `APP_DEBUG=true` enables SQL echo (noisy)
- Rate limit: set `RATE_LIMIT_ENABLED=false` locally if hammering auth
- Redis down → caches miss; rate limiter falls back to memory
- Report download 404 → ensure `get_db` commit path and `REPORT_STORAGE_ROOT` writable

## Pull requests

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). CI must pass lint, tests, and build.
