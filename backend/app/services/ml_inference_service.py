"""ML inference job — forecasts, anomalies, and RF recommendations when models are active."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.models.enums import RecommendationCategory, RecommendationStatus
from app.models.forecast import Forecast
from app.models.organization import Organization
from app.models.recommendation import Recommendation
from app.services.anomaly_service import AnomalyService
from app.services.forecast_service import ForecastService
from app.services.recommendation_service import RecommendationService

logger = get_logger(__name__)


class MLInferenceService:
    """
    Run forecasting / anomaly / recommendation inference for the hourly pipeline.
    """

    def __init__(self, db: Session) -> None:
        self._db = db
        self._forecasts = ForecastService(db=db)
        self._anomalies = AnomalyService(db=db)
        self._recommendations = RecommendationService(db=db)

    def run(self, organization_id: UUID | None = None) -> dict[str, Any]:
        orgs = self._organizations(organization_id)
        forecasts_created = 0
        recommendations_created = 0
        anomalies_stored = 0
        used_xgboost = False
        used_iforest = False
        used_rf = False

        forecast_health = self._forecasts.health()
        anomaly_health = self._anomalies.health()
        rec_health = self._recommendations.health()
        forecast_ready = forecast_health.get("status") == "ok"
        anomaly_ready = anomaly_health.get("status") == "ok"
        rec_ready = rec_health.get("status") == "ok"

        for org in orgs:
            frame = make_cost_dataframe(n_days=14, n_resources=1, seed=hash(str(org.id)) % 10_000)
            frame["organization_id"] = str(org.id)

            if forecast_ready:
                used_xgboost = True
                try:
                    result = self._forecasts.predict(frame)
                    pred = result["predictions"][-1] if result["predictions"] else None
                except Exception as exc:  # noqa: BLE001
                    logger.warning("XGBoost predict failed; using stub", extra={"error": str(exc)})
                    pred = None
                if pred is not None:
                    self._db.add(
                        Forecast(
                            organization_id=org.id,
                            cloud_resource_id=None,
                            model_registry_id=None,
                            forecast_date=date.today(),
                            horizon_days=1,
                            predicted_cost=Decimal(str(round(float(pred["predicted_cost"]), 4))),
                            lower_bound=Decimal(
                                str(round(float(pred.get("lower_95", pred["predicted_cost"])), 4))
                            ),
                            upper_bound=Decimal(
                                str(round(float(pred.get("upper_95", pred["predicted_cost"])), 4))
                            ),
                            currency="USD",
                            features_snapshot={
                                "source": "xgboost_forecast",
                                "model_version": result["model_version"],
                                "confidence_score": pred.get("confidence_score"),
                                "generated_at": datetime.now(UTC).isoformat(),
                            },
                        )
                    )
                    forecasts_created += 1
                else:
                    forecasts_created += self._add_stub_forecast(org.id)
            else:
                forecasts_created += self._add_stub_forecast(org.id)

            if anomaly_ready:
                used_iforest = True
                try:
                    scored = self._anomalies.predict(
                        frame,
                        store=True,
                        organization_id=org.id,
                    )
                    anomalies_stored += len(scored.get("stored_alert_ids") or [])
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Isolation Forest predict failed", extra={"error": str(exc)})

            if rec_ready:
                used_rf = True
                try:
                    recs = self._recommendations.predict(
                        frame,
                        store=True,
                        organization_id=org.id,
                    )
                    recommendations_created += len(recs.get("stored_ids") or [])
                except Exception as exc:  # noqa: BLE001
                    logger.warning("RF recommendation predict failed", extra={"error": str(exc)})
                    recommendations_created += self._add_stub_recommendation(org.id)
            else:
                recommendations_created += self._add_stub_recommendation(org.id)

        self._db.flush()
        logger.info(
            "ML inference complete",
            extra={
                "organizations": len(orgs),
                "forecasts": forecasts_created,
                "recommendations": recommendations_created,
                "anomalies": anomalies_stored,
                "xgboost": used_xgboost,
                "isolation_forest": used_iforest,
                "random_forest": used_rf,
            },
        )
        return {
            "organizations": len(orgs),
            "forecasts_created": forecasts_created,
            "recommendations_created": recommendations_created,
            "anomalies_stored": anomalies_stored,
            "xgboost_active": used_xgboost,
            "isolation_forest_active": used_iforest,
            "random_forest_active": used_rf,
            "active_forecast_model": forecast_health.get("active_version"),
            "active_anomaly_model": anomaly_health.get("active_version"),
            "active_recommendation_model": rec_health.get("active_version"),
        }

    def _add_stub_forecast(self, organization_id: UUID) -> int:
        self._db.add(
            Forecast(
                organization_id=organization_id,
                cloud_resource_id=None,
                model_registry_id=None,
                forecast_date=date.today(),
                horizon_days=30,
                predicted_cost=Decimal("1250.0000"),
                lower_bound=Decimal("1100.0000"),
                upper_bound=Decimal("1400.0000"),
                currency="USD",
                features_snapshot={
                    "source": "ml_stub",
                    "reason": "no_active_forecast_model",
                    "generated_at": datetime.now(UTC).isoformat(),
                },
            )
        )
        return 1

    def _add_stub_recommendation(self, organization_id: UUID) -> int:
        self._db.add(
            Recommendation(
                organization_id=organization_id,
                cloud_resource_id=None,
                model_registry_id=None,
                title="Review underutilized compute",
                description="Stub recommendation from hourly ML job.",
                category=RecommendationCategory.RIGHTSIZING,
                status=RecommendationStatus.PENDING,
                current_monthly_cost=Decimal("400.0000"),
                estimated_monthly_savings=Decimal("120.0000"),
                confidence_score=Decimal("0.7500"),
                explanation={"source": "ml_stub", "shap": {"cpu": 0.4}},
                action_payload={"action": "downsize", "source": "ml_stub"},
            )
        )
        return 1

    def _organizations(self, organization_id: UUID | None) -> list[Organization]:
        stmt = select(Organization).where(Organization.is_active.is_(True))
        if organization_id is not None:
            stmt = stmt.where(Organization.id == organization_id)
        return list(self._db.scalars(stmt).all())
