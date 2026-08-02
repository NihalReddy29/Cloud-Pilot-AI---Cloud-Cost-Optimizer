"""Integration test: persist a minimal graph against live PostgreSQL."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from app.database.session import SessionLocal, engine
from app.models import (
    CloudMetric,
    CloudResource,
    Forecast,
    ModelName,
    ModelRegistry,
    ModelStatus,
    Organization,
    Recommendation,
    RecommendationCategory,
    ResourceType,
    User,
    UserRole,
)
from sqlalchemy import text
from sqlalchemy.exc import OperationalError


def _db_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.mark.skipif(not _db_available(), reason="PostgreSQL is not available")
def test_persist_core_entities() -> None:
    session = SessionLocal()
    try:
        org = Organization(name="Acme Cloud", slug="acme-cloud-test")
        session.add(org)
        session.flush()

        user = User(
            organization_id=org.id,
            email="owner@acme-test.example",
            hashed_password="not-a-real-hash",
            full_name="Acme Owner",
            role=UserRole.OWNER,
        )
        resource = CloudResource(
            organization_id=org.id,
            resource_type=ResourceType.EC2,
            resource_id="i-0abc123test",
            resource_name="web-1",
            region="us-east-1",
            monthly_cost_estimate=Decimal("120.5000"),
            tags={"env": "dev"},
        )
        model = ModelRegistry(
            name=ModelName.FORECASTING,
            version="v1-test",
            algorithm="xgboost",
            status=ModelStatus.ACTIVE,
            artifact_path="saved_models/forecasting/v1-test/model.joblib",
            metrics={"rmse": 12.5},
            created_by=None,
        )
        session.add_all([user, resource, model])
        session.flush()

        model.created_by = user.id
        metric = CloudMetric(
            organization_id=org.id,
            cloud_resource_id=resource.id,
            metric_name="daily_cost",
            metric_value=Decimal("4.250000"),
            unit="USD",
            recorded_at=datetime.now(UTC),
        )
        forecast = Forecast(
            organization_id=org.id,
            cloud_resource_id=resource.id,
            model_registry_id=model.id,
            forecast_date=date.today(),
            predicted_cost=Decimal("130.0000"),
            lower_bound=Decimal("110.0000"),
            upper_bound=Decimal("150.0000"),
        )
        recommendation = Recommendation(
            organization_id=org.id,
            cloud_resource_id=resource.id,
            model_registry_id=model.id,
            title="Downsize web-1",
            description="CPU utilization is consistently low.",
            category=RecommendationCategory.RIGHTSIZING,
            estimated_monthly_savings=Decimal("40.0000"),
            explanation={"shap": {"cpu": 0.42}},
        )
        session.add_all([metric, forecast, recommendation])
        session.commit()

        assert session.get(Organization, org.id) is not None
        assert session.get(User, user.id).organization_id == org.id
        assert session.get(Forecast, forecast.id).predicted_cost == Decimal("130.0000")
    finally:
        session.rollback()
        # Cleanup test rows (FK-safe order via org cascade for most tables).
        org_row = session.query(Organization).filter_by(slug="acme-cloud-test").one_or_none()
        if org_row is not None:
            # Model registry is not org-scoped; delete linked rows first.
            session.query(Forecast).filter_by(organization_id=org_row.id).delete()
            session.query(Recommendation).filter_by(organization_id=org_row.id).delete()
            session.query(ModelRegistry).filter_by(version="v1-test").delete()
            session.delete(org_row)
            session.commit()
        session.close()
