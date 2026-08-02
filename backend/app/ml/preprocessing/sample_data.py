"""Synthetic FinOps dataset generator for preprocessing / ML tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def make_cost_dataframe(
    *,
    n_days: int = 60,
    n_resources: int = 3,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Build a realistic-ish daily cost panel with missing values and outliers.
    """
    rng = np.random.default_rng(seed)
    rows: list[dict] = []
    start = pd.Timestamp("2024-01-01", tz="UTC")
    resource_types = ["ec2", "rds", "s3"]
    regions = ["us-east-1", "eu-west-1", "ap-south-1"]

    for r_idx in range(n_resources):
        base = 40 + r_idx * 25
        rtype = resource_types[r_idx % len(resource_types)]
        region = regions[r_idx % len(regions)]
        for day in range(n_days):
            ts = start + pd.Timedelta(days=day)
            weekday = ts.dayofweek
            seasonal = 8 if weekday < 5 else -5
            noise = float(rng.normal(0, 3))
            cost = max(0.0, base + seasonal + noise)
            cpu = None if rtype == "s3" else float(np.clip(rng.normal(35, 12), 1, 95))

            # Inject missingness + outliers
            if day % 17 == 0:
                cost = np.nan
            if day == 25:
                cost = base * 8  # spike outlier
            if day % 11 == 0 and cpu is not None:
                cpu = np.nan

            rows.append(
                {
                    "organization_id": "org-demo",
                    "resource_id": f"res-{r_idx}",
                    "recorded_at": ts.isoformat(),
                    "daily_cost": cost,
                    "cpu_utilization": cpu,
                    "resource_type": rtype,
                    "region": region,
                    "instance_family": "m5"
                    if rtype == "ec2"
                    else ("db.r5" if rtype == "rds" else None),
                    "network_in_gb": float(rng.uniform(1, 20)),
                    "network_out_gb": float(rng.uniform(1, 15)),
                    "storage_gb": float(100 + r_idx * 50),
                }
            )
    return pd.DataFrame(rows)


def write_sample_dataset(path: Path | None = None) -> Path:
    """Write CSV under datasets/processed for local experiments."""
    # __file__ = backend/app/ml/preprocessing/sample_data.py
    # parents[0]=preprocessing, [1]=ml, [2]=app, [3]=backend, [4]=repo
    repo_root = Path(__file__).resolve().parents[4]
    target = path or (repo_root / "datasets" / "processed" / "cost_features_sample.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    frame = make_cost_dataframe()
    frame.to_csv(target, index=False)
    return target


if __name__ == "__main__":
    out = write_sample_dataset()
    print(f"Wrote {out}")
