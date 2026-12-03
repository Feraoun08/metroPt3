"""Window feature engineering — a faithful port of the training notebook.

Raw 1 Hz-ish rows are grouped with ``DatetimeIndex.floor(window)``; each window
yields mean/std/min/max for the continuous sensors, mean/min/max for the digital
signals and the number of state changes of every digital signal. Windows with
fewer than ``min_observations`` rows are dropped, and the columns are finally
selected in the exact order stored in ``feature_columns``.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import TIMESTAMP_COL, PipelineSpec


@dataclass
class WindowTable:
    features: pd.DataFrame      # valid windows, columns == spec.feature_columns
    n_observations: pd.Series   # every window seen (valid or not), by window start
    skipped: pd.Series          # window start -> reason, for rejected windows


def prepare_raw(raw: pd.DataFrame, spec: PipelineSpec) -> pd.DataFrame:
    """Index by timestamp, keep the 15 sensors, coerce to numbers, sort."""
    df = raw.copy()
    df = df.drop(columns=["Unnamed: 0"], errors="ignore")
    if TIMESTAMP_COL in df.columns:
        df[TIMESTAMP_COL] = pd.to_datetime(df[TIMESTAMP_COL])
        df = df.set_index(TIMESTAMP_COL)
    if not isinstance(df.index, pd.DatetimeIndex):
        raise ValueError("Raw data needs a 'timestamp' column or a DatetimeIndex.")
    missing = [c for c in spec.raw_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Missing sensor columns: {', '.join(missing)}")
    df = df[list(spec.raw_columns)].apply(pd.to_numeric, errors="coerce")
    return df.sort_index()


def aggregate_windows(raw: pd.DataFrame, spec: PipelineSpec) -> WindowTable:
    work = prepare_raw(raw, spec)
    if work.empty:
        empty = pd.DataFrame(columns=list(spec.feature_columns))
        return WindowTable(empty, pd.Series(dtype=int), pd.Series(dtype=object))

    window_id = work.index.floor(spec.window)

    cont = work[list(spec.continuous_cols)].groupby(window_id).agg(list(spec.continuous_stats))
    cont.columns = [f"{c}_{s}" for c, s in cont.columns]

    dig = work[list(spec.digital_cols)].groupby(window_id).agg(list(spec.digital_stats))
    dig.columns = [f"{c}_{s}" for c, s in dig.columns]

    transitions = (
        work[list(spec.digital_cols)].groupby(window_id).diff().abs().fillna(0).groupby(window_id).sum()
    )
    transitions.columns = [f"{c}_transitions" for c in transitions.columns]

    all_feats = pd.concat([cont, dig, transitions], axis=1)
    counts = pd.Series(window_id).value_counts().sort_index()
    counts.index.name = "window_start"
    all_feats.index.name = "window_start"

    skipped = pd.Series(dtype=object)
    too_short = counts[counts < spec.min_observations]
    if len(too_short):
        skipped = too_short.map(lambda n: f"only {n} observations (< {spec.min_observations})")
    valid = all_feats.loc[counts >= spec.min_observations]

    # Exact training column set and order (drops the 3 constant/duplicate columns).
    valid = valid[list(spec.feature_columns)]
    incomplete = valid.index[valid.isna().any(axis=1)]
    if len(incomplete):
        skipped = pd.concat([skipped, pd.Series("sensor values missing", index=incomplete)])
        valid = valid.drop(index=incomplete)
    return WindowTable(valid, counts, skipped)
