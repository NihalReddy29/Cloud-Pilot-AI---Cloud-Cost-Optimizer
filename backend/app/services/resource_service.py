"""Cloud resource inventory service."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, apply_sorting, paginate
from app.core.exceptions import NotFoundError
from app.models.cloud_resource import CloudResource
from app.models.enums import CloudProvider, ResourceStatus, ResourceType


class ResourceService:
    """List / get cloud resources with filter, sort, pagination."""

    SORTABLE = {
        "created_at": CloudResource.created_at,
        "updated_at": CloudResource.updated_at,
        "resource_name": CloudResource.resource_name,
        "region": CloudResource.region,
        "monthly_cost_estimate": CloudResource.monthly_cost_estimate,
        "resource_type": CloudResource.resource_type,
        "status": CloudResource.status,
    }

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_resources(
        self,
        organization_id: UUID,
        *,
        pagination: PaginationParams,
        sort: SortParams,
        provider: CloudProvider | None = None,
        resource_type: ResourceType | None = None,
        status: ResourceStatus | None = None,
        region: str | None = None,
        q: str | None = None,
    ) -> Page[dict[str, Any]]:
        stmt = select(CloudResource).where(CloudResource.organization_id == organization_id)
        if provider is not None:
            stmt = stmt.where(CloudResource.provider == provider)
        if resource_type is not None:
            stmt = stmt.where(CloudResource.resource_type == resource_type)
        if status is not None:
            stmt = stmt.where(CloudResource.status == status)
        if region:
            stmt = stmt.where(CloudResource.region == region)
        if q:
            like = f"%{q}%"
            stmt = stmt.where(
                (CloudResource.resource_name.ilike(like)) | (CloudResource.resource_id.ilike(like))
            )

        stmt = apply_sorting(stmt, CloudResource, sort, allowed=self.SORTABLE)
        rows, total = paginate(self._db, stmt, pagination)
        return Page.from_parts(
            [self._serialize(r) for r in rows],
            total=total,
            pagination=pagination,
        )

    def get_resource(self, organization_id: UUID, resource_id: UUID) -> dict[str, Any]:
        row = self._db.scalar(
            select(CloudResource).where(
                CloudResource.id == resource_id,
                CloudResource.organization_id == organization_id,
            )
        )
        if row is None:
            raise NotFoundError(f"Resource not found: {resource_id}")
        return self._serialize(row)

    @staticmethod
    def _serialize(row: CloudResource) -> dict[str, Any]:
        return {
            "id": str(row.id),
            "organization_id": str(row.organization_id),
            "provider": row.provider.value if hasattr(row.provider, "value") else str(row.provider),
            "resource_type": (
                row.resource_type.value
                if hasattr(row.resource_type, "value")
                else str(row.resource_type)
            ),
            "resource_id": row.resource_id,
            "resource_name": row.resource_name,
            "region": row.region,
            "status": row.status.value if hasattr(row.status, "value") else str(row.status),
            "monthly_cost_estimate": (
                float(row.monthly_cost_estimate) if row.monthly_cost_estimate is not None else None
            ),
            "tags": row.tags or {},
            "metadata": row.extra_metadata or {},
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
