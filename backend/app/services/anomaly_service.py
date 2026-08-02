"""
Anomaly detection service — Isolation Forest train / predict / store alerts.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml.anomaly.config import AnomalyConfig
from app.ml.anomaly.evaluator import explain_thresholds, summarize_metrics
from app.ml.anomaly.predictor import AnomalyPredictor
from app.ml.anomaly.registry import AnomalyRegistry
from app.ml.anomaly.trainer import train_anomaly_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.models.alert import Alert
from app.models.enums import AlertSeverity, AlertStatus, AlertType, ModelName
from app.models.organization import Organization
from app.services.model_registry_service import FAMILY_ALGORITHMS, ModelRegistryService

logger = get_logger(__name__)


class AnomalyService:
    """Application service for Isolation Forest anomaly detection."""

    def __init__(
        self,
        db: Session | None = None,
        *,
        registry: AnomalyRegistry | None = None,
        model_registry: ModelRegistryService | None = None,
    ) -> None:
        self._db = db
        self._registry = registry or AnomalyRegistry()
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
        config: AnomalyConfig | None = None,
        created_by: UUID | None = None,
        use_sample_if_empty: bool = True,
        contamination: float | None = None,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            if not use_sample_if_empty:
                raise ValueError("Training frame is required")
            frame = make_cost_dataframe(n_days=60, n_resources=3, seed=42)
            notes = notes or "Trained on synthetic sample panel"

        cfg = config or AnomalyConfig()
        if contamination is not None:
            cfg = replace(cfg, contamination=contamination)
        if version is not None:
            cfg = replace(cfg, version=version)
        elif config is None:
            cfg = replace(cfg, version=self._registry.next_version())

        result = train_anomaly_model(frame, config=cfg)
        self._models.ensure_writable(ModelName.ANOMALY, cfg.version)
        path = self._registry.save(result, version=cfg.version, activate=activate, notes=notes)

        registered = self._models.register(
            name=ModelName.ANOMALY,
            version=cfg.version,
            algorithm=FAMILY_ALGORITHMS[ModelName.ANOMALY],
            artifact_path_str=str(path / "model.joblib"),
            metrics=result.metrics,
            metadata={
                "family": "anomaly",
                "framework": "sklearn",
                "contamination": cfg.contamination,
                "score_threshold": result.score_threshold,
                "decision_offset": result.decision_offset,
            },
            notes=notes,
            activate=activate,
            created_by=created_by,
        )
        registry_id = registered.get("id")

        logger.info(
            "Anomaly model trained",
            extra={"version": cfg.version, "metrics": summarize_metrics(result.metrics)},
        )
        return {
            "version": cfg.version,
            "artifact_path": str(path),
            "metrics": result.metrics,
            "metrics_summary": summarize_metrics(result.metrics),
            "activated": activate,
            "model_registry_id": str(registry_id) if registry_id else None,
            "score_threshold": result.score_threshold,
            "decision_offset": result.decision_offset,
            "contamination": cfg.contamination,
            "thresholds": explain_thresholds(cfg.to_dict(), result.metrics),
            "evaluation": self.explain_evaluation(result.metrics),
        }

    def predict(
        self,
        frame: pd.DataFrame,
        *,
        version: str | None = None,
        store: bool = False,
        organization_id: UUID | None = None,
    ) -> dict[str, Any]:
        if frame is None or frame.empty:
            raise ValueError("Prediction frame is required")
        predictor = AnomalyPredictor(version=version, registry=self._registry)
        records = predictor.predict_records(frame)
        anomalies = [r for r in records if r.get("is_anomaly")]

        stored_ids: list[str] = []
        if store:
            if self._db is None:
                raise ValueError("Database session required to store anomalies")
            stored_ids = self.store_anomalies(
                anomalies,
                organization_id=organization_id,
                model_version=predictor.version,
            )

        return {
            "model_version": predictor.version,
            "n_scored": len(records),
            "n_anomalies": len(anomalies),
            "score_threshold": predictor.score_threshold,
            "decision_offset": predictor.decision_offset,
            "predictions": records,
            "anomalies": anomalies,
            "stored_alert_ids": stored_ids,
            "thresholds": explain_thresholds(
                {
                    "contamination": (self._registry.read_metadata(predictor.version) or {}).get(
                        "contamination", 0.05
                    )
                },
                {
                    "score_threshold": predictor.score_threshold,
                    "decision_offset": predictor.decision_offset,
                },
            ),
        }

    def store_anomalies(
        self,
        anomalies: list[dict[str, Any]],
        *,
        organization_id: UUID | None = None,
        model_version: str | None = None,
    ) -> list[str]:
        """Persist flagged anomalies as ``Alert`` rows (type=anomaly)."""
        if self._db is None:
            raise ValueError("Database session required")
        if not anomalies:
            return []

        org_id = organization_id or self._resolve_org_id(anomalies)
        if org_id is None:
            raise ValueError("organization_id is required to store anomalies")

        created: list[str] = []
        for item in anomalies:
            severity = self._parse_severity(item.get("severity"))
            cost = item.get("daily_cost")
            score = item.get("anomaly_score")
            resource = item.get("resource_id")
            resource_bit = f" on resource {resource}" if resource else ""
            threshold = item.get("score_threshold")
            if isinstance(score, (int, float)) and isinstance(threshold, (int, float)):
                message = (
                    f"Isolation Forest flagged unusual spend{resource_bit} "
                    f"(score={score:.3f}, threshold={threshold:.3f})."
                )
            else:
                message = f"Isolation Forest flagged unusual spend{resource_bit}."
            alert = Alert(
                organization_id=org_id,
                cloud_resource_id=None,
                alert_type=AlertType.ANOMALY,
                severity=severity,
                status=AlertStatus.OPEN,
                title="Cost anomaly detected",
                message=message,
                metric_value=Decimal(str(round(float(cost), 6))) if cost is not None else None,
                threshold_value=(
                    Decimal(str(round(float(threshold), 6))) if threshold is not None else None
                ),
                extra_metadata={
                    "source": "isolation_forest",
                    "model_version": model_version,
                    "anomaly_score": score,
                    "decision_score": item.get("decision_score"),
                    "recorded_at": item.get("recorded_at"),
                    "resource_id": resource,
                    "generated_at": datetime.now(UTC).isoformat(),
                },
            )
            self._db.add(alert)
            self._db.flush()
            created.append(str(alert.id))

        logger.info("Stored anomaly alerts", extra={"count": len(created)})
        return created

    def list_stored(
        self,
        *,
        organization_id: UUID | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        if self._db is None:
            raise ValueError("Database session required")
        stmt = (
            select(Alert)
            .where(Alert.alert_type == AlertType.ANOMALY)
            .order_by(Alert.created_at.desc())
            .limit(limit)
        )
        if organization_id is not None:
            stmt = stmt.where(Alert.organization_id == organization_id)
        rows = list(self._db.scalars(stmt).all())
        return [
            {
                "id": str(a.id),
                "organization_id": str(a.organization_id),
                "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
                "status": a.status.value if hasattr(a.status, "value") else str(a.status),
                "title": a.title,
                "message": a.message,
                "metric_value": float(a.metric_value) if a.metric_value is not None else None,
                "threshold_value": float(a.threshold_value)
                if a.threshold_value is not None
                else None,
                "metadata": a.extra_metadata,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in rows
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
                }
            )
        return items

    def activate(self, version: str) -> dict[str, Any]:
        return self._models.activate(ModelName.ANOMALY, version)

    def health(self) -> dict[str, Any]:
        active = self._registry.get_active_version()
        ready = (
            active is not None and (self._registry.version_dir(active) / "model.joblib").exists()
        )
        metrics = self._registry.read_metrics(active) if active else {}
        meta = self._registry.read_metadata(active) if active else {}
        return {
            "status": "ok" if ready else "not_ready",
            "component": "ml_anomaly",
            "algorithm": "isolation_forest",
            "active_version": active,
            "versions": self._registry.list_versions(),
            "artifact_root": str(self._registry.root),
            "contamination": meta.get("contamination"),
            "score_threshold": meta.get("score_threshold") or metrics.get("score_threshold"),
            "metrics_summary": summarize_metrics(metrics) if metrics else None,
        }

    def thresholds_guide(self) -> dict[str, Any]:
        active = self._registry.get_active_version()
        metrics = self._registry.read_metrics(active) if active else {}
        meta = self._registry.read_metadata(active) if active else {}
        cfg = {"contamination": meta.get("contamination", 0.05)}
        return {
            "active_version": active,
            "thresholds": explain_thresholds(cfg, metrics),
            "current": {
                "contamination": meta.get("contamination"),
                "score_threshold": metrics.get("score_threshold"),
                "decision_offset": metrics.get("decision_offset"),
            },
        }

    @staticmethod
    def explain_evaluation(metrics: dict[str, Any]) -> dict[str, str]:
        return {
            "split": (
                "Temporal holdout (last test_size by recorded_at). "
                "Synthetic cost spikes are injected only into the holdout for labels."
            ),
            "labels": (
                "Unsupervised model; evaluation uses injected spikes "
                f"(~{metrics.get('anomaly_rate_true', 'n/a')} true anomaly rate on holdout)."
            ),
            "precision": (
                f"Precision={metrics.get('precision', 'n/a')} — of flagged points, "
                "share that were injected spikes (lower ⇒ more false alarms)."
            ),
            "recall": (
                f"Recall={metrics.get('recall', 'n/a')} — of injected spikes, "
                "share caught by the model."
            ),
            "f1": f"F1={metrics.get('f1', 'n/a')} — harmonic mean of precision and recall.",
            "roc_auc": (
                f"ROC-AUC={metrics.get('roc_auc', 'n/a')} — ranking quality of anomaly_score "
                "vs injected labels."
            ),
            "thresholds": (
                f"contamination={metrics.get('contamination')}, "
                f"decision_offset={metrics.get('decision_offset')}, "
                f"score_threshold={metrics.get('score_threshold')} — "
                "see GET /anomalies/thresholds for tuning guidance."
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

    def _resolve_org_id(self, anomalies: list[dict[str, Any]]) -> UUID | None:
        if self._db is None:
            return None
        for item in anomalies:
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

    @staticmethod
    def _parse_severity(value: Any) -> AlertSeverity:
        if value is None:
            return AlertSeverity.MEDIUM
        try:
            return AlertSeverity(str(value))
        except ValueError:
            return AlertSeverity.MEDIUM
