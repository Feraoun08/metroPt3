"""Dashboard building blocks: HTML cards and Altair charts in the Caldera palette."""
from __future__ import annotations

import html

import altair as alt
import numpy as np
import pandas as pd

EMBER, OBS, PUMICE, LIME, VIOLET = "#fc5000", "#070607", "#e2e2df", "#f7f6f2", "#524ae9"
FONT = "DM Sans"


def pretty(name: str) -> str:
    return name.replace("_", " ").replace("eletric", "electric")


# ------------------------------------------------------------------ cards
def status_card(state: str, score: float | None, thr: float, n_flagged_streak: int = 0) -> str:
    if state == "idle":
        return ('<div class="cg-card"><div class="row"><span class="cg-tag line">Ready</span></div>'
                '<h3 class="cg-big">Waiting for data</h3>'
                '<p class="cg-p" style="margin-top:14px">Choose a data source above and press <b>Start</b>. '
                'Each 5-minute window of sensor data is scored as it arrives.</p></div>')
    if state == "alert":
        streak = f" · {n_flagged_streak} windows in a row" if n_flagged_streak > 1 else ""
        return (f'<div class="cg-card dark"><div class="row"><span class="cg-tag ember">Potential abnormal condition</span></div>'
                f'<h3 class="cg-big">Investigate</h3>'
                f'<p class="cg-p" style="margin-top:14px">Score {score:.3f} is at or above the {thr:.3f} threshold{streak}. '
                f'This is a statistical flag of unusual behavior, not a confirmed failure or air leak.</p></div>')
    return (f'<div class="cg-card"><div class="row"><span class="cg-tag">Normal-like</span></div>'
            f'<h3 class="cg-big">Operating as expected</h3>'
            f'<p class="cg-p" style="margin-top:14px">Score {score:.3f} is below the {thr:.3f} threshold: '
            f'the latest window resembles normal training behavior.</p></div>')


def stat_card(label: str, value: str, sub: str = "", ember: bool = True) -> str:
    return (f'<div class="cg-card{" ember" if ember else ""}"><div class="cg-lbl">{html.escape(label)}</div>'
            f'<div class="cg-num" style="margin:10px 0 6px">{html.escape(value)}</div>'
            f'<div class="cg-lbl" style="opacity:.85">{html.escape(sub)}</div></div>')


def compressor_state(last: pd.Series | None) -> tuple[str, str]:
    """Human label for the APU state, from the motor current / COMP signal (see data description)."""
    if last is None:
        return "—", "line"
    motor, comp = float(last["Motor_current"]), float(last["COMP"])
    if motor > 8.0:
        return "Starting", "ember"
    if comp < 0.5 and motor > 5.0:
        return "Running under load", "ember"
    if motor > 2.5:
        return "Running offloaded", ""
    return "Stopped / idle", "line"


def sensor_tiles(last: pd.Series | None) -> str:
    label, kind = compressor_state(last)
    tiles = [("TP2", "bar", "TP2", 2), ("TP3", "bar", "TP3", 2), ("H1", "bar", "H1", 2),
             ("DV pressure", "bar", "DV_pressure", 2), ("Reservoirs", "bar", "Reservoirs", 2),
             ("Oil temperature", "°C", "Oil_temperature", 1), ("Motor current", "A", "Motor_current", 2)]
    cells = ""
    for name, unit, col, nd in tiles:
        v = "—" if last is None else f"{float(last[col]):.{nd}f}"
        cells += f'<div class="cg-tile"><div class="cg-lbl">{name}</div><div class="v">{v}<span class="u">{unit}</span></div></div>'
    cells += (f'<div class="cg-tile"><div class="cg-lbl">Compressor</div>'
              f'<div style="margin-top:8px"><span class="cg-tag {kind}">{label}</span></div></div>')
    return (f'<div class="cg-card"><div class="row"><h3 class="cg-h" style="font-size:32px">Live readings</h3>'
            f'<span class="cg-cap">latest observation</span></div><div class="cg-tiles">{cells}</div></div>')


def episodes_html(episodes: list[dict]) -> str:
    if not episodes:
        body = '<p class="cg-p">No abnormal window so far. Switch the simulator to <b>Leak-like degradation</b> to see one.</p>'
    else:
        body = ""
        for e in episodes:
            drivers = ", ".join(f"{pretty(n)} {'↑' if z > 0 else '↓'}" for n, z in e["drivers"])
            span = e["start"].strftime("%d %b %H:%M") + (" → " + e["end"].strftime("%H:%M") if e["windows"] > 1 else "")
            body += (f'<div class="cg-ep"><span class="cg-tag ember">peak {e["peak"]:.3f}</span>'
                     f'<div><div class="t">{span} · {e["windows"]} window{"s" if e["windows"] > 1 else ""}</div>'
                     f'<div class="d">Most unusual: {html.escape(drivers)}</div></div></div>')
    return (f'<div class="cg-card"><div class="row"><h3 class="cg-h" style="font-size:32px">Recent abnormal windows</h3></div>{body}</div>')


def about_html(metrics: dict, thr_frozen: float) -> str:
    def m(split, key, fmt):
        v = metrics.get(split, {}).get(key)
        return "—" if v is None else fmt.format(v)

    rows = ""
    for split in ("Validation", "Test"):
        rows += (f'<div class="cg-tile"><div class="cg-lbl">{split} split</div>'
                 f'<div class="cg-lbl" style="margin-top:6px">recall {m(split, "Recall", "{:.0%}")} · precision {m(split, "Precision", "{:.0%}")}</div>'
                 f'<div class="cg-lbl" style="opacity:.7;margin-top:4px">≈ {m(split, "False_alerts_per_day", "{:.1f}")} false alerts / day</div></div>')
    return (
        f'<div class="cg-card"><div class="row"><h3 class="cg-h" style="font-size:32px">How to read this</h3>'
        f'<span class="cg-tag">frozen threshold {thr_frozen:.4f}</span></div>'
        f'<p class="cg-p">The Isolation Forest was trained without labels on normal 5-minute windows. The score rises as a window becomes easier to isolate, '
        f'i.e. more unusual. The threshold was fixed on the validation period and kept for the test period. The model is tuned to <b>catch</b> abnormal '
        f'windows (high recall), so false alerts are expected. Treat every flag as a reason to look closer, not as a diagnosis.</p>'
        f'<div class="cg-tiles" style="margin-top:16px">{rows}</div></div>')


# ------------------------------------------------------------------ charts
def _cfg(chart: alt.Chart | alt.LayerChart, height: int) -> alt.Chart:
    return (chart.properties(height=height, background="transparent", padding={"left": 4, "right": 8, "top": 8, "bottom": 4})
            .configure_view(stroke=None)
            .configure_axis(labelFont=FONT, titleFont=FONT, labelColor=OBS, titleColor=OBS, labelFontSize=12, titleFontSize=12,
                            grid=True, gridColor="#c9c7c0", gridDash=[2, 4], domainColor=OBS, tickColor=OBS))


def _time_axis(span: pd.Timedelta) -> alt.Axis:
    return alt.Axis(title=None, format="%d %b %H:%M" if span > pd.Timedelta(hours=30) else "%H:%M", labelOverlap=True, tickCount=6)


def score_chart(hist: pd.DataFrame, thr: float, window: str = "5min", last_n: int = 288):
    d = hist[["time", "score"]].tail(last_n).copy()
    d["flagged"] = d["score"] >= thr
    ymin = min(0.30, float(d["score"].min()) - 0.02)
    ymax = max(thr + 0.12, float(d["score"].max()) + 0.03)
    span = d["time"].max() - d["time"].min() if len(d) > 1 else pd.Timedelta(0)
    x = alt.X("time:T", axis=_time_axis(span))
    y = alt.Y("score:Q", scale=alt.Scale(domain=[ymin, ymax], nice=False), axis=alt.Axis(title="anomaly score"))
    zone = alt.Chart(pd.DataFrame({"a": [thr], "b": [ymax]})).mark_rect(color=EMBER, opacity=0.10).encode(
        y=alt.Y("a:Q", scale=alt.Scale(domain=[ymin, ymax])), y2="b:Q")
    line = alt.Chart(d).mark_line(color=OBS, strokeWidth=2).encode(x=x, y=y)
    pts = alt.Chart(d[d["flagged"]]).mark_circle(color=EMBER, size=110, opacity=1).encode(
        x=x, y=y, tooltip=[alt.Tooltip("time:T", title="window"), alt.Tooltip("score:Q", format=".3f")])
    rule = alt.Chart(pd.DataFrame({"y": [thr]})).mark_rule(color=OBS, strokeDash=[3, 5], strokeWidth=1.6).encode(y="y:Q")
    label = alt.Chart(pd.DataFrame({"y": [thr], "t": [f"threshold {thr:.3f}"]})).mark_text(
        align="left", dx=6, dy=-8, color=OBS, font=FONT, fontSize=12).encode(y="y:Q", text="t:N", x=alt.value(0))
    return _cfg(alt.layer(zone, line, rule, pts, label), 260)


def _bands(flagged_starts: list[pd.Timestamp], window: str):
    if not flagged_starts:
        return None
    w = pd.Timedelta(window)
    df = pd.DataFrame({"s": flagged_starts, "e": [s + w for s in flagged_starts]})
    return alt.Chart(df).mark_rect(color=EMBER, opacity=0.16).encode(x="s:T", x2="e:T")


def sensor_chart(raw: pd.DataFrame, cols: list[tuple[str, str]], flagged_starts, window: str, ytitle: str,
                 step: bool = False, zero: bool = False):
    d = raw.reset_index().rename(columns={raw.index.name or "index": "time"})
    span = d["time"].max() - d["time"].min() if len(d) > 1 else pd.Timedelta(0)
    layers = []
    b = _bands(flagged_starts, window)
    if b is not None:
        layers.append(b)
    for col, color in cols:
        layers.append(alt.Chart(d).mark_line(color=color, strokeWidth=1.8, interpolate="step-after" if step else "linear").encode(
            x=alt.X("time:T", axis=_time_axis(span)),
            y=alt.Y(f"{col}:Q", scale=alt.Scale(zero=zero), axis=alt.Axis(title=ytitle))))
    return _cfg(alt.layer(*layers), 190)


def drivers_chart(names: list[str], z: np.ndarray, k: int = 8):
    idx = np.argsort(-np.abs(z))[:k]
    d = pd.DataFrame({"feature": [pretty(names[i]) for i in idx], "z": [float(z[i]) for i in idx]})
    bars = alt.Chart(d).mark_bar(cornerRadiusEnd=8, height=18).encode(
        y=alt.Y("feature:N", sort=alt.EncodingSortField("z", op="max", order="descending") if False else None, axis=alt.Axis(title=None, labelLimit=190)),
        x=alt.X("z:Q", axis=alt.Axis(title="z-score vs normal training windows")),
        color=alt.condition(alt.datum.z > 0, alt.value(EMBER), alt.value(OBS)),
        tooltip=[alt.Tooltip("feature:N"), alt.Tooltip("z:Q", format="+.2f")])
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=OBS).encode(x="x:Q")
    return _cfg(alt.layer(bars, zero), 30 * len(d) + 40)
