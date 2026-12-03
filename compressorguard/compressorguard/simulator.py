"""Physical-style simulator of the compressor Air Production Unit (APU).

It emits raw 10-second observations with the *same 15 columns as MetroPT-3*; the
feature engineering and the model are applied afterwards, exactly as for real
data. The cycle logic follows the dataset description:

  * the compressor starts under load when reservoir pressure falls below ~8.2 bar
    (MPG/COMP signals), runs loaded (~7 A) until cut-out, then runs offloaded
    (~4 A) for a while and stops (~0 A);
  * off-state values (TP2 ~ 0, H1 ~ TP3, motor 0.04 A ...) match the dataset sample;
  * magnitudes were calibrated against the training-set statistics stored in the
    fitted scaler (means / scales of the 57 window features).

An "air-leak-like" degradation adds a pressure drain: pressure falls faster, the
compressor reloads sooner and stays loaded longer, and oil temperature rises.
It is a *synthetic* scenario for demonstration, not a reproduction of a documented
failure — for real incidents use the dataset replay.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RAW_COLUMNS = [
    "TP2", "TP3", "H1", "DV_pressure", "Reservoirs", "Oil_temperature", "Motor_current",
    "COMP", "DV_eletric", "Towers", "MPG", "LPS", "Pressure_switch", "Oil_level", "Caudal_impulses",
]

DT = 10                 # seconds between simulated observations
STEPS_PER_WINDOW = 30   # 5 minutes
RISE = 0.077            # gross pressure rise per step while loaded (bar)
LEAK_MAX = 0.060        # extra drain per step at severity 100 % (bar): compressor loaded almost
                        # continuously and only just holding pressure


class CompressorSimulator:
    def __init__(self, seed: int | None = None, start: pd.Timestamp | None = None, ambient: float | None = None):
        self.rng = np.random.default_rng(seed)
        self.t0 = (start or pd.Timestamp.now()).floor("5min")
        self.ambient = float(ambient if ambient is not None else self.rng.uniform(53.0, 58.0))
        self.sev = 0.0
        self.phase = "off"
        self.p = float(self.rng.uniform(8.8, 9.6))
        self.temp = self.ambient
        self.tp2 = -0.012
        self.k = 0
        self.gap_left = 0
        self.run_left = 0
        self._new_cycle()

    # ------------------------------------------------------------------ cycle
    def _new_cycle(self) -> None:
        r = self.rng
        self.cut_out = r.uniform(9.65, 9.95)
        self.cut_in = 8.2 + r.normal(0, 0.03)
        self.demand = r.uniform(0.008, 0.013)
        self.runon = max(10, int(r.normal(38, 7)))
        self.split_at = int(r.integers(8, 16)) if r.random() < 0.4 else -1

    def _step(self, sev: float) -> dict:
        r, p = self.rng, self.p
        leak = LEAK_MAX * sev
        start_event = unload_event = False

        # ---- phase transitions -------------------------------------------
        if self.phase == "loaded":
            if self.gap_left > 0:
                self.gap_left -= 1
                mode = "unloaded"
            elif p >= self.cut_out:
                self.phase, self.run_left, unload_event, mode = "unloaded", self.runon, True, "unloaded"
            else:
                mode = "loaded"
                if self.k == self.split_at:
                    self.gap_left = 3
            self.k += 1
        else:
            if p < self.cut_in:
                self.phase, self.k, start_event, mode = "loaded", 0, True, "loaded"
                self._new_cycle()
            elif self.phase == "unloaded":
                self.run_left -= 1
                mode = "unloaded"
                if self.run_left <= 0:
                    self.phase = "off"
            else:
                mode = "off"

        # ---- digital + motor signals --------------------------------------
        loaded = mode == "loaded"
        comp = 0.0 if (loaded and not start_event) else 1.0
        mpg = 0.0 if loaded else 1.0
        dv_el = 1.0 if (loaded and not start_event) else 0.0
        if start_event:
            motor = r.normal(9.0, 0.4)
        elif loaded:
            motor = r.normal(7.1, 0.3)
        elif mode == "unloaded":
            motor = r.normal(4.0, 0.25)
        else:
            motor = r.choice([0.04, 0.0425])
        towers = 1.0
        if loaded and not start_event and (self.k // 4) % 2 == 1:
            towers = 0.0
        pressure_switch, dv_pressure = 1.0, -0.022 + r.normal(0, 0.002)
        if unload_event:
            if r.random() < 0.5:
                pressure_switch = 0.0
            if r.random() < 0.35:
                dv_pressure = max(1.0, r.normal(3.4, 1.0))
                pressure_switch = 0.0
        caudal = 0.0 if (loaded and not start_event) else 1.0
        oil_level = 0.0 if r.random() < 0.0007 else 1.0
        lps = 1.0 if p < 7.0 else 0.0

        # ---- analog signals ------------------------------------------------
        if loaded and not start_event:
            self.tp2 += (0.97 * p - self.tp2) * 0.5
            h1 = abs(r.normal(0.4, 0.3))
        else:
            self.tp2 = -0.012 + r.normal(0, 0.004)
            h1 = p - 0.016 + r.normal(0, 0.002)
        tp3 = p + r.normal(0, 0.003)
        reservoirs = tp3 + r.normal(0, 0.002)

        boost = {"loaded": 22.0, "unloaded": 7.0, "off": 0.0}[mode] * (1 + 0.25 * sev)
        self.temp += (self.ambient + boost - self.temp) / 80.0 + r.normal(0, 0.05)
        oil = round(self.temp / 0.025) * 0.025

        # ---- pressure dynamics --------------------------------------------
        noise = 1 + r.normal(0, 0.1)
        if loaded and not start_event:
            self.p += (RISE - self.demand - leak) * noise
        else:
            self.p -= (self.demand + leak) * noise
        self.p = max(self.p, 0.5)  # physical floor

        return {
            "TP2": self.tp2, "TP3": tp3, "H1": h1, "DV_pressure": dv_pressure,
            "Reservoirs": reservoirs, "Oil_temperature": oil, "Motor_current": motor,
            "COMP": comp, "DV_eletric": dv_el, "Towers": towers, "MPG": mpg, "LPS": lps,
            "Pressure_switch": pressure_switch, "Oil_level": oil_level, "Caudal_impulses": caudal,
        }

    # ------------------------------------------------------------------ API
    def next_window(self, severity: float = 0.0) -> pd.DataFrame:
        """Simulate the next 5 minutes. ``severity`` (0..1) eases in gradually."""
        self.sev += float(np.clip(severity - self.sev, -0.05, 0.05))
        rows = [self._step(self.sev) for _ in range(STEPS_PER_WINDOW)]
        idx = pd.DatetimeIndex([self.t0 + pd.Timedelta(seconds=DT * i) for i in range(STEPS_PER_WINDOW)], name="timestamp")
        df = pd.DataFrame(rows, index=idx, columns=RAW_COLUMNS)
        if self.rng.random() < 0.05:  # occasional logger drop-outs, like the real data
            drop = self.rng.choice(len(df), size=int(self.rng.integers(1, 4)), replace=False)
            df = df.drop(df.index[drop])
        self.t0 += pd.Timedelta(minutes=5)
        return df
