# API documentation — CloudPilot AI

Base path: **`/api/v1`**

Interactive docs (when API is running):

| UI | URL |
|----|-----|
| Swagger | `/docs` |
| ReDoc | `/redoc` |
| OpenAPI | `/openapi.json` |

Conventions (pagination, errors, filtering): [architecture/rest-api.md](../architecture/rest-api.md)  
Auth detail: [authentication.md](authentication.md)

## Authentication

Send `Authorization: Bearer <access_token>` on protected routes.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | Public | Create organization + owner |
| POST | `/auth/login` | Public | Access + refresh tokens |
| POST | `/auth/refresh` | Refresh body | Rotate tokens |
| POST | `/auth/logout` | Refresh body | Revoke refresh |
| POST | `/auth/logout-all` | Bearer | Revoke all sessions |
| GET | `/auth/me` | Bearer | Current user |
| GET | `/auth/admin/ping` | Admin | RBAC check |

Error envelope:

```json
{
  "error": "Human-readable message",
  "code": "stable_code",
  "details": null,
  "request_id": "uuid"
}
```

Common headers: `X-Request-ID`, `X-RateLimit-*`, `Retry-After` (on 429).

## Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` · `/health/live` | Liveness |
| GET | `/health/ready` | Aggregate readiness |
| GET | `/health/db` | PostgreSQL |
| GET | `/health/cache` | Redis |
| GET | `/health/aws` | AWS STS (optional) |
| GET | `/health/ml` | ML artifact readiness |

## Dashboard & inventory

| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard/summary` | Org KPIs (`use_cache` query) |
| GET | `/resources` | Paginated inventory |
| GET | `/resources/{id}` | Resource detail + linked recs |

Query params typically include `page`, `page_size`, `sort_by`, `sort_order`, plus filters (`resource_type`, `status`, `region`, `search`, …).

## Forecasting

| Method | Path | Description |
|--------|------|-------------|
| GET | `/forecast` | Stored forecasts (paginated) |
| GET | `/forecast/analytics` | Chart-ready historical + prediction series |
| POST | `/forecast/train` | Train XGBoost forecast model |
| POST | `/forecast/predict` | Run inference |
| GET | `/forecast/models` | Version list |
| POST | `/forecast/models/activate` | Activate version |
| GET | `/forecast/evaluation` | Holdout metrics |

## Anomalies

| Method | Path | Description |
|--------|------|-------------|
| POST | `/anomalies/train` | Train detector |
| POST | `/anomalies/predict` | Score / flag anomalies |
| GET | `/anomalies` | Anomaly alerts (paginated) |
| GET | `/anomalies/models` | Versions |
| POST | `/anomalies/models/activate` | Activate |
| GET | `/anomalies/thresholds` | Threshold config |
| GET | `/anomalies/evaluation` | Metrics |

## Recommendations

| Method | Path | Description |
|--------|------|-------------|
| POST | `/recommendations/train` | Train recommender |
| POST | `/recommendations/predict` | Generate recommendations |
| GET | `/recommendations` | List (filters: status, category, `cloud_resource_id`, …) |
| GET | `/recommendations/models` | Versions |
| POST | `/recommendations/models/activate` | Activate |
| GET | `/recommendations/feature-importance` | Global importance |
| GET | `/recommendations/evaluation` | Metrics |

## Explainability

| Method | Path | Description |
|--------|------|-------------|
| POST | `/explain/forecast` | SHAP for forecast |
| POST | `/explain/recommendations` | SHAP for recommendation |
| GET | `/explain/feature-importance/{model_type}` | Importance payload |
| GET | `/explain` | List stored explanations |
| GET | `/explain/{id}` | Explanation detail |
| GET | `/explain/{id}/visualizations/{kind}` | Plot asset |

## Reports

| Method | Path | Description |
|--------|------|-------------|
| GET | `/reports` | List reports |
| POST | `/reports` | Create (optional live generate) |
| POST | `/reports/generate` | Typed PDF/CSV generation |
| GET | `/reports/{id}` | Metadata |
| GET | `/reports/{id}/download?format=pdf\|csv` | Download artifact |
| GET/POST/DELETE | `/reports/schedule` | Redis-backed schedules |
| POST | `/reports/schedule/run` | Enqueue due schedules |
| POST | `/reports/jobs/generate` | Batch generate job |

## Model registry

| Method | Path | Description |
|--------|------|-------------|
| GET | `/models` | Families / registry summary |
| POST | `/models/register` | Register artifact |
| POST | `/models/sync` | Sync filesystem → DB |
| GET | `/models/next-version/{name}` | Next version id |
| GET | `/models/{name}` | Family detail |
| GET | `/models/{name}/active` | Active pointer |
| GET | `/models/{name}/versions/{version}` | Version info |
| GET | `/models/{name}/versions/{version}/metrics` | Metrics |
| GET | `/models/{name}/versions/{version}/metadata` | Metadata |
| POST | `/models/{name}/activate` · `/switch` · `/rollback` · `/load` | Lifecycle |

## Cache & jobs

| Method | Path | Description |
|--------|------|-------------|
| GET | `/cache/status` | Redis status |
| POST | `/cache/set` · GET `/cache/get/{key}` | Dev helpers |
| POST/GET | `/cache/sessions…` | Session store demos |
| POST | `/cache/dashboard/demo` · `/forecast/demo` | Warm demos |
| POST | `/cache/pubsub/publish` | Pub/sub demo |
| GET | `/jobs/schedule` | Beat schedule view |
| GET | `/jobs/tasks/{task_id}` | Celery task status |
| POST | `/jobs/collect-metrics` · `/run-ml` · `/refresh-cache` · `/generate-reports` · `/generate-alerts` · `/pipeline` | Enqueue |
| POST | `/jobs/pipeline/sync` | Run pipeline synchronously (ops) |

## Metrics

Prometheus exposition (outside `/api/v1` by default): **`GET /metrics`**.
