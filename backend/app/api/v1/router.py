"""
API v1 router aggregation.

Feature routers are mounted here as they are implemented.
"""

from fastapi import APIRouter

from app.api.v1 import (
    anomaly,
    auth,
    aws_s3,
    cache,
    dashboard,
    explain,
    forecast,
    health,
    jobs,
    models,
    recommendations,
    reports,
    resources,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router, prefix="/health", tags=["Health"])
api_v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_v1_router.include_router(resources.router, prefix="/resources", tags=["Resources"])
api_v1_router.include_router(aws_s3.router, prefix="/aws/s3-buckets", tags=["AWS S3"])
api_v1_router.include_router(forecast.router, prefix="/forecast", tags=["Forecasting"])
api_v1_router.include_router(anomaly.router, prefix="/anomalies", tags=["Anomaly Detection"])
api_v1_router.include_router(
    recommendations.router, prefix="/recommendations", tags=["Recommendations"]
)
api_v1_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_v1_router.include_router(explain.router, prefix="/explain", tags=["Explainable AI"])
api_v1_router.include_router(models.router, prefix="/models", tags=["Model Registry"])
api_v1_router.include_router(cache.router, prefix="/cache", tags=["Cache"])
api_v1_router.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])
