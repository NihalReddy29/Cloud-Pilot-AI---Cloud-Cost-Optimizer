"""
Celery Beat schedule definitions.

Scheduling model (UTC):

Every hour at ``:00`` Beat enqueues ``cloudpilot.hourly_pipeline``.
That task fans out an ordered Celery chain on the worker:

  collect metrics → run ML → refresh cache → generate alerts → generate reports

Individual tasks remain callable via the Jobs API for manual / org-scoped runs.
API handlers only call ``.delay()`` — they never execute job logic inline.
"""

from __future__ import annotations

from celery.schedules import crontab

from app.core.config import settings

BEAT_SCHEDULE: dict = {
    "hourly-finops-pipeline": {
        "task": "cloudpilot.hourly_pipeline",
        "schedule": crontab(
            minute=settings.CELERY_PIPELINE_MINUTE,
            hour=settings.CELERY_PIPELINE_HOUR,
        ),
        "options": {"queue": "cloudpilot"},
    },
    "daily-scheduled-reports": {
        "task": "cloudpilot.run_scheduled_reports",
        "schedule": crontab(minute=10, hour=6),
        "options": {"queue": "cloudpilot"},
    },
}

# Optional staggered individual schedules (disabled by default to avoid
# duplicating the pipeline). Enable with CELERY_ENABLE_STAGGERED_JOBS=true.
if settings.CELERY_ENABLE_STAGGERED_JOBS:
    BEAT_SCHEDULE.update(
        {
            "hourly-collect-cloud-metrics": {
                "task": "cloudpilot.collect_cloud_metrics",
                "schedule": crontab(minute=5),
                "options": {"queue": "cloudpilot"},
            },
            "hourly-run-ml-models": {
                "task": "cloudpilot.run_ml_models",
                "schedule": crontab(minute=15),
                "options": {"queue": "cloudpilot"},
            },
            "hourly-refresh-cache": {
                "task": "cloudpilot.refresh_cache",
                "schedule": crontab(minute=25),
                "options": {"queue": "cloudpilot"},
            },
            "hourly-generate-alerts": {
                "task": "cloudpilot.generate_alerts",
                "schedule": crontab(minute=35),
                "options": {"queue": "cloudpilot"},
            },
            "hourly-generate-reports": {
                "task": "cloudpilot.generate_reports",
                "schedule": crontab(minute=45),
                "options": {"queue": "cloudpilot"},
            },
        }
    )
