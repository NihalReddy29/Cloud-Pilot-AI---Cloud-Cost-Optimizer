# REST API (`/api/v1`) — CloudPilot AI

## Surface

| Area | Prefix | Notes |
|------|--------|-------|
| Health | `/api/v1/health` | liveness + DB/cache/AWS/ML |
| Dashboard | `/api/v1/dashboard/summary` | org KPIs |
| Resources | `/api/v1/resources` | inventory CRUD-read |
| Forecast | `/api/v1/forecast` | ML + stored forecasts |
| Recommendations | `/api/v1/recommendations` | ML + stored rows |
| Anomalies | `/api/v1/anomalies` | ML + anomaly alerts |
| Reports | `/api/v1/reports` | FinOps reports |
| Auth | `/api/v1/auth` | JWT |
| Models / Explain / Jobs / Cache | respective prefixes | control plane |

## Conventions

### Validation
Pydantic models on bodies + `Query(ge=…)` constraints. Failures return **422**:

```json
{ "error": "Request validation failed", "code": "validation_error", "details": [...], "request_id": "…" }
```

### Error handling
Stable envelope for all errors (`AppError`, HTTP, unhandled). Header `X-Request-ID` echoed.

### Pagination
`page` (default 1), `page_size` (default 20, max 200) →

```json
{ "items": [...], "meta": { "page", "page_size", "total", "total_pages", "has_next", "has_prev" } }
```

### Filtering
List endpoints accept domain query params (`resource_type`, `status`, `region`, `severity`, `category`, `min_cost`, …). Always scoped to the caller's `organization_id`.

### Sorting
`sort_by` + `sort_order=asc|desc` against an allow-list (invalid → 422).

## OpenAPI

- Swagger UI: `/docs`
- ReDoc: `/redoc`
- Schema: `/openapi.json`

Tag metadata and API description are defined in `app/api/openapi.py`.
