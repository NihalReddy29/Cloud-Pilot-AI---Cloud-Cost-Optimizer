"""Random Forest recommendations — train, evaluate, version, predict."""

from app.ml.recommendation.config import RecommendationConfig
from app.ml.recommendation.evaluator import (
    assign_recommendation_labels,
    explain_feature_importance,
    feature_importance_table,
    summarize_metrics,
)
from app.ml.recommendation.predictor import RecommendationPredictor
from app.ml.recommendation.registry import RecommendationRegistry
from app.ml.recommendation.trainer import RecommendationTrainResult, train_recommendation_model

__all__ = [
    "RecommendationConfig",
    "RecommendationPredictor",
    "RecommendationRegistry",
    "RecommendationTrainResult",
    "assign_recommendation_labels",
    "explain_feature_importance",
    "feature_importance_table",
    "summarize_metrics",
    "train_recommendation_model",
]
