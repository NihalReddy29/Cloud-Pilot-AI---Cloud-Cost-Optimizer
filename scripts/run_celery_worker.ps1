# Run Celery worker (Windows-friendly solo pool)
# Usage: from backend/  .\scripts may be at repo root

Set-Location $PSScriptRoot\..\backend
.\.venv\Scripts\celery.exe -A app.workers.celery_app.celery_app worker --loglevel=INFO --pool=solo --queues=cloudpilot
