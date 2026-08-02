# CloudPilot AI documentation

## Guides

| Document | Audience |
|----------|----------|
| [Architecture overview](architecture/overview.md) | Engineers, reviewers |
| [API documentation](api/README.md) | Frontend & API consumers |
| [Deployment guide](deployment.md) | DevOps / release |
| [Developer guide](developer-guide.md) | Contributors |
| [Database documentation](database.md) | Backend / data |
| [ML documentation](ml/README.md) | ML & FinOps engineers |
| [Contributing](../CONTRIBUTING.md) | All contributors |

## Architecture deep dives

| Topic | Doc |
|-------|-----|
| Docker | [architecture/docker.md](architecture/docker.md) |
| CI/CD | [architecture/ci-cd.md](architecture/ci-cd.md) |
| REST conventions | [architecture/rest-api.md](architecture/rest-api.md) |
| Database schema (ER) | [architecture/database-schema.md](architecture/database-schema.md) |
| Redis | [architecture/redis.md](architecture/redis.md) |
| Celery | [architecture/celery.md](architecture/celery.md) |
| Monitoring | [architecture/monitoring.md](architecture/monitoring.md) |
| Performance | [architecture/performance.md](architecture/performance.md) |
| Testing | [architecture/testing.md](architecture/testing.md) |
| AWS | [architecture/aws.md](architecture/aws.md) |
| Auth API detail | [api/authentication.md](api/authentication.md) |

## ML deep dives

| Topic | Doc |
|-------|-----|
| Preprocessing | [architecture/ml-preprocessing.md](architecture/ml-preprocessing.md) |
| Forecasting | [architecture/ml-forecasting.md](architecture/ml-forecasting.md) |
| Anomaly detection | [architecture/ml-anomaly.md](architecture/ml-anomaly.md) |
| Recommendations | [architecture/ml-recommendation.md](architecture/ml-recommendation.md) |
| Explainability (SHAP) | [architecture/ml-explainability.md](architecture/ml-explainability.md) |
| Model registry | [architecture/model-registry.md](architecture/model-registry.md) |

## Interactive API docs

With the backend running:

- Swagger UI: http://localhost:8000/docs  
- ReDoc: http://localhost:8000/redoc  
- OpenAPI JSON: http://localhost:8000/openapi.json  
