"""User ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import UserRole
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.alert import Alert
    from app.models.audit_log import AuditLog
    from app.models.model_registry import ModelRegistry
    from app.models.organization import Organization
    from app.models.refresh_token import RefreshToken
    from app.models.report import Report


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Authenticated platform user belonging to exactly one organization.

    Passwords are stored hashed only (`hashed_password`).
    """

    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("organization_id", "email", name="uq_users_org_email"),)

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=UserRole.VIEWER,
        server_default=UserRole.VIEWER.value,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship("Organization", back_populates="users")
    reports: Mapped[list[Report]] = relationship("Report", back_populates="generated_by_user")
    acknowledged_alerts: Mapped[list[Alert]] = relationship(
        "Alert",
        back_populates="acknowledged_by_user",
        foreign_keys="Alert.acknowledged_by",
    )
    audit_logs: Mapped[list[AuditLog]] = relationship("AuditLog", back_populates="user")
    registered_models: Mapped[list[ModelRegistry]] = relationship(
        "ModelRegistry",
        back_populates="created_by_user",
    )
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @property
    def is_admin(self) -> bool:
        """Admin RBAC: organization owners and admins."""
        return self.role in {UserRole.OWNER, UserRole.ADMIN}

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"
