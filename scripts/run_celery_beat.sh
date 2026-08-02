#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
exec celery -A app.workers.celery_app.celery_app beat --loglevel=INFO
