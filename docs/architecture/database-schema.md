# Database Schema — CloudPilot AI

> Full guide (pools, indexes, migrations, table reference): **[docs/database.md](../database.md)**

## ER overview

```text
organizations 1──* users
organizations 1──* cloud_resources 1──* cloud_metrics
organizations 1──* cloud_metrics
organizations 1──* forecasts
organizations 1──* recommendations
organizations 1──* alerts
organizations 1──* reports
organizations 1──* audit_logs

users 1──* reports
users 1──* alerts (acknowledged_by)
users 1──* audit_logs
users 1──* model_registry (created_by)
users 1──* refresh_tokens

cloud_resources 1──* forecasts
cloud_resources 1──* recommendations
cloud_resources 1──* alerts

model_registry 1──* forecasts
model_registry 1──* recommendations
```

## Multi-tenancy

Customer data is scoped by `organization_id`. Deleting an organization cascades
to users, resources, metrics, forecasts, recommendations, alerts, and reports.
`audit_logs` keep history via `ON DELETE SET NULL`.

## Migrations

```bash
cd backend
alembic upgrade head
alembic current
```

Core schema: `47b12fa1f2ab`. Refresh tokens: `9cc2093260e7`. Performance indexes: `a1b2c3d4e5f6`.
