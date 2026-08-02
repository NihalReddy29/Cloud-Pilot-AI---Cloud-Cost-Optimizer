"""Schema integrity tests for SQLAlchemy models."""

from __future__ import annotations

from app import models  # noqa: F401 — register metadata
from app.database.session import Base
from sqlalchemy import inspect

EXPECTED_TABLES = {
    "organizations",
    "users",
    "cloud_resources",
    "cloud_metrics",
    "forecasts",
    "recommendations",
    "alerts",
    "reports",
    "audit_logs",
    "model_registry",
    "refresh_tokens",
}


def test_all_domain_tables_registered() -> None:
    tables = set(Base.metadata.tables.keys())
    missing = EXPECTED_TABLES - tables
    assert not missing, f"Missing tables: {missing}"


def test_organization_has_expected_relationships() -> None:
    mapper = inspect(models.Organization)
    relationship_names = {rel.key for rel in mapper.relationships}
    assert {
        "users",
        "cloud_resources",
        "cloud_metrics",
        "forecasts",
        "recommendations",
        "alerts",
        "reports",
        "audit_logs",
    }.issubset(relationship_names)


def test_user_belongs_to_organization() -> None:
    mapper = inspect(models.User)
    org_rel = mapper.relationships["organization"]
    assert org_rel.direction.name == "MANYTOONE"


def test_model_registry_unique_name_version() -> None:
    table = Base.metadata.tables["model_registry"]
    constraint_names = {c.name for c in table.constraints if c.name}
    assert "uq_model_registry_name_version" in constraint_names
