# Model Registry — CloudPilot AI

## Goal

A unified **Model Registry** for forecasting, anomaly, and recommendation models with:

- Versioning (`v1`, `v2`, …)
- Active model pointer
- Metrics + metadata
- Model loading
- Model switching / rollback
- **Never overwrite production models**

## Architecture

```text
PostgreSQL model_registry          saved_models/<family>/
  name + version (unique)            ACTIVE          ← pointer
  status: active|archived|…         v1/
  metrics JSONB                       model.joblib  ← immutable
  model_metadata JSONB                metrics.json
  artifact_path                       metadata.json
  activated_at                      v2/
```

`ModelRegistryService` keeps DB rows and filesystem trees in sync. Family Joblib registries (`ForecastingRegistry`, …) remain the write path for training; the unified service is the control plane.

## Never overwrite

Before any train/save:

1. `ensure_writable(family, version)` — raises `FileExistsError` if `model.joblib` or a DB row already exists
2. Family registry save also refuses existing Joblib paths
3. `register()` refuses duplicate `(name, version)` rows

Bump the version (`GET /api/v1/models/next-version/{name}`) instead of mutating production.

## Operations

| Operation | Behavior |
|-----------|----------|
| **Register** | Insert immutable row after Joblib write |
| **Activate / Switch** | Archive current ACTIVE; set target ACTIVE; update FS `ACTIVE` |
| **Rollback** | Activate previous version number (`vN` → `vN-1`) |
| **Load** | Deserialize Joblib bundle for inference |
| **Sync** | Create missing DB rows from filesystem (skips existing) |

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/models` | List families |
| GET | `/api/v1/models/{name}` | List versions |
| GET | `/api/v1/models/{name}/active` | Active model |
| GET | `/api/v1/models/{name}/versions/{v}` | Version detail |
| GET | `/api/v1/models/{name}/versions/{v}/metrics` | Metrics |
| GET | `/api/v1/models/{name}/versions/{v}/metadata` | Metadata |
| POST | `/api/v1/models/{name}/activate` | Promote version |
| POST | `/api/v1/models/{name}/switch` | Same as activate |
| POST | `/api/v1/models/{name}/rollback` | Roll back one version |
| POST | `/api/v1/models/{name}/load` | Load artifact (info + keys) |
| POST | `/api/v1/models/register` | Manual register |
| POST | `/api/v1/models/sync` | FS → DB sync |
| GET | `/api/v1/models/next-version/{name}` | Suggest next `vN` |

## Entry points

- `app.services.model_registry_service.ModelRegistryService`
- `app.ml.registry.artifacts` — shared immutability helpers
- Train services call `ensure_writable` → Joblib save → `register`
