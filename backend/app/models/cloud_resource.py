"""Cloud resource ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import CloudProvider, ResourceStatus, ResourceType
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.cloud_metric import CloudMetric
    from app.models.forecast import Forecast
    from app.models.organization import Organization
    from app.models.recommendation import Recommendation


class CloudResource(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Discovered cloud asset (EC2, RDS, S3, …) owned by an organization.

    `resource_id` stores the provider-native identifier (e.g. AWS instance id
    or ARN fragment). Tags and opaque provider metadata live in JSONB.
    """

    __tablename__ = "cloud_resources"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "provider",
            "resource_id",
            name="uq_cloud_resources_org_provider_resource",
        ),
        Index(
            "ix_cloud_resources_org_type_status",
            "organization_id",
            "resource_type",
            "status",
        ),
        Index(
            "ix_cloud_resources_org_cost",
            "organization_id",
            "monthly_cost_estimate",
        ),
        Index(
            "ix_cloud_resources_org_region",
            "organization_id",
            "region",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider: Mapped[CloudProvider] = mapped_column(
        Enum(CloudProvider, name="cloud_provider", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=CloudProvider.AWS,
        server_default=CloudProvider.AWS.value,
    )
    resource_type: Mapped[ResourceType] = mapped_column(
        Enum(ResourceType, name="resource_type", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )
    resource_id: Mapped[str] = mapped_column(String(512), nullable=False)
    resource_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    region: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[ResourceStatus] = mapped_column(
        Enum(
            ResourceStatus, name="resource_status", values_callable=lambda x: [e.value for e in x]
        ),
        nullable=False,
        default=ResourceStatus.UNKNOWN,
        server_default=ResourceStatus.UNKNOWN.value,
    )
    monthly_cost_estimate: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    tags: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default="{}"
    )
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship(
        "Organization", back_populates="cloud_resources"
    )
    metrics: Mapped[list[CloudMetric]] = relationship(
        "CloudMetric",
        back_populates="cloud_resource",
        cascade="all, delete-orphan",
    )
    forecasts: Mapped[list[Forecast]] = relationship(
        "Forecast",
        back_populates="cloud_resource",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation",
        back_populates="cloud_resource",
    )
    alerts: Mapped[list[Alert]] = relationship(
        "Alert",
        back_populates="cloud_resource",
    )

    def __repr__(self) -> str:
        return (
            f"<CloudResource id={self.id} type={self.resource_type} "
            f"resource_id={self.resource_id!r}>"
        )
