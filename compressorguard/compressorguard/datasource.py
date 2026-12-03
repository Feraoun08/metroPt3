"""Data sources feeding the dashboard, one raw 5-minute window at a time."""
from __future__ import annotations

from typing import BinaryIO

import pandas as pd

from .config import TIMESTAMP_COL, PipelineSpec
from .simulator import CompressorSimulator


class SimulatorStream:
    kind = "simulator"
    total = None

    def __init__(self, seed: int | None = None):
        self.sim = CompressorSimulator(seed=seed)
        self.pos = 0

    def next_window(self, severity: float = 0.0):
        self.pos += 1
        return self.sim.next_window(severity)

    @property
    def progress(self) -> float | None:
        return None


class ReplayStream:
    """Replays real/uploaded rows window by window, in chronological order."""

    kind = "replay"

    def __init__(self, raw: pd.DataFrame, spec: PipelineSpec):
        from .features import prepare_raw

        df = prepare_raw(raw, spec)
        self.windows = [g for _, g in df.groupby(df.index.floor(spec.window))]
        self.pos = 0
        self.total = len(self.windows)

    def next_window(self, severity: float = 0.0):
        if self.pos >= self.total:
            return None
        w = self.windows[self.pos]
        self.pos += 1
        return w

    @property
    def progress(self) -> float:
        return self.pos / max(self.total, 1)


def read_raw_csv(source: str | BinaryIO) -> pd.DataFrame:
    """Read a MetroPT-3 style CSV (index column + timestamp + 15 sensors)."""
    df = pd.read_csv(source)
    df = df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")], errors="ignore")
    if TIMESTAMP_COL not in df.columns:
        raise ValueError("The CSV needs a 'timestamp' column.")
    df[TIMESTAMP_COL] = pd.to_datetime(df[TIMESTAMP_COL])
    return df.set_index(TIMESTAMP_COL).sort_index()


def check_columns(df: pd.DataFrame, spec: PipelineSpec) -> None:
    missing = [c for c in spec.raw_columns if c not in df.columns]
    if missing:
        raise ValueError("Missing sensor columns: " + ", ".join(missing))
