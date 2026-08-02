"""
Shared REST query helpers — pagination, filtering, sorting.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, Field
from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Standard page / page_size query parameters."""

    page: int = Field(default=1, ge=1, description="1-based page index")
    page_size: int = Field(default=20, ge=1, le=200, description="Items per page (max 200)")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def pagination_deps(
    page: int = Query(1, ge=1, description="1-based page index"),
    page_size: int = Query(20, ge=1, le=200, description="Items per page (max 200)"),
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


class SortParams(BaseModel):
    """
    Sorting: ``sort_by`` field name + ``sort_order`` asc|desc.

    Unknown fields are rejected by the caller via an allow-list.
    """

    sort_by: str = Field(default="created_at", description="Column / field to sort by")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$", description="asc or desc")


def sort_deps(
    sort_by: str = Query("created_at", description="Field to sort by"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$", description="asc or desc"),
) -> SortParams:
    return SortParams(sort_by=sort_by, sort_order=sort_order)


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int
    has_next: bool
    has_prev: bool


class Page(BaseModel, Generic[T]):
    """Paginated response envelope."""

    items: list[T]
    meta: PageMeta

    @classmethod
    def from_parts(
        cls,
        items: Sequence[T],
        *,
        total: int,
        pagination: PaginationParams,
    ) -> Page[T]:
        total_pages = (
            max(1, (total + pagination.page_size - 1) // pagination.page_size) if total else 0
        )
        if total == 0:
            total_pages = 0
        return cls(
            items=list(items),
            meta=PageMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page * pagination.page_size < total,
                has_prev=pagination.page > 1 and total > 0,
            ),
        )


def apply_sorting(
    stmt: Select[Any],
    model: type,
    sort: SortParams,
    *,
    allowed: dict[str, Any],
) -> Select[Any]:
    """
    Apply ORDER BY using an allow-listed mapping of query names → columns.
    """
    from app.core.exceptions import ValidationAppError

    column = allowed.get(sort.sort_by)
    if column is None:
        raise ValidationAppError(
            f"Invalid sort_by '{sort.sort_by}'. Allowed: {', '.join(sorted(allowed))}",
            details={"allowed": sorted(allowed.keys())},
        )
    order = asc(column) if sort.sort_order == "asc" else desc(column)
    return stmt.order_by(order)


def paginate(
    db: Session,
    stmt: Select[Any],
    pagination: PaginationParams,
) -> tuple[list[Any], int]:
    """Execute count + page slice for a SQLAlchemy select."""
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(stmt.offset(pagination.offset).limit(pagination.limit)).all())
    return rows, total


class ErrorBody(BaseModel):
    """Stable error payload for OpenAPI."""

    error: str
    code: str
    details: Any = None
    request_id: str | None = None
