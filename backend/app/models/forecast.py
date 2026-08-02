"""Cost forecast ORM model."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.cloud_resource import CloudResource
    from app.models.model_registry import ModelRegistry
    from app.models.organization import Organization


class Forecast(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Point (and optional interval) cost forecast produced by the ML pipeline.

    Linked to the ModelRegistry version that generated it so predictions
    remain auditable after model rollbacks.
    """

    __tablename__ = "forecasts"
    __table_args__ = (
        Index("ix_forecasts_org_created", "organization_id", "created_at"),
        Index("ix_forecasts_org_date", "organization_id", "forecast_date"),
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
    model_registry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    horizon_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        server_default="30",
    )
    predicted_cost: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    lower_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    upper_bound: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="USD", server_default="USD"
    )
    features_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )

    organization: Mapped[Organization] = relationship("Organization", back_populates="forecasts")
    cloud_resource: Mapped[CloudResource | None] = relationship(
        "CloudResource",
        back_populates="forecasts",
    )
    model: Mapped[ModelRegistry | None] = relationship(
        "ModelRegistry",
        back_populates="forecasts",
    )

    def __repr__(self) -> str:
        return f"<Forecast id={self.id} date={self.forecast_date} predicted={self.predicted_cost}>"
