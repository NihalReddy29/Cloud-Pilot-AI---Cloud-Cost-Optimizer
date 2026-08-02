"""
Explainability service — SHAP for forecasts and recommendations.

Generates local + global explanations, feature importance, PNG visualizations,
and persists artifacts under ``saved_models/explanations/``. Optionally embeds
payloads into Forecast.features_snapshot / Recommendation.explanation.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml.explainability.config import ExplainabilityConfig
from app.ml.explainability.shap_engine import explain_tree_model
from app.ml.explainability.store import ExplanationStore
from app.ml.forecasting.predictor import ForecastPredictor
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.preprocessing.pipeline import transform_model_matrix
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.ml.recommendation.predictor import RecommendationPredictor
from app.ml.recommendation.registry import RecommendationRegistry
from app.models.forecast import Forecast
from app.models.recommendation import Recommendation

logger = get_logger(__name__)


class ExplainabilityService:
    """Orchestrate SHAP explanations for CloudPilot tree models."""

    def __init__(
        self,
        db: Session | None = None,
        *,
        store: ExplanationStore | None = None,
        forecast_registry: ForecastingRegistry | None = None,
        recommendation_registry: RecommendationRegistry | None = None,
        config: ExplainabilityConfig | None = None,
    ) -> None:
        self._db = db
        self._store = store or ExplanationStore()
        self._forecast_registry = forecast_registry or ForecastingRegistry()
        self._rec_registry = recommendation_registry or RecommendationRegistry()
        self._config = config or ExplainabilityConfig()

    def explain_forecast(
        self,
        frame: pd.DataFrame | None = None,
        *,
        version: str | None = None,
        local_index: int | None = None,
        store: bool = True,
        forecast_id: UUID | None = None,
        use_sample_if_empty: bool = True,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            if not use_sample_if_empty:
                raise ValueError("Frame is required to explain forecasts")
            frame = make_cost_dataframe(n_days=21, n_resources=2, seed=7)

        predictor = ForecastPredictor(version=version, registry=self._forecast_registry)
        bundle = predictor._bundle
        model = bundle["model"]
        preprocessor = bundle["preprocessor"]
        feature_names: list[str] = list(bundle["feature_names"])

        X, _ = transform_model_matrix(
            preprocessor, frame, target_column="__forecast_keep_daily_cost__"
        )
        X = X.reindex(columns=feature_names, fill_value=0.0)
        y_hat = np.maximum(np.asarray(model.predict(X), dtype=float), 0.0)

        raw = explain_tree_model(
            model,
            X,
            config=self._config,
            task="regression",
        )
        idx = local_index if local_index is not None else self._config.default_local_index
        payload = {
            "model_type": "forecasting",
            "model_version": predictor.version,
            "algorithm": "xgboost_regressor",
            "created_at": datetime.now(UTC).isoformat(),
            "predictions": [
                {"index": i, "predicted_cost": float(y_hat[i])}
                for i in range(min(len(y_hat), raw["n_explained"]))
            ],
            **{k: v for k, v in raw.items() if k != "shap_matrix"},
            "shap_matrix": raw.get("shap_matrix"),
            "feature_importance": raw["global_feature_importance"],
            "feature_importance_source": "shap_mean_abs",
        }

        if store:
            payload = self._store.save(
                payload,
                local_index=idx,
                top_n=self._config.top_n_features,
                render=True,
            )
            if forecast_id is not None:
                self._embed_forecast(forecast_id, payload)
        else:
            payload.pop("shap_matrix", None)

        return self._public_payload(payload)

    def explain_recommendation(
        self,
        frame: pd.DataFrame | None = None,
        *,
        version: str | None = None,
        local_index: int | None = None,
        store: bool = True,
        recommendation_id: UUID | None = None,
        use_sample_if_empty: bool = True,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            if not use_sample_if_empty:
                raise ValueError("Frame is required to explain recommendations")
            frame = make_cost_dataframe(n_days=21, n_resources=2, seed=11)

        predictor = RecommendationPredictor(version=version, registry=self._rec_registry)
        bundle = predictor._bundle
        classifier = bundle["classifier"]
        preprocessor = bundle["preprocessor"]
        feature_names: list[str] = list(bundle["feature_names"])
        class_names = [str(c) for c in classifier.classes_]

        X, _ = transform_model_matrix(preprocessor, frame, target_column="__rec_keep_daily_cost__")
        X = X.reindex(columns=feature_names, fill_value=0.0)
        actions = classifier.predict(X)
        proba = classifier.predict_proba(X)

        raw = explain_tree_model(
            classifier,
            X,
            config=self._config,
            task="classification",
            predicted_labels=actions,
            class_names=class_names,
        )
        idx = local_index if local_index is not None else self._config.default_local_index
        n = raw["n_explained"]
        payload = {
            "model_type": "recommendation",
            "model_version": predictor.version,
            "algorithm": "random_forest_classifier",
            "created_at": datetime.now(UTC).isoformat(),
            "predictions": [
                {
                    "index": i,
                    "action": str(actions[i]),
                    "confidence": float(proba[i].max()),
                    "probabilities": {
                        class_names[j]: float(proba[i][j]) for j in range(len(class_names))
                    },
                }
                for i in range(min(len(actions), n))
            ],
            **{k: v for k, v in raw.items() if k != "shap_matrix"},
            "shap_matrix": raw.get("shap_matrix"),
            "feature_importance": raw["global_feature_importance"],
            "feature_importance_source": "shap_mean_abs",
            # Also expose RF Gini importance for comparison
            "model_gini_importance": list(bundle.get("feature_importance") or [])[
                : self._config.top_n_features
            ],
        }

        if store:
            payload = self._store.save(
                payload,
                local_index=idx,
                top_n=self._config.top_n_features,
                render=True,
            )
            if recommendation_id is not None:
                self._embed_recommendation(recommendation_id, payload)
        else:
            payload.pop("shap_matrix", None)

        return self._public_payload(payload)

    def get_explanation(self, explanation_id: str) -> dict[str, Any]:
        return self._public_payload(self._store.load(explanation_id))

    def list_explanations(
        self,
        *,
        model_type: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        return self._store.list_recent(limit=limit, model_type=model_type)

    def visualization_path(self, explanation_id: str, kind: str) -> Path:
        return self._store.visualization_path(explanation_id, kind)

    def feature_importance(
        self,
        model_type: str,
        *,
        version: str | None = None,
        frame: pd.DataFrame | None = None,
        store: bool = False,
    ) -> dict[str, Any]:
        """Return SHAP global feature importance for a model family."""
        if model_type == "forecasting":
            result = self.explain_forecast(
                frame, version=version, store=store, use_sample_if_empty=True
            )
        elif model_type == "recommendation":
            result = self.explain_recommendation(
                frame, version=version, store=store, use_sample_if_empty=True
            )
        else:
            raise ValueError("model_type must be 'forecasting' or 'recommendation'")
        return {
            "model_type": model_type,
            "model_version": result.get("model_version"),
            "feature_importance": result.get("feature_importance")
            or result.get("global_feature_importance"),
            "feature_importance_source": "shap_mean_abs",
            "explanation_id": result.get("id"),
            "how_to_read": (
                "importance = mean(|SHAP|) over explained rows. "
                "Higher ⇒ larger average absolute impact on the model output."
            ),
        }

    def health(self) -> dict[str, Any]:
        try:
            from app.ml.explainability.shap_engine import require_shap

            require_shap()
            shap_ok = True
            detail = None
        except ImportError as exc:
            shap_ok = False
            detail = str(exc)
        return {
            "status": "ok" if shap_ok else "error",
            "component": "ml_explainability",
            "shap_available": shap_ok,
            "detail": detail,
            "store_root": str(self._store.root),
        }

    def load_frame_from_records(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        frame = pd.DataFrame(records)
        if "recorded_at" in frame.columns:
            frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True)
        return frame

    def _embed_forecast(self, forecast_id: UUID, payload: dict[str, Any]) -> None:
        if self._db is None:
            return
        row = self._db.get(Forecast, forecast_id)
        if row is None:
            logger.warning("Forecast not found for SHAP embed", extra={"id": str(forecast_id)})
            return
        snapshot = dict(row.features_snapshot or {})
        snapshot["shap"] = {
            "explanation_id": payload.get("id"),
            "model_version": payload.get("model_version"),
            "global_feature_importance": payload.get("global_feature_importance")
            or payload.get("feature_importance"),
            "local": (payload.get("instances") or [None])[0],
            "visualizations": payload.get("visualizations"),
            "stored_at": payload.get("stored_at"),
        }
        row.features_snapshot = snapshot
        self._db.flush()

    def _embed_recommendation(self, recommendation_id: UUID, payload: dict[str, Any]) -> None:
        if self._db is None:
            return
        row = self._db.get(Recommendation, recommendation_id)
        if row is None:
            logger.warning(
                "Recommendation not found for SHAP embed",
                extra={"id": str(recommendation_id)},
            )
            return
        explanation = dict(row.explanation or {})
        explanation["shap"] = {
            "explanation_id": payload.get("id"),
            "model_version": payload.get("model_version"),
            "global_feature_importance": payload.get("global_feature_importance")
            or payload.get("feature_importance"),
            "local": (payload.get("instances") or [None])[0],
            "visualizations": payload.get("visualizations"),
            "stored_at": payload.get("stored_at"),
        }
        row.explanation = explanation
        self._db.flush()

    @staticmethod
    def _public_payload(payload: dict[str, Any]) -> dict[str, Any]:
        out = dict(payload)
        out.pop("shap_matrix", None)
        # Alias for API consumers
        if "feature_importance" not in out and "global_feature_importance" in out:
            out["feature_importance"] = out["global_feature_importance"]
        return out
