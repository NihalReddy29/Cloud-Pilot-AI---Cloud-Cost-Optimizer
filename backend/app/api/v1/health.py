"""
Health check endpoints for observability and readiness probes.

- GET /api/v1/health / /live — liveness
- GET /api/v1/health/ready — aggregate readiness
- GET /api/v1/health/db|cache|aws|ml — component probes
"""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.cache.redis_client import check_redis_connection
from app.cloud.exceptions import CloudError
from app.cloud.iam import IAMService
from app.core.config import settings
from app.database.session import engine
from app.observability.metrics import observe_component
from app.services.anomaly_service import AnomalyService
from app.services.explainability_service import ExplainabilityService
from app.services.forecast_service import ForecastService
from app.services.model_registry_service import ModelRegistryService
from app.services.recommendation_service import RecommendationService

router = APIRouter()


@router.get("")
@router.get("/live")
async def health() -> dict[str, Any]:
    """Liveness probe — process is up."""
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/ready")
async def health_ready() -> JSONResponse:
    """
    Aggregate readiness probe — PostgreSQL + Redis (required) and optional ML/AWS.

    Returns 200 when core dependencies are healthy; 503 otherwise.
    """
    checks: dict[str, Any] = {}

    # Database
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks["postgresql"] = {"status": "ok"}
        observe_component("postgresql", True)
    except Exception as exc:  # noqa: BLE001
        checks["postgresql"] = {"status": "error", "detail": str(exc)}
        observe_component("postgresql", False)

    # Cache
    cache_ok = check_redis_connection(settings.REDIS_CACHE_DB)
    session_ok = check_redis_connection(settings.REDIS_SESSION_DB)
    redis_ok = cache_ok and session_ok
    checks["redis"] = {
        "status": "ok" if redis_ok else "error",
        "cache_ok": cache_ok,
        "session_ok": session_ok,
    }
    observe_component("redis", redis_ok)

    # ML (non-blocking for readiness — reported as info)
    forecast = ForecastService().health()
    anomaly = AnomalyService().health()
    recommendation = RecommendationService().health()
    checks["ml"] = {
        "forecasting": forecast.get("status"),
        "anomaly": anomaly.get("status"),
        "recommendation": recommendation.get("status"),
    }
    observe_component("ml_forecasting", forecast.get("status") == "ok")
    observe_component("ml_anomaly", anomaly.get("status") == "ok")
    observe_component("ml_recommendation", recommendation.get("status") == "ok")

    core_ok = checks["postgresql"]["status"] == "ok" and redis_ok
    payload = {
        "status": "ok" if core_ok else "error",
        "service": settings.APP_NAME,
        "checks": checks,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    code = status.HTTP_200_OK if core_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=payload, status_code=code)


@router.get("/db")
async def health_db() -> JSONResponse:
    """Readiness probe — PostgreSQL connectivity."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        payload = {
            "status": "ok",
            "component": "postgresql",
            "host": settings.POSTGRES_HOST,
            "database": settings.POSTGRES_DB,
        }
        return JSONResponse(content=payload, status_code=status.HTTP_200_OK)
    except Exception as exc:  # noqa: BLE001 — surface connection errors to operators
        payload = {
            "status": "error",
            "component": "postgresql",
            "detail": str(exc),
        }
        return JSONResponse(
            content=payload,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


@router.get("/cache")
async def health_cache() -> JSONResponse:
    """Readiness probe — Redis connectivity (cache + session DBs)."""
    cache_ok = check_redis_connection(settings.REDIS_CACHE_DB)
    session_ok = check_redis_connection(settings.REDIS_SESSION_DB)
    ok = cache_ok and session_ok
    payload = {
        "status": "ok" if ok else "error",
        "component": "redis",
        "host": settings.REDIS_HOST,
        "port": settings.REDIS_PORT,
        "databases": {
            "cache": {"db": settings.REDIS_CACHE_DB, "ok": cache_ok},
            "session": {"db": settings.REDIS_SESSION_DB, "ok": session_ok},
        },
        "celery": {
            "broker": settings.celery_broker,
            "backend": settings.celery_backend,
        },
    }
    code = status.HTTP_200_OK if ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=payload, status_code=code)


@router.get("/aws")
async def health_aws() -> JSONResponse:
    """Readiness probe — AWS credentials / STS identity."""
    if not settings.AWS_ENABLED:
        return JSONResponse(
            content={
                "status": "disabled",
                "component": "aws",
                "enabled": False,
                "detail": "Set AWS_ENABLED=true to activate AWS integration",
            },
            status_code=status.HTTP_200_OK,
        )

    try:
        identity = IAMService().get_caller_identity()
        payload = {
            "status": "ok",
            "component": "aws",
            "enabled": True,
            "region": settings.AWS_REGION,
            "account": identity.get("account"),
            "arn": identity.get("arn"),
        }
        return JSONResponse(content=payload, status_code=status.HTTP_200_OK)
    except CloudError as exc:
        return JSONResponse(
            content={
                "status": "error",
                "component": "aws",
                "enabled": True,
                "detail": str(exc),
            },
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


@router.get("/ml")
async def health_ml() -> JSONResponse:
    """Readiness probe — active forecasting + anomaly + recommendation artifacts."""
    forecast = ForecastService().health()
    anomaly = AnomalyService().health()
    recommendation = RecommendationService().health()
    explainability = ExplainabilityService().health()
    registry = ModelRegistryService().health()
    components = [forecast, anomaly, recommendation]
    ready_count = sum(1 for c in components if c.get("status") == "ok")
    if ready_count == len(components):
        status_label = "ok"
    elif ready_count > 0:
        status_label = "partial"
    else:
        status_label = "not_ready"
    if explainability.get("status") != "ok" and status_label == "ok":
        status_label = "partial"
    payload = {
        "status": status_label,
        "component": "ml",
        "forecasting": forecast,
        "anomaly": anomaly,
        "recommendation": recommendation,
        "explainability": explainability,
        "model_registry": registry,
    }
    code = status.HTTP_200_OK if ready_count > 0 else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(content=payload, status_code=code)
