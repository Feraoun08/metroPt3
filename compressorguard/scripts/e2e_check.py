"""Single end-to-end check of the CompressorGuard deployment (run: python scripts/e2e_check.py)."""
import sys, warnings, xml.dom.minidom
from pathlib import Path

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

results = []
def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

# 1 ── model + scaler + metadata load, feature contract is consistent
from compressorguard.inference import AnomalyDetector
from compressorguard.pipeline import WindowResult, analyze_raw
from compressorguard.simulator import CompressorSimulator, RAW_COLUMNS
det = AnomalyDetector.load()
thr = det.spec.threshold
check("model, scaler and metadata load", True, f"{type(det.model).__name__}, {len(det.features)} features, threshold {thr:.4f}")
check("scaler feature order == metadata feature_columns", list(det.scaler.feature_names_in_) == det.features)

# 2 ── simulator -> valid raw observation (same 15 columns as the dataset)
sim = CompressorSimulator(seed=7)
raw = sim.next_window(0.0)
check("simulator emits a valid raw window", list(raw.columns) == RAW_COLUMNS and len(raw) >= det.spec.min_observations,
      f"{len(raw)} rows × {raw.shape[1]} sensors")

# 3 ── feature pipeline + score + decision; score matches the notebook formula
out = analyze_raw(det, raw)
res = [r for r in out if isinstance(r, WindowResult)][0]
manual = float(-det.model.score_samples(det.scaler.transform(res.features.to_frame().T[det.features]))[0])
check("features have the 57 training columns, in order", list(res.features.index) == det.features)
check("score == -score_samples(scaler.transform(X))", abs(manual - res.score) < 1e-12, f"score {res.score:.4f} vs threshold {thr:.4f}")

# 4 ── behaviour: leak-like scenario scores higher and is flagged more than normal operation
def rate(sev, seed, n=150, settle=30):
    s = CompressorSimulator(seed=seed)
    for _ in range(settle): s.next_window(sev)
    sc = [r.score for _ in range(n) for r in analyze_raw(det, s.next_window(sev)) if isinstance(r, WindowResult)]
    return float(np.mean(np.array(sc) >= thr)), float(np.mean(sc))
(nr, nm), (lr, lm) = rate(0.0, 11), rate(1.0, 12)
check("leak-like scenario is flagged far more than normal", lr > 0.5 > nr + 0.2 and lm > nm, f"normal {nr:.0%} (mean {nm:.3f}) · leak {lr:.0%} (mean {lm:.3f})")

# 5 ── the real app, headless: starts, runs the simulator, shows results, train + CSS present
from streamlit.testing.v1 import AppTest
at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
check("app starts without exceptions", not at.exception, "; ".join(str(e.value) for e in at.exception))
at.button(key="btn_start").click().run()
for _ in range(8): at.run()
n = len(at.session_state["hist"])
check("simulation produced scored windows", n >= 8 and at.session_state["status"] == "running", f"{n} windows processed")
at.session_state["fault"] = "Leak-like degradation"; at.session_state["severity"] = 100
for _ in range(45): at.run()
h = at.session_state["hist"]
flagged = sum(r["score"] >= thr for r in h)
check("anomalies detected after enabling the leak-like scenario", flagged > 5 and not at.exception, f"{flagged}/{len(h)} windows flagged")
html = " ".join(str(getattr(e, "proto", e).body) if hasattr(getattr(e, "proto", e), "body") else "" for e in at.get("html"))
latest_flagged = h[-1]["score"] >= thr
expected_card = "Investigate" if latest_flagged else "Operating as expected"
check("dashboard card matches the latest score + shows counters",
      expected_card in html and ("Operating as expected" in html) != latest_flagged
      and "Anomaly score" in html and "Windows processed" in html and "Anomalies detected" in html,
      f"latest score {h[-1]['score']:.3f} -> '{expected_card}'")
check("hero renders the bullet train + animation", "cg-train" in html and "cg-pass" in html and "Compressor" in html)
svg = html[html.index("<svg class=\"cg-train\""): html.index("</svg>", html.index("<svg class=\"cg-train\"")) + 6]
try: xml.dom.minidom.parseString(svg); ok = True
except Exception: ok = False
check("train SVG is well-formed", ok)
at.button(key="btn_pause").click().run()
check("pause freezes the stream", at.session_state["status"] == "paused")
at.button(key="btn_resume").click().run()
at.button(key="btn_stop").click().run()
check("stop resets state", at.session_state["status"] == "stopped" and not at.session_state["hist"] and not at.exception)

print("\nRESULT:", "ALL CHECKS PASSED" if all(results) else f"{results.count(False)} CHECK(S) FAILED")
sys.exit(0 if all(results) else 1)
