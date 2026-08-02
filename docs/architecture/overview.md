# Architecture overview — CloudPilot AI

## Goals

CloudPilot AI is a multi-tenant FinOps platform that:

1. Ingests cloud inventory and cost/utilization metrics (primarily AWS)
2. Runs ML for cost forecast, anomaly detection, and optimization recommendations
3. Serves a React dashboard with JWT-secured REST APIs
4. Generates scheduled PDF/CSV reports via background workers

## High-level diagram

```text
┌─────────────┐     ┌──────────────────────────────────────────┐
│  React SPA  │────▶│  FastAPI (/api/v1)                        │
│  (Vite)     │     │  Auth · Dashboard · Resources · ML · Jobs │
└─────────────┘     └────────────┬─────────────┬───────────────┘
                                 │             │
                    ┌────────────▼──┐   ┌──────▼──────┐
                    │  PostgreSQL   │   │    Redis    │
                    │  (tenant data)│   │ cache/sess/ │
                    └───────────────┘   │ celery      │
                                        └──────┬──────┘
                                               │
                    ┌──────────────────────────▼───────────────┐
                    │  Celery worker + beat                    │
                    │  collect → ML → cache → alerts → reports │
                    └──────────────────┬───────────────────────┘
                                       │
                              ┌────────▼────────┐
                              │ AWS APIs / ML    │
                              │ artifacts on disk│
                              └─────────────────┘
```

## Backend layout (Clean Architecture–style)

```text
backend/app/
  api/           # HTTP routers, errors, OpenAPI, pagination
  core/          # config, security, logging, retry, exceptions
  database/      # engine, sessions, Base
  models/        # SQLAlchemy ORM
  schemas/       # Pydantic request/response models
  services/      # domain services (dashboard, reports, ML façades)
  cache/         # Redis clients, dashboard/forecast caches
  cloud/         # boto3 wrappers (EC2, RDS, S3, CW, CE, IAM)
  ml/            # preprocessing, forecast, anomaly, recommendation, SHAP, registry
  workers/       # Celery app + tasks
  middleware/    # auth soft-parse, rate limit, security headers, metrics
  observability/ # Prometheus + OpenTelemetry
```

## Frontend layout

```text
frontend/src/
  pages/         # Login, Dashboard, Resources, Forecast, Recommendations, Reports
  components/    # UI + domain charts/tables
  lib/           # axios API client, formatters, CSV export
  stores/        # auth + theme (Zustand)
  types/         # shared API types
```

## Request path

1. **GZip** → **CORS** → **Security headers** → **Rate limit** → **Request logging** → **JWT soft-auth**
2. Route dependency enforces Bearer auth / RBAC where required
3. Service layer uses org-scoped SQLAlchemy queries; optional Redis cache-aside
4. Session commits on success (`get_db`)

## Tenancy & security

- Every business row is scoped by `organization_id`
- Access JWT carries `sub`, `org`, `role`
- Refresh tokens stored hashed; rotation on refresh
- Rate limits: stricter on `/auth/login|register|refresh`
- See [performance.md](performance.md) for headers, pooling, retries

## Async jobs

Celery Beat schedules an hourly pipeline (metrics → ML → cache → alerts → reports).  
API endpoints under `/api/v1/jobs` enqueue the same tasks on demand.  
Details: [celery.md](celery.md).

## Observability

| Signal | Mechanism |
|--------|-----------|
| Metrics | `/metrics` (Prometheus) |
| Traces | OTLP → Collector → Jaeger (`observability` compose profile) |
| Logs | text or JSON (`LOG_FORMAT`), request ID |

See [monitoring.md](monitoring.md).

## Related docs

- [Docker](docker.md) · [CI/CD](ci-cd.md) · [REST conventions](rest-api.md) · [AWS](aws.md) · [Redis](redis.md)
- Product guides: [API](../api/README.md) · [Deployment](../deployment.md) · [Database](../database.md) · [ML](../ml/README.md)
