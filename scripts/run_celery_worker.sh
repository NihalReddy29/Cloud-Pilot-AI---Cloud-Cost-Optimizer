#!/usr/bin/env bash
# Run Celery worker (Linux/macOS / Docker)
set -euo pipefail
cd "$(dirname "$0")/../backend"
exec celery -A app.workers.celery_app.celery_app worker --loglevel=INFO --queues=cloudpilot --concurrency="${CELERY_CONCURRENCY:-2}"
