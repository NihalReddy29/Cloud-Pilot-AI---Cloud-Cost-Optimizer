"""Cloud resources REST API."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, pagination_deps, sort_deps
from app.database.session import get_db
from app.dependencies.auth import CurrentUser
from app.models.enums import CloudProvider, ResourceStatus, ResourceType
from app.services.resource_service import ResourceService

router = APIRouter()


@router.get(
    "",
    response_model=Page[dict],
    summary="List cloud resources",
    description="Paginated inventory with filtering and sorting.",
)
def list_resources(
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(pagination_deps),
    sort: SortParams = Depends(sort_deps),
    provider: CloudProvider | None = Query(None),
    resource_type: ResourceType | None = Query(None),
    status: ResourceStatus | None = Query(None),
    region: str | None = Query(None, description="Exact region match, e.g. us-east-1"),
    q: str | None = Query(None, description="Search resource_name / resource_id"),
    db: Session = Depends(get_db),
) -> Page[dict]:
    return ResourceService(db).list_resources(
        current_user.organization_id,
        pagination=pagination,
        sort=sort,
        provider=provider,
        resource_type=resource_type,
        status=status,
        region=region,
        q=q,
    )


@router.get(
    "/{resource_id}",
    summary="Get cloud resource",
)
def get_resource(
    resource_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return ResourceService(db).get_resource(current_user.organization_id, resource_id)
