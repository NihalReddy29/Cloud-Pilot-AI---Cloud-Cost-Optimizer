"""
Versioned forecasting model registry (Joblib).

Layout:

    saved_models/forecasting/
      ACTIVE
      v1/
        model.joblib      # bundle: model, preprocessor, residuals, features
        metrics.json
        metadata.json
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib

from app.core.config import settings
from app.core.logging import get_logger
from app.ml.forecasting.trainer import ForecastTrainResult

logger = get_logger(__name__)

_VERSION_RE = re.compile(r"^v\d+$")


class ForecastingRegistry:
    """Save / load / activate versioned XGBoost forecast bundles."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(settings.ML_ARTIFACT_ROOT) / "forecasting"
        self.root.mkdir(parents=True, exist_ok=True)

    def version_dir(self, version: str) -> Path:
        if not _VERSION_RE.match(version):
            raise ValueError("version must look like v1, v2, …")
        return self.root / version

    def list_versions(self) -> list[str]:
        versions = [p.name for p in self.root.iterdir() if p.is_dir() and _VERSION_RE.match(p.name)]
        return sorted(versions, key=lambda v: int(v[1:]))

    def save(
        self,
        result: ForecastTrainResult,
        *,
        version: str | None = None,
        activate: bool = True,
        notes: str | None = None,
    ) -> Path:
        version = version or result.config.version
        target = self.version_dir(version)
        if target.exists() and (target / "model.joblib").exists():
            raise FileExistsError(
                f"Forecasting version {version} already exists at {target}. Bump the version."
            )
        target.mkdir(parents=True, exist_ok=True)

        bundle = {
            "model": result.model,
            "preprocessor": result.preprocessor,
            "feature_names": result.feature_names,
            "residual_mean": result.residual_mean,
            "residual_std": result.residual_std,
            "config": result.config.to_dict(),
            "confidence_levels": list(result.config.confidence_levels),
        }
        joblib.dump(bundle, target / "model.joblib")

        metadata = {
            "name": "forecasting",
            "version": version,
            "algorithm": "xgboost_regressor",
            "status": "active" if activate else "archived",
            "created_at": datetime.now(UTC).isoformat(),
            "artifact_path": str(target / "model.joblib"),
            "notes": notes,
            "feature_count": len(result.feature_names),
        }
        (target / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        (target / "metrics.json").write_text(json.dumps(result.metrics, indent=2), encoding="utf-8")

        if activate:
            self.activate(version)
        logger.info("Saved forecasting model", extra={"version": version, "path": str(target)})
        return target

    def load(self, version: str | None = None) -> dict[str, Any]:
        resolved = version or self.get_active_version()
        if resolved is None:
            raise FileNotFoundError("No active forecasting model found. Train one first.")
        path = self.version_dir(resolved) / "model.joblib"
        if not path.exists():
            raise FileNotFoundError(f"Missing forecasting artifact: {path}")
        bundle: dict[str, Any] = joblib.load(path)
        bundle["version"] = resolved
        return bundle

    def get_active_version(self) -> str | None:
        pointer = self.root / "ACTIVE"
        if pointer.exists():
            version = pointer.read_text(encoding="utf-8").strip()
            if version:
                return version
        for version in reversed(self.list_versions()):
            meta = self.read_metadata(version)
            if meta.get("status") == "active":
                return version
        return None

    def activate(self, version: str) -> None:
        if (
            version not in self.list_versions()
            and not (self.version_dir(version) / "model.joblib").exists()
        ):
            # Allow activate right after mkdir during save
            if not self.version_dir(version).exists():
                raise FileNotFoundError(f"Unknown forecasting version: {version}")
        (self.root / "ACTIVE").write_text(version, encoding="utf-8")
        for candidate in self.list_versions():
            meta_path = self.version_dir(candidate) / "metadata.json"
            if not meta_path.exists():
                continue
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "active" if candidate == version else "archived"
            if candidate == version:
                meta["activated_at"] = datetime.now(UTC).isoformat()
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        logger.info("Activated forecasting version %s", version)

    def read_metadata(self, version: str) -> dict[str, Any]:
        path = self.version_dir(version) / "metadata.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def read_metrics(self, version: str) -> dict[str, Any]:
        path = self.version_dir(version) / "metrics.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def next_version(self) -> str:
        versions = self.list_versions()
        if not versions:
            return "v1"
        latest = max(int(v[1:]) for v in versions)
        return f"v{latest + 1}"
