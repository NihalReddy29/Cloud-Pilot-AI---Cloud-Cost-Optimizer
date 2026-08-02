"""Domain enumerations persisted as PostgreSQL ENUM / constrained strings."""

from __future__ import annotations

import enum


class UserRole(str, enum.Enum):
    """Organization membership roles (RBAC foundation)."""

    OWNER = "owner"
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class CloudProvider(str, enum.Enum):
    """Supported cloud providers."""

    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class ResourceType(str, enum.Enum):
    """High-level cloud resource categories tracked by CloudPilot."""

    EC2 = "ec2"
    RDS = "rds"
    S3 = "s3"
    LAMBDA = "lambda"
    EBS = "ebs"
    ELB = "elb"
    OTHER = "other"


class ResourceStatus(str, enum.Enum):
    """Lifecycle status of a discovered cloud resource."""

    RUNNING = "running"
    STOPPED = "stopped"
    TERMINATED = "terminated"
    UNKNOWN = "unknown"


class RecommendationCategory(str, enum.Enum):
    """Optimization recommendation categories."""

    RIGHTSIZING = "rightsizing"
    IDLE_RESOURCE = "idle_resource"
    RESERVED_INSTANCE = "reserved_instance"
    STORAGE = "storage"
    NETWORKING = "networking"
    OTHER = "other"


class RecommendationStatus(str, enum.Enum):
    """Workflow status for a recommendation."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    DISMISSED = "dismissed"
    APPLIED = "applied"
    EXPIRED = "expired"


class AlertType(str, enum.Enum):
    """Alert classification."""

    ANOMALY = "anomaly"
    BUDGET = "budget"
    FORECAST = "forecast"
    SYSTEM = "system"


class AlertSeverity(str, enum.Enum):
    """Alert severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    """Alert workflow status."""

    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class ReportType(str, enum.Enum):
    """Generated report kinds."""

    COST_SUMMARY = "cost_summary"
    FORECAST = "forecast"
    RECOMMENDATIONS = "recommendations"
    ANOMALIES = "anomalies"
    EXECUTIVE = "executive"


class ReportStatus(str, enum.Enum):
    """Report generation status."""

    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


class ModelName(str, enum.Enum):
    """Registered ML model families."""

    FORECASTING = "forecasting"
    ANOMALY = "anomaly"
    RECOMMENDATION = "recommendation"


class ModelStatus(str, enum.Enum):
    """Model registry lifecycle status.

    Only ACTIVE models are used for inference. Supports rollback by
    activating a previous version and archiving the current one.
    """

    TRAINING = "training"
    ACTIVE = "active"
    ARCHIVED = "archived"
    FAILED = "failed"
