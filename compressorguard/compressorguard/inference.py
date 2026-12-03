"""Model loading and scoring.

score = -IsolationForest.score_samples(StandardScaler.transform(features))
A window is flagged when score >= threshold (higher = more anomalous).
"""
from __future__ import annotations

import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .config import ARTIFACTS_DIR, MODEL_FILE, SCALER_FILE, PipelineSpec, load_spec


class AnomalyDetector:
    def __init__(self, spec: PipelineSpec, model, scaler):
        self.spec = spec
        self.model = model
        self.scaler = scaler
        self.features = list(spec.feature_columns)
        self._validate()

    @classmethod
    def load(cls, artifacts_dir: Path = ARTIFACTS_DIR) -> "AnomalyDetector":
        spec = load_spec(artifacts_dir)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = joblib.load(artifacts_dir / MODEL_FILE)
            scaler = joblib.load(artifacts_dir / SCALER_FILE)
        return cls(spec, model, scaler)

    def _validate(self) -> None:
        n = len(self.features)
        if self.model.n_features_in_ != n or self.scaler.n_features_in_ != n:
            raise ValueError(
                f"Feature count mismatch: metadata={n}, scaler={self.scaler.n_features_in_}, "
                f"model={self.model.n_features_in_}"
            )
        names = getattr(self.scaler, "feature_names_in_", None)
        if names is not None and list(names) != self.features:
            raise ValueError("Scaler feature order differs from metadata feature_columns.")

    def standardize(self, features: pd.DataFrame) -> np.ndarray:
        return self.scaler.transform(features[self.features])

    def score(self, features: pd.DataFrame) -> np.ndarray:
        """Anomaly score, higher = more anomalous (same convention as the notebook)."""
        return -self.model.score_samples(self.standardize(features))

    @staticmethod
    def top_drivers(z_row: np.ndarray, names: list[str], k: int = 3) -> list[tuple[str, float]]:
        idx = np.argsort(-np.abs(z_row))[:k]
        return [(names[i], float(z_row[i])) for i in idx]
