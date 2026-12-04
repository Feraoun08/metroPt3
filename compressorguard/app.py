"""CompressorGuard — local MetroPT-3 compressor monitoring with the trained Isolation Forest.

Run:  streamlit run app.py
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from compressorguard.config import INCIDENTS, RAW_DATA_PATH
from compressorguard.datasource import ReplayStream, SimulatorStream, check_columns, read_raw_csv
from compressorguard.inference import AnomalyDetector
from compressorguard.pipeline import WindowResult, analyze_raw
from compressorguard.ui import components as ui
from compressorguard.ui.hero import hero_html
from compressorguard.ui.theme import inject_theme

st.set_page_config(page_title="CompressorGuard", page_icon="🚄", layout="wide")


@st.cache_resource(show_spinner="Loading the trained model…")
def get_detector() -> AnomalyDetector:
    return AnomalyDetector.load()


@st.cache_data(show_spinner="Reading the raw MetroPT-3 dataset (first time only)…")
def load_disk_csv(path: str, mtime: float) -> pd.DataFrame:
    return read_raw_csv(path)


detector = get_detector()
spec = detector.spec
FROZEN_THR = spec.threshold

SOURCES = ["Simulator", "Replay MetroPT-3", "Upload CSV"]
FAULTS = ["Normal operation", "Leak-like degradation"]
SPEEDS = {"Slow": 1.6, "Normal": 0.9, "Fast": 0.35}
CUSTOM = "Custom date range"
INCIDENT_LABELS = [f'{i["label"]} · {i["split"]}' for i in INCIDENTS] + [CUSTOM]

ss = st.session_state
for k, v in {
    "status": "stopped", "stream": None, "hist": [], "raw_buf": [], "skipped": 0, "last_result": None,
    "error": None, "src": "Simulator", "fault": "Normal operation", "severity": 70, "speed": "Normal",
    "thr": FROZEN_THR, "incident": INCIDENT_LABELS[3], "h_before": 3, "h_after": 1,
}.items():
    ss.setdefault(k, v)


# ---------------------------------------------------------------- data + control logic
def _parse_upload(up) -> pd.DataFrame:
    key = (up.name, up.size)
    if ss.get("_upload_key") != key:
        up.seek(0)
        ss["_upload_df"], ss["_upload_key"] = read_raw_csv(up), key
    return ss["_upload_df"]


def _replay_frame() -> pd.DataFrame:
    if RAW_DATA_PATH.exists():
        return load_disk_csv(str(RAW_DATA_PATH), RAW_DATA_PATH.stat().st_mtime)
    up = ss.get("replay_file")
    if up is None:
        raise ValueError("Upload the raw MetroPT-3 CSV (or place it at data/MetroPT3(AirCompressor).csv) to replay real data.")
    return _parse_upload(up)


def build_stream():
    src = ss.src or "Simulator"
    if src == "Simulator":
        return SimulatorStream()
    if src == "Upload CSV":
        up = ss.get("upload_file")
        if up is None:
            raise ValueError("Upload a CSV with a 'timestamp' column and the 15 MetroPT-3 sensor columns.")
        df = _parse_upload(up)
        check_columns(df, spec)
        stream = ReplayStream(df, spec)
    else:
        df = _replay_frame()
        check_columns(df, spec)
        if ss.incident == CUSTOM:
            rng = ss.get("custom_range")
            if not rng or len(rng) != 2:
                raise ValueError("Pick a start and an end date for the custom range.")
            t0, t1 = pd.Timestamp(rng[0]), pd.Timestamp(rng[1]) + pd.Timedelta(days=1)
        else:
            inc = INCIDENTS[INCIDENT_LABELS.index(ss.incident)]
            t0 = pd.Timestamp(inc["start"]) - pd.Timedelta(hours=ss.h_before)
            t1 = pd.Timestamp(inc["end"]) + pd.Timedelta(hours=ss.h_after)
        df = df.loc[t0:t1]
        if df.empty:
            raise ValueError("No data in the selected period.")
        stream = ReplayStream(df, spec)
    if stream.total == 0:
        raise ValueError("The data contains no usable window.")
    return stream


def on_start():
    ss.error = None
    try:
        stream = build_stream()
    except Exception as exc:  # shown to the user, never crashes the app
        ss.error = str(exc)
        return
    ss.update(stream=stream, hist=[], raw_buf=[], skipped=0, last_result=None, status="running")


def on_pause():
    ss.status = "paused"


def on_resume():
    ss.status = "running"


def on_stop():
    ss.update(status="stopped", stream=None, hist=[], raw_buf=[], skipped=0, last_result=None)


def advance() -> None:
    """Pull the next 5-minute window from the source and push it through the model."""
    stream = ss.stream
    leak_on = ss.get("fault") == "Leak-like degradation"
    severity = ss.get("severity", 70) / 100 if leak_on else 0.0
    raw = stream.next_window(severity)
    if raw is None:
        ss.status = "finished"
        return
    for r in analyze_raw(detector, raw):
        if isinstance(r, WindowResult):
            ss.hist.append({"time": r.start, "score": r.score, "n_obs": r.n_obs, "drivers": r.drivers})
            ss.last_result = r
        else:
            ss.skipped += 1
    ss.raw_buf = (ss.raw_buf + [raw])[-24:]  # last 2 hours of raw readings for the charts


def find_episodes(h: pd.DataFrame, thr: float, k: int = 5) -> list[dict]:
    out, cur = [], None
    for t, s, drv in zip(h["time"], h["score"], h["drivers"]):
        if s >= thr:
            if cur is None:
                cur = {"start": t, "end": t, "windows": 1, "peak": s, "drivers": drv}
            else:
                cur["end"], cur["windows"] = t, cur["windows"] + 1
                if s > cur["peak"]:
                    cur["peak"], cur["drivers"] = s, drv
        elif cur is not None:
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out[::-1][:k]


# ---------------------------------------------------------------- page
inject_theme()
st.html(hero_html())

busy = ss.status in ("running", "paused")
PILL = {"running": ("Running", "ember"), "paused": ("Paused", ""), "stopped": ("Stopped", "line"), "finished": ("Finished", "dark")}

with st.container(key="deck"):
    label, kind = PILL[ss.status]
    st.html(f'<div class="row" style="display:flex;justify-content:space-between;align-items:center">'
            f'<h2 class="cg-h">Control deck</h2><span class="cg-tag {kind}">{label}</span></div>')

    c1, c2, c3 = st.columns([1.5, 1.5, 1])
    with c1:
        st.segmented_control("Data source", SOURCES, key="src", disabled=busy)
    src = ss.src or "Simulator"
    with c2:
        if src == "Simulator":
            st.segmented_control("Scenario", FAULTS, key="fault")
    with c3:
        st.segmented_control("Speed", list(SPEEDS), key="speed")

    if src == "Simulator" and ss.fault == "Leak-like degradation":
        st.slider("Leak severity (eases in gradually)", 10, 100, key="severity", format="%d%%")
        st.caption("Synthetic scenario: a pressure drain makes the compressor reload sooner and stay loaded longer. "
                   "For real incidents use Replay MetroPT-3.")
    elif src == "Simulator":
        st.caption("Simulated 10-second sensor readings following the compressor's load / offload / off cycle, "
                   "calibrated on the training data statistics.")
    elif src == "Replay MetroPT-3":
        if not RAW_DATA_PATH.exists():
            st.file_uploader("Raw MetroPT-3 CSV (not found at data/MetroPT3(AirCompressor).csv)", type="csv", key="replay_file", disabled=busy)
        r1, r2, r3 = st.columns([2.2, 1, 1])
        r1.selectbox("Period to replay", INCIDENT_LABELS, key="incident", disabled=busy)
        if ss.incident == CUSTOM:
            st.date_input("Date range", value=(pd.Timestamp("2020-07-15").date(), pd.Timestamp("2020-07-15").date()),
                          key="custom_range", disabled=busy)
        else:
            r2.number_input("Hours before", 0, 48, key="h_before", disabled=busy)
            r3.number_input("Hours after", 0, 48, key="h_after", disabled=busy)
    else:
        st.file_uploader("New observations (CSV: 'timestamp' + the 15 sensor columns, raw rows)", type="csv", key="upload_file", disabled=busy)
        st.caption("Rows are grouped into 5-minute windows and go through the same feature engineering as in training. "
                   "Windows with fewer than 25 observations are skipped.")

    b1, b2, _ = st.columns([1.2, 1, 3])
    with b1:
        if ss.status in ("stopped", "finished"):
            st.button("Start", key="btn_start", type="primary", on_click=on_start, width="stretch")
        elif ss.status == "running":
            st.button("Pause", key="btn_pause", type="primary", on_click=on_pause, width="stretch")
        else:
            st.button("Resume", key="btn_resume", type="primary", on_click=on_resume, width="stretch")
    with b2:
        st.button("Stop", key="btn_stop", on_click=on_stop, disabled=ss.status in ("stopped",), width="stretch")

    if ss.error:
        st.error(ss.error)

    with st.expander("Advanced · detection threshold"):
        st.number_input("Decision threshold (score ≥ threshold → flagged)", 0.30, 1.00, step=0.005, format="%.4f", key="thr")
        if abs(ss.thr - FROZEN_THR) > 1e-9:
            st.warning(f"Differs from the frozen validation threshold ({FROZEN_THR:.4f}).")
            st.button("Reset to frozen threshold", key="btn_thr_reset", on_click=lambda: ss.update(thr=FROZEN_THR))
        else:
            st.caption(f"Frozen validation threshold from the model evaluation: {FROZEN_THR:.4f}.")

st.html('<div style="height:8px"></div>')
tick = SPEEDS[ss.speed or "Normal"]


@st.fragment(run_every=tick if ss.status == "running" else None)
def live() -> None:
    if ss.status == "running":
        advance()
        if ss.status == "finished":
            st.rerun()
    thr = float(ss.thr)
    h = pd.DataFrame(ss.hist)
    n = len(h)
    stream = ss.stream

    if n:
        flagged = h["score"] >= thr
        n_flag = int(flagged.sum())
        last_score = float(h["score"].iloc[-1])
        streak = 0
        for f in flagged[::-1]:
            if not f:
                break
            streak += 1
        state = "alert" if last_score >= thr else "ok"
    else:
        n_flag, last_score, streak, state = 0, None, 0, "idle"

    if ss.status == "finished":
        st.info("The replay reached the end of the selected data. Press Start to run it again.")

    k1, k2, k3, k4 = st.columns([1.5, 1, 1, 1])
    k1.html(ui.status_card(state, last_score, thr, streak))
    k2.html(ui.stat_card("Anomaly score", "—" if last_score is None else f"{last_score:.3f}", f"threshold {thr:.3f}"))
    k3.html(ui.stat_card("Anomalies detected", str(n_flag), "no windows yet" if not n else f"{n_flag / n:.1%} of windows"))
    prog = "" if stream is None or stream.progress is None else f"{stream.progress:.0%} replayed · "
    k4.html(ui.stat_card("Windows processed", str(n), f"{prog}{ss.skipped} skipped", ember=False))

    last_row = ss.raw_buf[-1].iloc[-1] if ss.raw_buf else None
    left, right = st.columns([2, 1])
    with left:
        with st.container(key="card-score"):
            st.html('<div class="row" style="display:flex;justify-content:space-between;align-items:center">'
                    '<h3 class="cg-h" style="font-size:32px">Anomaly score over time</h3>'
                    '<span class="cg-cap">one point per 5-minute window · orange = flagged</span></div>')
            if n:
                st.altair_chart(ui.score_chart(h, thr, spec.window), width="stretch")
            else:
                st.caption("The score history appears here once the first window is processed.")
    right.html(ui.sensor_tiles(last_row))

    if ss.raw_buf:
        raw = pd.concat(ss.raw_buf)
        fl = h.tail(len(ss.raw_buf))
        starts = list(fl.loc[fl["score"] >= thr, "time"])
        a, b, c = st.columns(3)
        specs = [
            (a, "Reservoir pressure", "TP3 black · TP2 orange", [("TP3", ui.OBS), ("TP2", ui.EMBER)], "bar", False, False),
            (b, "Motor current", "A", [("Motor_current", ui.OBS)], "A", True, True),
            (c, "Oil temperature", "°C", [("Oil_temperature", ui.OBS)], "°C", False, False),
        ]
        for col, title, sub, cols, yt, step, zero in specs:
            with col:
                with st.container(key=f"card-sensor-{title.split()[0].lower()}"):
                    st.html(f'<div class="cg-chart-title"><b>{title}</b><span class="cg-cap">{sub}</span></div>')
                    st.altair_chart(ui.sensor_chart(raw, cols, starts, spec.window, yt, step, zero), width="stretch")
        st.caption("Last 2 hours of raw readings. Shaded bands mark windows flagged by the model.")

    e1, e2 = st.columns(2)
    e1.html(ui.episodes_html(find_episodes(h, thr) if n else []))
    with e2:
        with st.container(key="card-drivers"):
            st.html('<h3 class="cg-h" style="font-size:32px">What looks unusual</h3>'
                    '<p class="cg-lbl" style="margin:6px 0 4px">Features of the latest window that deviate most from normal training windows</p>')
            if ss.last_result is not None:
                st.altair_chart(ui.drivers_chart(detector.features, ss.last_result.z), width="stretch")
            else:
                st.caption("Appears after the first window.")


live()
st.html('<div style="height:8px"></div>')
st.html(ui.about_html(spec.metrics, FROZEN_THR))
