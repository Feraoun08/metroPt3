"""Paths and the preprocessing contract, all read from artifacts/metadata.json.

Nothing about features, window size or thresholds is hard-coded here: it all
comes from the metadata saved at the end of MetroPT3_Final_Modeling.ipynb.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ROOT / "artifacts"
DATA_DIR = ROOT / "data"
RAW_DATA_PATH = DATA_DIR / "MetroPT3(AirCompressor).csv"

MODEL_FILE = "isolation_forest.joblib"
SCALER_FILE = "unsupervised_scaler.joblib"
METADATA_FILE = "metadata.json"
TIMESTAMP_COL = "timestamp"

# Failure reports of the MetroPT-3 data description (Data_Description_Metro.pdf).
# "split" tells which part of the project's chronological split each one falls in.
INCIDENTS = [
    {"id": 1, "label": "Incident 1 · 18 Apr 2020 · air leak", "start": "2020-04-18 00:00", "end": "2020-04-18 23:59", "split": "training"},
    {"id": 2, "label": "Incident 2 · 29–30 May 2020 · air leak", "start": "2020-05-29 23:30", "end": "2020-05-30 06:00", "split": "training"},
    {"id": 3, "label": "Incident 3 · 5–7 Jun 2020 · air leak", "start": "2020-06-05 10:00", "end": "2020-06-07 14:30", "split": "validation"},
    {"id": 4, "label": "Incident 4 · 15 Jul 2020 · air leak", "start": "2020-07-15 14:30", "end": "2020-07-15 19:00", "split": "test"},
]


@dataclass(frozen=True)
class PipelineSpec:
    window: str
    min_observations: int
    continuous_cols: tuple[str, ...]
    continuous_stats: tuple[str, ...]
    digital_cols: tuple[str, ...]
    digital_stats: tuple[str, ...]
    feature_columns: tuple[str, ...]
    removed_features: tuple[str, ...]
    threshold: float
    split: dict
    metrics: dict  # {"Validation": {...}, "Test": {...}} for the Isolation Forest

    @property
    def raw_columns(self) -> tuple[str, ...]:
        return self.continuous_cols + self.digital_cols

    @property
    def window_seconds(self) -> int:
        import pandas as pd

        return int(pd.Timedelta(self.window).total_seconds())


def load_spec(artifacts_dir: Path = ARTIFACTS_DIR) -> PipelineSpec:
    meta = json.loads((artifacts_dir / METADATA_FILE).read_text(encoding="utf-8"))
    pre = meta["preprocessing"]
    iforest = meta["models"]["Isolation Forest"]
    metrics = {
        m["Split"]: m for m in meta.get("metrics", []) if m.get("Model") == "Isolation Forest"
    }
    return PipelineSpec(
        window=pre["window"],
        min_observations=int(pre["min_observations"]),
        continuous_cols=tuple(pre["continuous_cols"]),
        continuous_stats=tuple(pre["continuous_statistics"]),
        digital_cols=tuple(pre["digital_cols"]),
        digital_stats=tuple(pre["digital_statistics"]),
        feature_columns=tuple(pre["feature_columns"]),
        removed_features=tuple(pre.get("removed_features", [])),
        threshold=float(iforest["threshold"]),
        split=meta.get("split", {}),
        metrics=metrics,
    )
