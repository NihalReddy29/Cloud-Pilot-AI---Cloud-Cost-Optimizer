"""
SQLAlchemy ORM models for CloudPilot AI.

Importing this package registers all tables on `Base.metadata` for Alembic.
"""

from app.database.session import Base
from app.models.alert import Alert
from app.models.audit_log import AuditLog
from app.models.cloud_metric import CloudMetric
from app.models.cloud_resource import CloudResource
from app.models.enums import (
    AlertSeverity,
    AlertStatus,
    AlertType,
    CloudProvider,
    ModelName,
    ModelStatus,
    RecommendationCategory,
    RecommendationStatus,
    ReportStatus,
    ReportType,
    ResourceStatus,
    ResourceType,
    UserRole,
)
from app.models.forecast import Forecast
from app.models.model_registry import ModelRegistry
from app.models.organization import Organization
from app.models.recommendation import Recommendation
from app.models.refresh_token import RefreshToken
from app.models.report import Report
from app.models.user import User

__all__ = [
    "Base",
    "Organization",
    "User",
    "CloudResource",
    "CloudMetric",
    "Forecast",
    "Recommendation",
    "Alert",
    "Report",
    "AuditLog",
    "ModelRegistry",
    "RefreshToken",
    "UserRole",
    "CloudProvider",
    "ResourceType",
    "ResourceStatus",
    "RecommendationCategory",
    "RecommendationStatus",
    "AlertType",
    "AlertSeverity",
    "AlertStatus",
    "ReportType",
    "ReportStatus",
    "ModelName",
    "ModelStatus",
]
