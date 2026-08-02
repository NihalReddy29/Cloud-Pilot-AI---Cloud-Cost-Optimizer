# Database documentation — CloudPilot AI

ORM: **SQLAlchemy 2.x** · Migrations: **Alembic** · Engine: **PostgreSQL 16**

ER sketch and multi-tenancy notes: [architecture/database-schema.md](architecture/database-schema.md)

## Connection

Configured via env (`POSTGRES_*`). SQLAlchemy pool settings:

| Setting | Default | Purpose |
|---------|---------|---------|
| `DB_POOL_SIZE` | 10 | Persistent connections |
| `DB_MAX_OVERFLOW` | 20 | Burst above pool |
| `DB_POOL_TIMEOUT` | 30 | Wait for connection (s) |
| `DB_POOL_RECYCLE` | 1800 | Recycle before server drop |
| `DB_POOL_PRE_PING` | true | Detect stale connections |

`get_db` commits on success and rolls back on error.

## Migrations

```bash
cd backend
alembic upgrade head
alembic current
alembic history
```

Notable revisions:

| Revision | Change |
|----------|--------|
| `9cadcd7c84bb` | Step 1 baseline |
| `47b12fa1f2ab` | Core FinOps schema |
| `9cc2093260e7` | Refresh tokens + unique email |
| `a1b2c3d4e5f6` | Performance composite indexes |

## Tables

| Table | Purpose |
|-------|---------|
| `organizations` | Tenant root (slug, plan, AWS account id) |
| `users` | Members (`role`: owner/admin/analyst/viewer) |
| `refresh_tokens` | Hashed refresh tokens, expiry, revoke |
| `cloud_resources` | Inventory (provider, type, region, cost estimate, tags JSONB) |
| `cloud_metrics` | Time-series samples (org and/or resource scoped) |
| `forecasts` | Predicted cost + optional bounds |
| `recommendations` | Optimization actions + savings + explanation JSONB |
| `alerts` | Anomalies / budget / forecast risk |
| `reports` | Generated report metadata + `storage_uri` + summary JSONB |
| `audit_logs` | Security / change audit trail |
| `model_registry` | Registered ML versions (name, version, metrics, artifact path) |

## Relationships (summary)

```text
organizations
  ├── users → refresh_tokens
  ├── cloud_resources
  │     ├── cloud_metrics
  │     ├── forecasts
  │     ├── recommendations
  │     └── alerts
  ├── cloud_metrics (account-level)
  ├── forecasts / recommendations / alerts / reports / audit_logs
  └── (indirect) model_registry via forecasts & recommendations

users → reports.generated_by, alerts.acknowledged_by, model_registry.created_by
```

Deleting an organization **cascades** to users, resources, metrics, forecasts, recommendations, alerts, and reports. Audit logs typically **SET NULL** to preserve history.

## Indexes

Single-column indexes exist on FKs and common filters (`status`, `region`, `category`, …).

Composite indexes (migration `a1b2c3d4e5f6`) target list/sort paths:

- `cloud_resources (organization_id, resource_type, status)`
- `cloud_resources (organization_id, monthly_cost_estimate)`
- `cloud_resources (organization_id, region)`
- `recommendations (organization_id, status)`
- `recommendations (organization_id, cloud_resource_id)`
- `recommendations (organization_id, estimated_monthly_savings)`
- `alerts (organization_id, status, alert_type)`
- `alerts (organization_id, severity, status)`
- `forecasts (organization_id, created_at)` / `(organization_id, forecast_date)`
- `reports (organization_id, status, created_at)` / `(organization_id, report_type, created_at)`
- `cloud_metrics` org+name+recorded / resource+recorded (from core schema)

## JSONB fields

Used for flexible FinOps payloads: resource `tags` / `metadata`, recommendation `explanation` / `action_payload`, report `summary`, alert `metadata`, forecast `features_snapshot`.

Prefer documented keys in services; avoid ad-hoc unbounded growth.

## Enums

Defined in `app/models/enums.py` and mirrored as PostgreSQL enums (resource type/status, recommendation category/status, alert type/severity/status, report type/status, user roles, model names, …).

## Backup & ops tips

- Use managed Postgres snapshots in production
- Run `VACUUM ANALYZE` after large metric ingest batches
- Keep `alembic_version` in sync across environments before app rollout
