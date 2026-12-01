"""VOL1 step 4, item 8 (D): time ONE control path through the full pipeline (§5-§10), to decide how to run the 1,000
control paths (A7.6). Timing only: no control result, nothing recorded as a draw.

Inputs: the REAL calendars (ymd + counts columns only, read_calendar; A7.1) and PLACEHOLDER parameters, not the A7.5
calibration (which does not exist yet; no real RV is read here). Placeholders (c, chosen for timing only, not from
data): slopes 0.40 / 0.35 / 0.15, s2 0.25, every market's log level -11 (mean RV exp(-11), a = -11 x (1 - 0.90)).
Arm "har" (the shared log-HAR path: G1 and G2 both run on it, A7.6), so it times the most expensive kind of path.
Random numbers: default_rng(0) for the path, 2,000 bootstrap draws with seeds [0, 0, 0, comparison]: deliberately NOT
the §11 / A7.7 streams. Prints stage times and counts only: no RV, F or QLIKE value is printed.

Run from the repo root:  python tools/vol1_time_path.py
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vol1 as V  # noqa: E402

RES = "analysis/vol1/results"
B, S2, LEVEL = [0.40, 0.35, 0.15], 0.25, -11.0       # placeholders (c), timing only


def main():
    t = {}
    t0 = time.perf_counter()
    cal = {m: V.read_calendar(os.path.join(RES, f"VOL1_RV_{m}.csv")) for m in V.MARKETS}
    par = dict(mean_rv={m: float(np.exp(LEVEL)) for m in cal}, a={m: LEVEL * (1 - sum(B)) for m in cal}, b=B, s2=S2,
               c={m: LEVEL for m in cal})
    t["calendars"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    series = V.simulate_path(np.random.default_rng(0), cal, par, "har")
    t["simulate"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    R_H, fits_H = V.expanding(series, V.fit_H, V.forecast_H)
    t["H (all refits)"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    R_T, fits_T = V.expanding(series, V.fit_T, V.forecast_T)
    t["T (all refits)"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    al = V.align(series, {"H": R_H, "T": R_T})
    bench, _ = V.better_benchmark(al)
    t["align"] = time.perf_counter() - t0

    t0 = time.perf_counter()
    g1 = V.bootstrap_p(al, "H", bench, draws=2000, seed=[0, 0, 0, 1])
    g2 = V.bootstrap_p(al, "T", "H", draws=2000, seed=[0, 0, 0, 2])
    t["bootstrap G1 + G2 (2,000 each)"] = time.perf_counter() - t0

    total = sum(t.values())
    print(f"refits {len(fits_T)} (years {fits_T[0]['year']}..{fits_T[-1]['year']}); forecast rows "
          f"{sum(len(a['k']) for a in al.values())}; L G1 {g1['L']} G2 {g2['L']}")
    for k, v in t.items():
        print(f"  {k:32s} {v:8.1f} s")
    print(f"  {'TOTAL one path':32s} {total:8.1f} s")
    print(f"  scaled: 1,000 paths x this = {1000 * total / 3600:.1f} h on one core "
          f"(null paths skip T: upper bound)")


if __name__ == "__main__":
    main()
