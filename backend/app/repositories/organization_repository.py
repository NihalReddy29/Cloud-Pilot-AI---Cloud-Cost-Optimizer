"""Organization repository — database access only."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.organization import Organization


class OrganizationRepository:
    """Persistence operations for `organizations`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_slug(self, slug: str) -> Organization | None:
        stmt = select(Organization).where(Organization.slug == slug)
        return self._db.scalar(stmt)

    def create(self, *, name: str, slug: str, billing_email: str | None = None) -> Organization:
        organization = Organization(
            name=name,
            slug=slug,
            billing_email=billing_email,
        )
        self._db.add(organization)
        self._db.flush()
        return organization
