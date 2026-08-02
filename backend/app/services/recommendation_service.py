"""
Recommendation service — Random Forest train / predict / persist recommendations.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.ml.recommendation.config import RecommendationConfig
from app.ml.recommendation.evaluator import explain_feature_importance, summarize_metrics
from app.ml.recommendation.labels import ACTION_TO_CATEGORY
from app.ml.recommendation.predictor import RecommendationPredictor
from app.ml.recommendation.registry import RecommendationRegistry
from app.ml.recommendation.trainer import train_recommendation_model
from app.models.enums import ModelName, RecommendationStatus
from app.models.organization import Organization
from app.models.recommendation import Recommendation
from app.services.model_registry_service import FAMILY_ALGORITHMS, ModelRegistryService

logger = get_logger(__name__)


class RecommendationService:
    """Application service for Random Forest optimization recommendations."""

    def __init__(
        self,
        db: Session | None = None,
        *,
        registry: RecommendationRegistry | None = None,
        model_registry: ModelRegistryService | None = None,
    ) -> None:
        self._db = db
        self._registry = registry or RecommendationRegistry()
        self._models = model_registry or ModelRegistryService(
            db=db,
            artifact_root=self._registry.root.parent,
        )

    def train(
        self,
        frame: pd.DataFrame | None = None,
        *,
        version: str | None = None,
        activate: bool = True,
        notes: str | None = None,
        config: RecommendationConfig | None = None,
        created_by: UUID | None = None,
        use_sample_if_empty: bool = True,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            if not use_sample_if_empty:
                raise ValueError("Training frame is required")
            frame = make_cost_dataframe(n_days=60, n_resources=4, seed=42)
            notes = notes or "Trained on synthetic sample panel with weak labels"

        cfg = config or RecommendationConfig()
        if version is not None:
            cfg = replace(cfg, version=version)
        elif config is None:
            cfg = replace(cfg, version=self._registry.next_version())

        result = train_recommendation_model(frame, config=cfg)
        self._models.ensure_writable(ModelName.RECOMMENDATION, cfg.version)
        path = self._registry.save(result, version=cfg.version, activate=activate, notes=notes)

        registered = self._models.register(
            name=ModelName.RECOMMENDATION,
            version=cfg.version,
            algorithm=FAMILY_ALGORITHMS[ModelName.RECOMMENDATION],
            artifact_path_str=str(path / "model.joblib"),
            metrics=result.metrics,
            metadata={
                "family": "recommendation",
                "framework": "sklearn",
                "classes": result.class_names,
            },
            notes=notes,
            activate=activate,
            created_by=created_by,
        )
        registry_id = registered.get("id")

        logger.info(
            "Recommendation model trained",
            extra={"version": cfg.version, "metrics": summarize_metrics(result.metrics)},
        )
        return {
            "version": cfg.version,
            "artifact_path": str(path),
            "metrics": result.metrics,
            "metrics_summary": summarize_metrics(result.metrics),
            "activated": activate,
            "model_registry_id": str(registry_id) if registry_id else None,
            "feature_importance": result.feature_importance,
            "feature_importance_explanation": explain_feature_importance(result.feature_importance),
            "evaluation": self.explain_evaluation(result.metrics),
            "classes": result.class_names,
        }

    def predict(
        self,
        frame: pd.DataFrame,
        *,
        version: str | None = None,
        store: bool = False,
        organization_id: UUID | None = None,
        min_confidence: float | None = None,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            raise ValueError("Prediction frame is required")
        predictor = RecommendationPredictor(version=version, registry=self._registry)
        records = predictor.predict_records(frame)
        floor = min_confidence if min_confidence is not None else predictor.confidence_floor
        surfaced = [r for r in records if float(r.get("confidence", 0)) >= floor]

        stored_ids: list[str] = []
        if store:
            if self._db is None:
                raise ValueError("Database session required to store recommendations")
            stored_ids = self.store_recommendations(
                surfaced,
                organization_id=organization_id,
                model_version=predictor.version,
            )

        return {
            "model_version": predictor.version,
            "n_scored": len(records),
            "n_surfaced": len(surfaced),
            "confidence_floor": floor,
            "predictions": records,
            "recommendations": surfaced,
            "stored_ids": stored_ids,
            "feature_importance": predictor.feature_importance,
            "feature_importance_explanation": explain_feature_importance(
                predictor.feature_importance
            ),
        }

    def store_recommendations(
        self,
        items: list[dict[str, Any]],
        *,
        organization_id: UUID | None = None,
        model_version: str | None = None,
    ) -> list[str]:
        if self._db is None:
            raise ValueError("Database session required")
        if not items:
            return []

        org_id = organization_id or self._resolve_org_id(items)
        if org_id is None:
            raise ValueError("organization_id is required to store recommendations")

        created: list[str] = []
        for item in items:
            action = str(item.get("action", "downsize"))
            category = ACTION_TO_CATEGORY.get(action)
            if category is None:
                continue
            monthly_cost = item.get("current_monthly_cost")
            savings = item.get("estimated_monthly_savings")
            confidence = item.get("confidence")
            row = Recommendation(
                organization_id=org_id,
                cloud_resource_id=None,
                model_registry_id=None,
                title=str(item.get("title") or action),
                description=str(item.get("description") or ""),
                category=category,
                status=RecommendationStatus.PENDING,
                current_monthly_cost=(
                    Decimal(str(round(float(monthly_cost), 4)))
                    if monthly_cost is not None
                    else None
                ),
                estimated_monthly_savings=(
                    Decimal(str(round(float(savings), 4))) if savings is not None else None
                ),
                confidence_score=(
                    Decimal(str(round(float(confidence), 4))) if confidence is not None else None
                ),
                explanation={
                    "source": "random_forest",
                    "model_version": model_version,
                    "action": action,
                    "probabilities": item.get("probabilities"),
                    "feature_importance_top": (
                        self._registry.read_feature_importance(model_version or "v1") or []
                    )[:5]
                    if model_version
                    else [],
                    "recorded_at": item.get("recorded_at"),
                    "resource_id": item.get("resource_id"),
                },
                action_payload={
                    "action": action,
                    "category": category.value,
                    "estimated_monthly_savings": savings,
                },
            )
            self._db.add(row)
            self._db.flush()
            created.append(str(row.id))

        logger.info("Stored recommendations", extra={"count": len(created)})
        return created

    def list_stored(
        self,
        *,
        organization_id: UUID | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        if self._db is None:
            raise ValueError("Database session required")
        stmt = select(Recommendation).order_by(Recommendation.created_at.desc()).limit(limit)
        if organization_id is not None:
            stmt = stmt.where(Recommendation.organization_id == organization_id)
        rows = list(self._db.scalars(stmt).all())
        return [
            {
                "id": str(r.id),
                "organization_id": str(r.organization_id),
                "title": r.title,
                "description": r.description,
                "category": r.category.value if hasattr(r.category, "value") else str(r.category),
                "status": r.status.value if hasattr(r.status, "value") else str(r.status),
                "current_monthly_cost": float(r.current_monthly_cost)
                if r.current_monthly_cost
                else None,
                "estimated_monthly_savings": (
                    float(r.estimated_monthly_savings) if r.estimated_monthly_savings else None
                ),
                "confidence_score": float(r.confidence_score) if r.confidence_score else None,
                "explanation": r.explanation,
                "action_payload": r.action_payload,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]

    def list_models(self) -> list[dict[str, Any]]:
        active = self._registry.get_active_version()
        items: list[dict[str, Any]] = []
        for version in self._registry.list_versions():
            meta = self._registry.read_metadata(version)
            metrics = self._registry.read_metrics(version)
            items.append(
                {
                    "version": version,
                    "active": version == active,
                    "metadata": meta,
                    "metrics": metrics,
                    "metrics_summary": summarize_metrics(metrics) if metrics else None,
                    "feature_importance": self._registry.read_feature_importance(version),
                }
            )
        return items

    def activate(self, version: str) -> dict[str, Any]:
        return self._models.activate(ModelName.RECOMMENDATION, version)

    def feature_importance_guide(self, version: str | None = None) -> dict[str, Any]:
        resolved = version or self._registry.get_active_version()
        rows: list[dict[str, Any]] = []
        if resolved:
            rows = self._registry.read_feature_importance(resolved)
        return {
            "active_version": resolved,
            "feature_importance": rows,
            "explanation": explain_feature_importance(rows),
        }

    def health(self) -> dict[str, Any]:
        active = self._registry.get_active_version()
        ready = (
            active is not None and (self._registry.version_dir(active) / "model.joblib").exists()
        )
        metrics = self._registry.read_metrics(active) if active else {}
        return {
            "status": "ok" if ready else "not_ready",
            "component": "ml_recommendation",
            "algorithm": "random_forest",
            "active_version": active,
            "versions": self._registry.list_versions(),
            "artifact_root": str(self._registry.root),
            "metrics_summary": summarize_metrics(metrics) if metrics else None,
            "classes": (self._registry.read_metadata(active) or {}).get("classes")
            if active
            else None,
        }

    @staticmethod
    def explain_evaluation(metrics: dict[str, Any]) -> dict[str, str]:
        return {
            "actions": (
                "Classes: downsize, upsize, reserved_instance, storage_optimization "
                "(mapped to rightsizing / reserved_instance / storage in the DB)."
            ),
            "split": "Temporal holdout by recorded_at (no shuffle).",
            "labels": (
                "Weak-supervision FinOps rules on cleaned rows (CPU, cost, storage, type) "
                "when labeled production data is unavailable."
            ),
            "accuracy": f"Accuracy={metrics.get('accuracy', 'n/a')} on holdout actions.",
            "macro_f1": (
                f"Macro-F1={metrics.get('macro_f1', 'n/a')} — balances rare actions "
                "(e.g. upsize vs downsize)."
            ),
            "savings": (
                f"Savings MAE={metrics.get('savings_mae', 'n/a')} USD/month, "
                f"RMSE={metrics.get('savings_rmse', 'n/a')}, "
                f"R²={metrics.get('savings_r2', 'n/a')} — RandomForestRegressor holdout."
            ),
            "probabilities": (
                "predict_proba returns per-action probabilities; confidence is max probability. "
                "Use confidence_floor to suppress low-certainty suggestions."
            ),
            "feature_importance": (
                "See GET /recommendations/feature-importance — Gini importance from the classifier."
            ),
        }

    def load_frame_from_records(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        frame = pd.DataFrame(records)
        if "recorded_at" in frame.columns:
            frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True)
        return frame

    def load_frame_from_csv(self, path: str | Path) -> pd.DataFrame:
        frame = pd.read_csv(path)
        if "recorded_at" in frame.columns:
            frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True)
        return frame

    def _resolve_org_id(self, items: list[dict[str, Any]]) -> UUID | None:
        if self._db is None:
            return None
        for item in items:
            raw = item.get("organization_id")
            if raw is None:
                continue
            try:
                return UUID(str(raw))
            except ValueError:
                org = self._db.scalar(
                    select(Organization).where(Organization.slug == str(raw)).limit(1)
                )
                if org is None:
                    org = self._db.scalar(select(Organization).limit(1))
                return org.id if org else None
        org = self._db.scalar(select(Organization).where(Organization.is_active.is_(True)).limit(1))
        return org.id if org else None
