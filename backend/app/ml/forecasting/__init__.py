"""XGBoost cost forecasting — train, evaluate, version, predict."""

from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.evaluator import evaluate_regression, summarize_metrics
from app.ml.forecasting.predictor import ForecastPredictor
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.forecasting.trainer import ForecastTrainResult, train_forecast_model

__all__ = [
    "ForecastTrainResult",
    "ForecastPredictor",
    "ForecastingConfig",
    "ForecastingRegistry",
    "evaluate_regression",
    "summarize_metrics",
    "train_forecast_model",
]
