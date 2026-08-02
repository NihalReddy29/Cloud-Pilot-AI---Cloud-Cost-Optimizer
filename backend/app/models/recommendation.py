"""Optimization recommendation ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import RecommendationCategory, RecommendationStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.cloud_resource import CloudResource
    from app.models.model_registry import ModelRegistry
    from app.models.organization import Organization


class Recommendation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    AI-generated resource optimization recommendation.

    `explanation` stores SHAP / XAI payloads. `action_payload` holds the
    structured change the operator (or automation) can apply.
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        Index("ix_recommendations_org_status", "organization_id", "status"),
        Index(
            "ix_recommendations_org_resource",
            "organization_id",
            "cloud_resource_id",
        ),
        Index(
            "ix_recommendations_org_savings",
            "organization_id",
            "estimated_monthly_savings",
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
    model_registry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("model_registry.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[RecommendationCategory] = mapped_column(
        Enum(
            RecommendationCategory,
            name="recommendation_category",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
        index=True,
    )
    status: Mapped[RecommendationStatus] = mapped_column(
        Enum(
            RecommendationStatus,
            name="recommendation_status",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
        default=RecommendationStatus.PENDING,
        server_default=RecommendationStatus.PENDING.value,
        index=True,
    )
    current_monthly_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    estimated_monthly_savings: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    explanation: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    action_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship(
        "Organization",
        back_populates="recommendations",
    )
    cloud_resource: Mapped[CloudResource | None] = relationship(
        "CloudResource",
        back_populates="recommendations",
    )
    model: Mapped[ModelRegistry | None] = relationship(
        "ModelRegistry",
        back_populates="recommendations",
    )

    def __repr__(self) -> str:
        return f"<Recommendation id={self.id} title={self.title!r} status={self.status}>"
