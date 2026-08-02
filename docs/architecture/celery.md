# Celery & Scheduling — CloudPilot AI

## Processes

| Process | Role |
|---------|------|
| **API (uvicorn)** | Enqueues jobs via `.delay()` — never runs job logic |
| **Celery Worker** | Executes tasks from the Redis broker queue |
| **Celery Beat** | Emits periodic task messages on a crontab |

```text
Beat ──enqueue──▶ Redis (DB2 broker) ──consume──▶ Worker
                                      │
API  ──.delay()──▶────────────────────┘
                                      │
                                   results → Redis (DB3 backend)
```

## Hourly schedule (UTC)

Default Beat entry:

| Time | Task |
|------|------|
| Every hour at `:00` | `cloudpilot.hourly_pipeline` |

Pipeline chain order:

1. `collect_cloud_metrics`
2. `run_ml_models`
3. `refresh_cache`
4. `generate_alerts`
5. `generate_reports`

Optional staggered individual schedules can be enabled with
`CELERY_ENABLE_STAGGERED_JOBS=true` (minutes :05 / :15 / :25 / :35 / :45).

## Why this never blocks the API

HTTP handlers in `/api/v1/jobs/*` only publish a message to Redis and return
`{ task_id, status: queued }`. Heavy work (DB writes, ML, cache warming)
happens exclusively inside worker processes.

## Local run (Windows)

```powershell
# terminal 1 — API
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# terminal 2 — worker (solo pool required on Windows)
.\scripts\run_celery_worker.ps1

# terminal 3 — beat
.\scripts\run_celery_beat.ps1
```

## Docker

`docker compose up` starts `celery_worker` and `celery_beat` alongside the API.
