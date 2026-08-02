"""
CloudPilot AI — FastAPI application factory.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.errors import register_exception_handlers
from app.api.openapi import API_DESCRIPTION, OPENAPI_TAGS
from app.api.v1.router import api_v1_router
from app.cache.redis_client import close_redis_clients
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.middleware.authentication import AuthenticationMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.observability import setup_observability

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown hooks."""
    configure_logging()
    logger.info(
        "Starting CloudPilot AI",
        extra={"environment": settings.APP_ENV, "version": settings.APP_VERSION},
    )
    yield
    close_redis_clients()
    logger.info("Shutting down CloudPilot AI")


def create_app() -> FastAPI:
    """
    Build and configure the FastAPI application.

    Returns:
        Configured FastAPI instance.
    """
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=API_DESCRIPTION,
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        contact={"name": "CloudPilot AI", "url": "https://github.com"},
        license_info={"name": "Proprietary"},
    )

    register_exception_handlers(application)

    # Middleware order: last added = outermost on the request path.
    # Desired inbound order:
    #   Prometheus → GZip → CORS → Security → RateLimit → Logging → Auth → route
    application.add_middleware(AuthenticationMiddleware)
    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
        expose_headers=settings.CORS_EXPOSE_HEADERS,
        max_age=settings.CORS_MAX_AGE,
    )
    if settings.GZIP_ENABLED:
        application.add_middleware(GZipMiddleware, minimum_size=settings.GZIP_MINIMUM_SIZE)

    setup_observability(application)

    application.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    @application.get("/", tags=["Root"])
    async def root() -> dict[str, str]:
        """Root welcome endpoint."""
        return {
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "api": settings.API_V1_PREFIX,
            "health": f"{settings.API_V1_PREFIX}/health",
            "ready": f"{settings.API_V1_PREFIX}/health/ready",
            "metrics": settings.METRICS_PATH,
        }

    return application


app = create_app()
