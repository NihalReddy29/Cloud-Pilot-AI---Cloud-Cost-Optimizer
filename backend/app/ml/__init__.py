"""Machine learning package — preprocessing, training, inference, SHAP."""

from app.ml.anomaly import (
    AnomalyConfig,
    AnomalyPredictor,
    AnomalyRegistry,
    train_anomaly_model,
)
from app.ml.explainability import ExplainabilityConfig, ExplanationStore, explain_tree_model
from app.ml.forecasting import (
    ForecastingConfig,
    ForecastingRegistry,
    ForecastPredictor,
    train_forecast_model,
)
from app.ml.preprocessing import (
    PreprocessingConfig,
    PreprocessingRegistry,
    build_preprocessing_pipeline,
    get_active_preprocessor,
    transform_model_matrix,
)
from app.ml.recommendation import (
    RecommendationConfig,
    RecommendationPredictor,
    RecommendationRegistry,
    train_recommendation_model,
)

__all__ = [
    "AnomalyConfig",
    "AnomalyPredictor",
    "AnomalyRegistry",
    "ExplainabilityConfig",
    "ExplanationStore",
    "ForecastPredictor",
    "ForecastingConfig",
    "ForecastingRegistry",
    "PreprocessingConfig",
    "PreprocessingRegistry",
    "RecommendationConfig",
    "RecommendationPredictor",
    "RecommendationRegistry",
    "build_preprocessing_pipeline",
    "explain_tree_model",
    "get_active_preprocessor",
    "train_anomaly_model",
    "train_forecast_model",
    "train_recommendation_model",
    "transform_model_matrix",
]
