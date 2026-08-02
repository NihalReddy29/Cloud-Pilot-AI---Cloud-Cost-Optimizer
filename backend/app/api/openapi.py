"""OpenAPI tag metadata for /docs and /redoc."""

OPENAPI_TAGS = [
    {
        "name": "Health",
        "description": "Liveness / readiness probes (app, DB, cache, AWS, ML).",
    },
    {
        "name": "Authentication",
        "description": "Register, login, refresh, logout, and current user.",
    },
    {
        "name": "Dashboard",
        "description": "Organization cost overview, KPIs, and recent signals.",
    },
    {
        "name": "Resources",
        "description": "Cloud inventory (EC2/RDS/S3/…) with filter, sort, and pagination.",
    },
    {
        "name": "Forecasting",
        "description": "XGBoost cost forecasts — train, predict, list stored forecasts.",
    },
    {
        "name": "Recommendations",
        "description": "Random Forest optimization recommendations.",
    },
    {
        "name": "Anomaly Detection",
        "description": "Isolation Forest anomalies and stored anomaly alerts.",
    },
    {
        "name": "Reports",
        "description": "FinOps report generation and retrieval.",
    },
    {
        "name": "Explainable AI",
        "description": "SHAP explanations, feature importance, and plots.",
    },
    {
        "name": "Model Registry",
        "description": "Versioning, active model, rollback, and immutable artifacts.",
    },
    {
        "name": "Jobs",
        "description": "Celery background job triggers and status.",
    },
    {
        "name": "Cache",
        "description": "Redis cache / session demos.",
    },
    {
        "name": "Observability",
        "description": "Prometheus metrics scrape endpoint.",
    },
    {
        "name": "Root",
        "description": "Service discovery.",
    },
]

API_DESCRIPTION = """
# CloudPilot AI REST API

Versioned under **`/api/v1`**.

## Conventions

| Concern | Behavior |
|---------|----------|
| **Validation** | Pydantic request bodies + query constraints; `422` with `code=validation_error` |
| **Errors** | JSON `{ error, code, details, request_id }` |
| **Pagination** | `page`, `page_size` → `{ items, meta }` |
| **Filtering** | Query params on list endpoints (org-scoped) |
| **Sorting** | `sort_by`, `sort_order=asc|desc` (allow-listed fields) |
| **Auth** | Bearer JWT (`Authorization: Bearer <access_token>`) |

Interactive docs: `/docs` (Swagger UI) and `/redoc`.
"""
