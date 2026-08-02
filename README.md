# CloudPilot AI

AI-powered FinOps platform for cloud cost optimization — inventory, forecasting, anomaly detection, recommendations, and reports.

## Features

- **Multi-tenant SaaS** — organizations, JWT auth, RBAC
- **Cloud inventory** — AWS resources, metrics, Cost Explorer / CloudWatch
- **ML pipeline** — preprocessing, XGBoost forecasting, anomaly detection, recommendations, SHAP explainability
- **FinOps UX** — dashboard, resources, forecast, recommendations, reports (PDF/CSV)
- **Ops** — Celery hourly pipeline, Redis cache, Prometheus / Grafana / Jaeger, Docker + GitHub Actions

## Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 19, TypeScript, Vite, Tailwind, Vitest, Playwright |
| Backend | FastAPI, SQLAlchemy, Alembic, Celery |
| Data | PostgreSQL 16, Redis 7 |
| ML | scikit-learn, XGBoost, SHAP, Joblib |
| Infra | Docker Compose, GHCR, GitHub Actions |

## Quick start

### Option A — Docker (recommended)

```bash
cp .env.example .env
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API / Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/api/v1/health |

### Option B — Local processes

**Prerequisites:** Node.js 22+, Python 3.12+, PostgreSQL 16, Redis 7.

```bash
cp .env.example .env
cp .env backend/.env

# Database
cd backend && alembic upgrade head

# API
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend (new terminal)
cd frontend && npm install && npm run dev

# Workers (optional)
# .\scripts\run_celery_worker.ps1
# .\scripts\run_celery_beat.ps1
```

## Documentation

| Guide | Description |
|-------|-------------|
| [Documentation index](docs/README.md) | Full table of contents |
| [Architecture](docs/architecture/overview.md) | System design & components |
| [API](docs/api/README.md) | REST conventions & endpoint map |
| [Deployment](docs/deployment.md) | Docker, production, CI/CD deploy |
| [Developer guide](docs/developer-guide.md) | Local setup, testing, style |
| [Database](docs/database.md) | Schema, migrations, indexes |
| [ML](docs/ml/README.md) | Models, artifacts, training |
| [Contributing](CONTRIBUTING.md) | PRs, checks, conventions |

Deep dives live under [`docs/architecture/`](docs/architecture/) (Docker, Celery, Redis, monitoring, performance, testing, AWS, individual ML models).

## Production

```bash
cp .env.production.example .env.production
# Set SECRET_KEY and POSTGRES_PASSWORD
docker compose -f docker-compose.prod.yml --env-file .env.production up --build -d
```

Frontend (nginx): http://localhost:8080 · See [Deployment guide](docs/deployment.md).

## License

Proprietary — CloudPilot AI.
