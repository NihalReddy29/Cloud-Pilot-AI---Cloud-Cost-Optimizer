"""
Versioned preprocessing artifact registry (Joblib).

Layout (never overwrite in place — bump the version):

    saved_models/preprocessing/
      v1/
        pipeline.joblib
        metadata.json
        metrics.json
      v2/
        ...

Only one version should be marked ``active`` in metadata for inference.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
from sklearn.pipeline import Pipeline

from app.core.config import settings
from app.core.logging import get_logger
from app.ml.preprocessing.config import PreprocessingConfig
from app.ml.preprocessing.pipeline import build_preprocessing_pipeline

logger = get_logger(__name__)

_VERSION_RE = re.compile(r"^v\d+$")


class PreprocessingRegistry:
    """Save / load / activate versioned preprocessing pipelines."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(settings.ML_ARTIFACT_ROOT) / "preprocessing"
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
        pipeline: Pipeline,
        *,
        version: str,
        config: PreprocessingConfig,
        metrics: dict[str, Any] | None = None,
        activate: bool = True,
        notes: str | None = None,
    ) -> Path:
        """Persist pipeline + metadata. Does not delete older versions."""
        target = self.version_dir(version)
        if target.exists() and (target / "pipeline.joblib").exists():
            raise FileExistsError(
                f"Preprocessing version {version} already exists at {target}. "
                "Bump the version instead of overwriting."
            )
        target.mkdir(parents=True, exist_ok=True)

        pipeline_path = target / "pipeline.joblib"
        metadata_path = target / "metadata.json"
        metrics_path = target / "metrics.json"

        joblib.dump(pipeline, pipeline_path)

        metadata = {
            "name": "preprocessing",
            "version": version,
            "status": "active" if activate else "archived",
            "created_at": datetime.now(UTC).isoformat(),
            "config": asdict(config),
            "artifact_path": str(pipeline_path),
            "notes": notes,
            "framework": {
                "joblib": joblib.__version__,
            },
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        metrics_path.write_text(json.dumps(metrics or {}, indent=2), encoding="utf-8")

        if activate:
            self.activate(version)
        else:
            # Ensure metadata status reflects non-active save.
            meta = self.read_metadata(version)
            meta["status"] = "archived"
            (target / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

        logger.info("Saved preprocessing pipeline", extra={"version": version, "path": str(target)})
        return target

    def load(self, version: str | None = None) -> Pipeline:
        """Load a specific version, or the active one when ``version`` is None."""
        resolved = version or self.get_active_version()
        if resolved is None:
            raise FileNotFoundError("No active preprocessing version found")
        path = self.version_dir(resolved) / "pipeline.joblib"
        if not path.exists():
            raise FileNotFoundError(f"Missing preprocessing artifact: {path}")
        pipeline: Pipeline = joblib.load(path)
        return pipeline

    def get_active_version(self) -> str | None:
        pointer = self.root / "ACTIVE"
        if pointer.exists():
            version = pointer.read_text(encoding="utf-8").strip()
            if version:
                return version
        # Fallback: latest version with status=active in metadata
        for version in reversed(self.list_versions()):
            meta = self.read_metadata(version)
            if meta.get("status") == "active":
                return version
        return None

    def activate(self, version: str) -> None:
        """Point inference at ``version`` and archive other metadata statuses."""
        if version not in self.list_versions():
            raise FileNotFoundError(f"Unknown preprocessing version: {version}")
        self._set_active(version)
        for candidate in self.list_versions():
            meta = self.read_metadata(candidate)
            meta["status"] = "active" if candidate == version else "archived"
            (self.version_dir(candidate) / "metadata.json").write_text(
                json.dumps(meta, indent=2),
                encoding="utf-8",
            )
        logger.info("Activated preprocessing version %s", version)

    def read_metadata(self, version: str) -> dict[str, Any]:
        path = self.version_dir(version) / "metadata.json"
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def fit_save_default(
        self,
        frame: Any,
        *,
        version: str = "v1",
        activate: bool = True,
        notes: str | None = None,
    ) -> Pipeline:
        """Fit a default pipeline on ``frame`` and save it versioned."""
        config = PreprocessingConfig(version=version)
        pipeline = build_preprocessing_pipeline(config)
        pipeline.fit(frame)
        metrics = {
            "n_rows": int(len(frame)),
            "n_columns_in": int(frame.shape[1]),
            "n_columns_out": int(pipeline.transform(frame.head(min(5, len(frame)))).shape[1])
            if len(frame)
            else 0,
        }
        self.save(
            pipeline,
            version=version,
            config=config,
            metrics=metrics,
            activate=activate,
            notes=notes,
        )
        return pipeline

    def _set_active(self, version: str) -> None:
        (self.root / "ACTIVE").write_text(version, encoding="utf-8")


def get_active_preprocessor() -> Pipeline:
    """Convenience loader for inference code."""
    return PreprocessingRegistry().load()
