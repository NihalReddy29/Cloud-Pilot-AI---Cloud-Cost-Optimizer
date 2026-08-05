"""
Application settings loaded from environment variables.

Uses pydantic-settings so local `.env` and Docker Compose env work the same way.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for CloudPilot AI backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "CloudPilot AI"
    APP_VERSION: str = "0.1.0"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str = Field(
        default="change-me-in-production-use-openssl-rand-hex-32",
        min_length=16,
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    # CORS — NoDecode allows comma-separated values in .env (not only JSON arrays)
    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:5175",
            "http://127.0.0.1:5175",
            "http://localhost:3000",
            "http://localhost:8080",
        ]
    )
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    )
    CORS_ALLOW_HEADERS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "Authorization",
            "Content-Type",
            "Accept",
            "Origin",
            "X-Request-ID",
            "X-Requested-With",
        ]
    )
    CORS_EXPOSE_HEADERS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "X-Request-ID",
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
            "Retry-After",
        ]
    )
    CORS_MAX_AGE: int = 600

    # Rate limiting (Redis fixed-window; falls back to in-memory)
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 1000
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_AUTH_REQUESTS: int = 1000
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = 60

    # Security headers
    SECURITY_HEADERS_ENABLED: bool = True
    SECURITY_HSTS_ENABLED: bool = False  # enable behind HTTPS / production
    SECURITY_HSTS_MAX_AGE: int = 31536000
    SECURITY_CSP: str = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )

    # HTTP compression
    GZIP_ENABLED: bool = True
    GZIP_MINIMUM_SIZE: int = 500

    # HTTP cache headers for safe GET probes
    HTTP_CACHE_HEALTH_MAX_AGE: int = 5

    # PostgreSQL
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "cloudpilot"
    POSTGRES_PASSWORD: str = "cloudpilot"
    POSTGRES_DB: str = "cloudpilot"

    # SQLAlchemy pool
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_PRE_PING: bool = True
    DB_ECHO: bool | None = None  # None → follow APP_DEBUG

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str | None = None
    REDIS_SOCKET_TIMEOUT: float = 2.0
    REDIS_POOL_MAX_CONNECTIONS: int = 50
    REDIS_RETRY_ON_TIMEOUT: bool = True

    # Retry policies (HTTP / Redis / generic)
    RETRY_MAX_ATTEMPTS: int = 3
    RETRY_BASE_DELAY_SECONDS: float = 0.25
    RETRY_MAX_DELAY_SECONDS: float = 4.0

    # AWS botocore retries
    AWS_RETRY_MODE: Literal["legacy", "standard", "adaptive"] = "standard"
    AWS_RETRY_MAX_ATTEMPTS: int = 5

    # Cache TTLs (seconds) — overridable via env
    CACHE_DEFAULT_TTL: int = 300
    CACHE_DASHBOARD_TTL: int = 120
    CACHE_FORECAST_TTL: int = 900
    CACHE_SESSION_TTL: int = 86400
    CACHE_RESOURCES_TTL: int = 60
    CACHE_RECOMMENDATIONS_TTL: int = 90

    # Redis logical DBs
    REDIS_CACHE_DB: int = 0
    REDIS_SESSION_DB: int = 1
    REDIS_CELERY_BROKER_DB: int = 2
    REDIS_CELERY_BACKEND_DB: int = 3

    # Celery (defaults to dedicated Redis DBs when unset)
    CELERY_BROKER_URL: str | None = None
    CELERY_RESULT_BACKEND: str | None = None
    # Beat: hour='*' every hour; minute controls :MM for the pipeline
    CELERY_PIPELINE_HOUR: str = "*"
    CELERY_PIPELINE_MINUTE: int = 0
    CELERY_TASK_SOFT_TIME_LIMIT: int = 300
    CELERY_TASK_TIME_LIMIT: int = 360
    CELERY_ENABLE_STAGGERED_JOBS: bool = False

    # AWS
    AWS_ENABLED: bool = False
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_SESSION_TOKEN: str | None = None
    AWS_PROFILE: str | None = None
    AWS_SECRETS_MANAGER_SECRET_ID: str | None = None
    AWS_ENDPOINT_URL: str | None = None  # LocalStack / custom endpoint
    AWS_SYNC_INVENTORY_ON_COLLECT: bool = True
    AWS_CLOUDWATCH_LOOKBACK_HOURS: int = 6

    # Machine learning artifacts
    ML_ARTIFACT_ROOT: str = "saved_models"
    ML_PREPROCESSING_VERSION: str = "v1"

    # Report file storage (PDF / CSV)
    REPORT_STORAGE_ROOT: str = "generated_reports"

    # Observability
    LOG_FORMAT: Literal["text", "json"] = "text"
    OTEL_ENABLED: bool = False
    OTEL_SERVICE_NAME: str = "cloudpilot-api"
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4318"
    OTEL_TRACES_SAMPLER_ARG: float = 1.0
    METRICS_ENABLED: bool = True
    METRICS_PATH: str = "/metrics"

    @field_validator(
        "CORS_ORIGINS",
        "CORS_ALLOW_METHODS",
        "CORS_ALLOW_HEADERS",
        "CORS_EXPOSE_HEADERS",
        mode="before",
    )
    @classmethod
    def parse_comma_separated_lists(cls, value: object) -> object:
        """Allow comma-separated list values from env strings."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def sqlalchemy_echo(self) -> bool:
        """SQL echo follows APP_DEBUG unless DB_ECHO is set explicitly."""
        return self.APP_DEBUG if self.DB_ECHO is None else self.DB_ECHO

    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy sync database URL (psycopg2)."""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def REDIS_URL(self) -> str:
        """Redis connection URL for the default cache DB."""
        return self._redis_url(self.REDIS_CACHE_DB)

    @property
    def REDIS_SESSION_URL(self) -> str:
        """Redis URL for session storage."""
        return self._redis_url(self.REDIS_SESSION_DB)

    @property
    def celery_broker(self) -> str:
        """Celery broker URL (Redis DB dedicated to the broker)."""
        return self.CELERY_BROKER_URL or self._redis_url(self.REDIS_CELERY_BROKER_DB)

    @property
    def celery_backend(self) -> str:
        """Celery result backend URL (Redis DB dedicated to results)."""
        return self.CELERY_RESULT_BACKEND or self._redis_url(self.REDIS_CELERY_BACKEND_DB)

    def _redis_url(self, db: int) -> str:
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{db}"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton-style)."""
    return Settings()


settings = get_settings()
