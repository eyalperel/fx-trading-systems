# VOL1 real run — predictions (committed before the run)

**Run:** `python tools/vol1_real.py run --record analysis/vol1/VOL1_real_run_prediction.md` (handoff Stage C, item 15),
single process, repo root. Code: `tools/vol1.py` + `tools/vol1_real.py` at `17b2734` (suite 386 OK). Rules: criteria
`dc6daf1` + Amendments 1-10 + 11 `a1ce942` (sources read) + 12 `23bcf3f` (A12.1: T only after a G1 pass; A12.2: guards).
Data: the four `VOL1_RV_<m>.csv` of data run 2 (`02ac18b`; sha256 prefixes checked by the run). Outputs:
`analysis/vol1/results/VOL1_real_run.json`, `VOL1_real_forecasts.csv`.
Labels: (a) source states, (b) measurable, (c) inference. All predictions below are (c).

**Disclosure (b):** the A7.5 calibration values (an in-sample pooled HAR fit on all dev data, all dates, and each market's
mean RV) were published in `VOL1_controls_run_prediction.md` and read on 2026-12-02, before this record. They include the
forecast period. The predictions under "Already committed" were made before that (criteria §14, 2026-11-30); **every
prediction under "Added here" was made after the calibration values were seen.** No rule, setting or threshold was chosen
from them (none was left open).

## Settings (b, from the code and the amendments)

- Models B1 (trailing 22-day mean), B2 (EWMA 0.94), H (log-HAR, pooled, per-market intercepts); expanding window, first
  1,000 available days per market training only, yearly refit on 1 January (§5); T (xgboost, 6 settings, cap 1,000,
  patience 50, seed 20261130, 1 thread) **only if G1 passes** (A12.1).
- G1 = H vs the better benchmark (A3.2); G2 = T vs H. Pass iff one-sided bootstrap p < 0.05 and Dbar_m < 0 on >= 3 of 4
  markets (§9). Circular block bootstrap over the union of dates, 10,000 draws, fresh `default_rng(20261130)` per
  comparison, L = max(22, ceil(Politis-White circular)) per comparison (§10, A3.3-A3.6, A6.1).
- Guards (A12.2): CSV hashes = data run 2; this record tracked and unmodified (its sha256 + HEAD go into the output);
  output JSON must not exist. Also checked, stricter than A12.2's text: `tools/vol1.py`, `tools/vol1_real.py` committed and
  unmodified.
- Forecast rows per market = available days - 1,000 (b, by construction of A3.1).

## Already committed (criteria §14, made before the calibration values were seen)

| # | Item | Prediction |
|---|---|---|
| V7 | Selected block length | 22-60 days |
| V8 | G1 on dev | pass 85%; H better on all 4 markets 70%; if one misses, BTC likeliest |
| V9 | Better benchmark | B2 (EWMA) 75% |
| V10 | G2 on dev | pass 15%; pooled QLIKE difference within +-2% 80% |
| V11 | Mean F / RV | H 0.95-1.05; T 0.92-1.05 |

V10 and the T part of V11 are scored "not reached" if G1 fails (A12.1). V7 is scored on G1's L, and on G2's L too if
reached.

## Added here (made after the calibration values were seen)

- The run completes without an exception, every guard passing (90%). Wall time under 5 minutes (75%).
- G1 % improvement (A5.1, 100 D / Bbar): between -15% and -3% (70%); H better than the better benchmark at all (D < 0)
  (92%). (c) Far below the controls' 19-24%: the planted log-HAR had normal residuals and no jumps; real RV has spikes,
  which QLIKE scores hard when they are not forecast.
- G1 bootstrap p < 0.01 if G1 passes (75%).
- G1 block length L at the floor 22 (45%); L 22-60 (V7) (75%).
- Better benchmark B2 (V9): pooled mean QLIKE of B1 and B2 within 5% of each other (65%).
- Mean F / RV (A4.1, pooled): B1 0.97-1.03 (80%), B2 0.97-1.03 (80%); H 0.95-1.05 (V11, restated). If H misses V11,
  above 1.05 more likely than below 0.95 (60%): (c) exp(s^2 / 2) with s^2 about 0.27 is a factor 1.14 over the median, exact
  only for normal log residuals.
- G2, if reached: pass 10% (lowered from V10's 15% after the controls' detection bound of Delta 0.80; (c) a threshold effect
  of that size in real daily slopes is implausible); T worse than H (D > 0) (60%); T's chosen depth 2 on most refits (60%).
- A3.4 empty-market draws: 0 (95%).

## Branches fixed now (§13, handoff item 16)

- **G1 fails:** recorded "HAR does not beat simple benchmarks on the 4 dev markets at 1 day"; nothing frozen; no
  confirmation; T never fitted. FINDINGS5, then decision N9.
- **G1 passes, G2 fails:** frozen system = H; recorded "trees on HAR's inputs add nothing detectable over HAR (bound Delta
  = 0.80)"; Stage D (freeze amendment, then C1 on the 5 confirmation majors). FINDINGS5, then N9 after or alongside Stage D.
- **G1 and G2 pass:** frozen system = T; Stage D with C1 then C2.
- An exception or a guard firing: no result is read; the cause is recorded here and fixed by a dated amendment if it is a
  method question, before the run is repeated (both outputs are written only after every model and gate has run, so a crash
  during the run leaves no file for guard 3 to block).
- In every case: no model, grid or data rule is changed after the read (§13).

## Run (to be filled after the run)
