"""Organization (tenant) ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.audit_log import AuditLog
    from app.models.cloud_metric import CloudMetric
    from app.models.cloud_resource import CloudResource
    from app.models.forecast import Forecast
    from app.models.recommendation import Recommendation
    from app.models.report import Report
    from app.models.user import User


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Multi-tenant root entity.

    Every domain row (users, resources, metrics, …) is scoped to an
    organization so data never leaks across customers.
    """

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    billing_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    aws_account_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    plan: Mapped[str] = mapped_column(
        String(50), nullable=False, default="free", server_default="free"
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    users: Mapped[list[User]] = relationship(
        "User",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    cloud_resources: Mapped[list[CloudResource]] = relationship(
        "CloudResource",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    cloud_metrics: Mapped[list[CloudMetric]] = relationship(
        "CloudMetric",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    forecasts: Mapped[list[Forecast]] = relationship(
        "Forecast",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    alerts: Mapped[list[Alert]] = relationship(
        "Alert",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list[Report]] = relationship(
        "Report",
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list[AuditLog]] = relationship(
        "AuditLog",
        back_populates="organization",
    )

    def __repr__(self) -> str:
        return f"<Organization id={self.id} slug={self.slug!r}>"
