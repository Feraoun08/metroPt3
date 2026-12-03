"""Raw observations -> engineered features -> anomaly score.

This is the single path every data source (simulator, replay, upload) goes
through, so the model always sees data produced exactly as during training.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .features import aggregate_windows
from .inference import AnomalyDetector


@dataclass
class WindowResult:
    start: pd.Timestamp
    n_obs: int
    score: float
    z: np.ndarray
    drivers: list[tuple[str, float]]
    features: pd.Series = field(repr=False)


@dataclass
class SkippedWindow:
    start: pd.Timestamp
    n_obs: int
    reason: str


def analyze_raw(detector: AnomalyDetector, raw: pd.DataFrame, k_drivers: int = 3):
    """Process raw rows (normally exactly one 5-minute window) and return results."""
    table = aggregate_windows(raw, detector.spec)
    out: list[WindowResult | SkippedWindow] = []
    for start, reason in table.skipped.items():
        out.append(SkippedWindow(start, int(table.n_observations.get(start, 0)), reason))
    if len(table.features):
        z = detector.standardize(table.features)
        scores = -detector.model.score_samples(z)
        for i, (start, row) in enumerate(table.features.iterrows()):
            out.append(
                WindowResult(
                    start=start,
                    n_obs=int(table.n_observations[start]),
                    score=float(scores[i]),
                    z=z[i],
                    drivers=detector.top_drivers(z[i], detector.features, k_drivers),
                    features=row,
                )
            )
    out.sort(key=lambda r: r.start)
    return out
