# Redis Architecture — CloudPilot AI

## Responsibilities

| Concern | Mechanism |
|---------|-----------|
| General caching | `CacheService` on Redis DB 0 |
| Dashboard cache | `DashboardCache` (org-scoped keys, short TTL) |
| Forecast cache | `ForecastCache` (org-scoped keys, longer TTL) |
| Session storage | `SessionStore` on Redis DB 1 |
| Celery broker | Redis DB 2 (`settings.celery_broker`) |
| Celery backend | Redis DB 3 (`settings.celery_backend`) |
| Pub/Sub | Redis channels under `cloudpilot:events:*` |

## Key design

```text
cloudpilot:cache:{...}              # general
cloudpilot:session:{session_id}     # sessions (DB 1)
cloudpilot:dashboard:{org_id}:...   # dashboard
cloudpilot:forecast:{org_id}:...    # forecasts
cloudpilot:events:...               # pub/sub channels
```

Prefixes stay Cluster-safe. Numbered DBs isolate workloads on standalone Redis.

## Cache-aside pattern

```text
API request
  → CacheService.get(key)
      hit  → return
      miss → compute (DB / ML)
            → CacheService.set(key, value, ttl)
            → return
```

Invalidation: pattern delete (`SCAN` + `DEL`) and optional Pub/Sub
`cache_invalidate` events for multi-instance coordination.

## TTL defaults

| Scope | Default |
|-------|---------|
| General cache | 300s |
| Dashboard | 120s |
| Forecast | 900s |
| Session | 86400s |

All overridable via env (`CACHE_*_TTL`).
