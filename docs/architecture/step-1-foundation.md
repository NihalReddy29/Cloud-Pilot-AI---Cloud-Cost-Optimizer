# Step 1 — Project Foundation

## Goal

Establish the production folder structure and verify that the four core
runtime pieces start successfully:

1. React + TypeScript + Vite frontend
2. FastAPI backend
3. PostgreSQL
4. Redis

## Out of scope

- Authentication
- Domain tables / business APIs
- ML training
- Celery job implementations
- AWS integrations

## Architecture note

We use **Clean Architecture** layering from day one so later features plug into
the correct packages without restructuring:

| Layer | Location | Responsibility |
|-------|----------|----------------|
| Presentation | `backend/app/api` | HTTP routes only |
| Business | `backend/app/services` | Domain logic |
| Repository | `backend/app/repositories` | DB access |
| Infrastructure | `backend/app/database`, `docker/` | Engine, containers |
| Cache | `backend/app/cache` | Redis |
| ML | `backend/app/ml` | Models & inference |
| Cloud | `backend/app/cloud` | AWS SDK |
| Scheduler / Workers | `backend/app/scheduler`, `workers` | Celery |
