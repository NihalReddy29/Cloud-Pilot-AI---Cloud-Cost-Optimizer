"""Cloud metric time-series ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.cloud_resource import CloudResource
    from app.models.organization import Organization


class CloudMetric(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """
    Historical metric sample collected from the cloud provider.

    Append-oriented: rows are inserted by collectors and rarely updated.
    Supports both resource-scoped and organization-scoped metrics
    (`cloud_resource_id` may be NULL for account-level cost totals).
    """

    __tablename__ = "cloud_metrics"
    __table_args__ = (
        Index(
            "ix_cloud_metrics_org_name_recorded",
            "organization_id",
            "metric_name",
            "recorded_at",
        ),
        Index(
            "ix_cloud_metrics_resource_recorded",
            "cloud_resource_id",
            "recorded_at",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cloud_resource_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cloud_resources.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    dimensions: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )

    organization: Mapped[Organization] = relationship(
        "Organization", back_populates="cloud_metrics"
    )
    cloud_resource: Mapped[CloudResource | None] = relationship(
        "CloudResource",
        back_populates="metrics",
    )

    def __repr__(self) -> str:
        return f"<CloudMetric id={self.id} name={self.metric_name!r} value={self.metric_value}>"
