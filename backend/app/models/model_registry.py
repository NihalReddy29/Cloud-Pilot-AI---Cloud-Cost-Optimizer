"""ML model registry ORM model."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.enums import ModelName, ModelStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.forecast import Forecast
    from app.models.recommendation import Recommendation
    from app.models.user import User


class ModelRegistry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Versioned registry of trained ML artifacts.

    Models are never overwritten: each train creates a new `(name, version)`
    row pointing at `saved_models/<name>/<version>/`. Exactly one row per
    `name` should be ACTIVE at inference time (enforced in service layer).
    """

    __tablename__ = "model_registry"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_model_registry_name_version"),)

    name: Mapped[ModelName] = mapped_column(
        Enum(ModelName, name="model_name", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[ModelStatus] = mapped_column(
        Enum(ModelStatus, name="model_status", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ModelStatus.TRAINING,
        server_default=ModelStatus.TRAINING.value,
        index=True,
    )
    artifact_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    model_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    training_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    trained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    created_by_user: Mapped[User | None] = relationship(
        "User",
        back_populates="registered_models",
    )
    forecasts: Mapped[list[Forecast]] = relationship("Forecast", back_populates="model")
    recommendations: Mapped[list[Recommendation]] = relationship(
        "Recommendation",
        back_populates="model",
    )

    def __repr__(self) -> str:
        return (
            f"<ModelRegistry id={self.id} name={self.name} "
            f"version={self.version!r} status={self.status}>"
        )
