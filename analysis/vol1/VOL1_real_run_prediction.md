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

### Run 1 (2026-12-02 12:37, record committed `f9b755d`): complete

Console (b): `G1: H vs B2: D -0.040183 (-17.16%), p 0.0000, L 42, agree 4/4 -> PASS`; `G2: T vs H: D +0.006252 (+3.22%),
p 0.8133, L 111, agree 1/4 -> FAIL`; 64 s. Outputs `VOL1_real_run.json` sha256 `5a2e5824...8555`, `VOL1_real_forecasts.csv`
sha256 `1f935a2b...0b17`. Header: HEAD `f9b755d`, record sha256 `625f7dd9...`, python 3.13.17, numpy 2.3.3, xgboost 3.1.3,
arch 8.0.0. Every guard passed.

Results (b, from the JSON):

| | AUD/USD | BTC | EUR/JPY | EUR/USD | pooled (equal weight) |
|---|---|---|---|---|---|
| Forecast rows | 5,325 | 2,362 | 3,146 | 4,547 | union of dates N = 6,120 |
| Mean QLIKE B1 | 0.1516 | 0.4440 | 0.2561 | 0.1608 | 0.2531 |
| Mean QLIKE B2 | 0.1455 | 0.3987 | 0.2401 | 0.1524 | 0.2342 (better benchmark) |
| Mean QLIKE H | 0.1180 | 0.3378 | 0.1856 | 0.1346 | 0.1940 |
| Mean QLIKE T | 0.1503 | 0.3189 | 0.1917 | 0.1401 | 0.2002 |
| G1 Dbar (H - B2) | -0.0275 | -0.0609 | -0.0545 | -0.0178 | D -0.0402, -17.16% |
| G2 Dbar (T - H) | +0.0323 | -0.0188 | +0.0061 | +0.0054 | D +0.0063, +3.22% |
| Mean F / RV H | 0.951 | 0.880 | 0.967 | 1.004 | 0.950 |
| Mean F / RV T | 0.923 | 1.006 | 1.027 | 1.043 | 1.000 |

- G1: p = 0 of 10,000 draws (p < 1e-4); bootstrap D* 1%-99% quantiles -0.0554 .. -0.0259; L 42 (Politis-White 41.06);
  A3.4 empty draws 0. G2: p 0.8133; L 111 (110.55); empty draws 0; T better on BTC only.
- B1 / B2 mean F / RV pooled 1.007 / 1.010. H's pooled slopes over the 22 refits: b_d 0.21-0.38, b_w 0.25-0.33, b_m
  0.25-0.34; s^2 rises from 0.14-0.17 (2005-2013) to 0.27 (2026). T: depth 2 on 14 of 22 refits, tree counts 15-827;
  A2.3 left-out validation rows at the 2011, 2018, 2019 refits (238, 115, 479).
- **Independent check (b):** from the RV CSVs and the forecast CSV, B1 and B2 recomputed by hand, every model's mean
  QLIKE and every Dbar_m recomputed: largest relative difference 2.2e-15; the 2020 H refit by a separate least-squares
  fit: slopes and s^2 identical to the JSON.

**Scoring.**
Committed (made before the calibration values were seen): V7 (L 22-60): G1 L 42 **met**, G2 L 111 **missed**; V8 (G1 pass
85%) **met**, H better on all 4 markets (70%) **met** (BTC clause not needed); V9 (B2, 75%) **met**; V10 (G2 pass 15%):
G2 failed, as the 85% side; "within +-2%" (80%) **missed** (+3.22%); V11: H 0.95-1.05 **met** (0.9504, at the edge), T
0.92-1.05 **met** (1.000).
Added (made after the calibration values were seen): no exception, guards pass (90%) met; under 5 minutes (75%) met
(64 s); G1 -15% .. -3% (70%) **missed** (-17.16%, H better than predicted); D < 0 (92%) met; p < 0.01 (75%) met; L at
the floor (45%) **missed** (42); L 22-60 (75%) met; B1 and B2 within 5% (65%) **missed** (B2 better by 7.5% of B1);
B1 / B2 mean F / RV 0.97-1.03 (80% each) met, met; "if H misses V11, high" not scored (H did not miss; it sits at the low
edge, BTC 0.880); G2 pass 10% (fail side 90%) met; T worse than H (60%) met; depth 2 on most refits (60%) met (14 / 22);
A3.4 empty draws 0 (95%) met.

**Branch taken (§13, fixed above): G1 passes, G2 fails.** Frozen system = **H**; recorded "trees on HAR's inputs add
nothing detectable over HAR (bound Delta = 0.80)". Next: FINDINGS5 + docs, Stage D (freeze amendment, then C1 on the 5
confirmation majors), decision N9.
- (c) H's 17% QLIKE gain over EWMA is large and consistent (4 of 4 markets, every bootstrap draw); it is a gain in
  forecasting next-day 5-minute RV, not a trading result. G2's +3.2% is T worse than H, driven by AUD/USD; with the
  controls' bound this says only that no threshold effect of slope gap ~0.80 or more exists, not that trees can add nothing.
- Counts (b): one real run; models 4 (T evaluated once, after the G1 pass); control draws 1,200; full-strategy variants 2;
  confirmation set untouched.
