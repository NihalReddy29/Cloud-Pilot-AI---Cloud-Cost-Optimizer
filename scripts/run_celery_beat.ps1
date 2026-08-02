# Run Celery Beat scheduler
Set-Location $PSScriptRoot\..\backend
.\.venv\Scripts\celery.exe -A app.workers.celery_app.celery_app beat --loglevel=INFO
