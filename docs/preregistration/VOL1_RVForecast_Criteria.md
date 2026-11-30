# VOL1 — Does a HAR model forecast next-day realized variance better than simple benchmarks, and do boosted trees beat HAR on the same inputs? — Criteria

**Status:** pre-registered 2026-11-30 (points 1-12 decided; availability checks §15 done), before any realized variance of
the dev markets is computed, before any 5m BTC data is downloaded and before any code for this study exists. Amendments are dated and appended below, never edited in place (PROJECT_STATE §2.2).
**Decided:** planning chat 2026-11-30 (Decision N8: V, volatility forecasting component; points 1-12: Q-a, M-a, S-a, QLIKE +
G1/G2 + R-a, L-b, P-b, H-b, E-a + B-b, 9.1-9.8, controls, K-b + F-b + 11c, 12a + V1-V12, D-a; user: as recommended on each).
Branch `vol1-rv-forecast` off `main` 5dd5e70.
Labels as `docs/sources/NNFX_Sources.md`: (a) source states, (b) measurable, (c) inference. Literature is listed in §16;
where only a bibliographic record or a secondary source was checked, the claim is marked so.

## 1. Purpose

(b) Price-timing research stopped on this dev set (FINDINGS4, decision S). (b) Volatility persists on all 4 dev markets
(DFA(|r|) 0.73-0.85, PROJECT_STATE §3). (c) A volatility forecast is not a P&L system on spot FX / BTC; it is a component
(risk sizing for any later system, base for an options track). VOL1 asks two questions in a fixed order:

- **G1 (gate):** does HAR-RV forecast next-day realized variance better than the better of two no-fit benchmarks, out of
  sample, on the 4 dev markets?
- **G2 (decisive):** given G1, do gradient-boosted trees on exactly HAR's inputs beat HAR?

The winner is frozen and confirmed on 5 held-out markets (§12). This is the project's first study designed to reach the
confirmation set.

## 2. Target and horizon (point 1: Q-a)

- **Target:** realized variance of day t+1, RV = sum of squared 5-minute log returns over the day (definition §3).
- **Horizon:** 1 day, the only decisive horizon. Longer horizons are a later, separately counted study.
- (a, abstract) Liu, Patton and Sheppard (2015) compare ~400 realized measures across 31 assets and conclude it is difficult
  to significantly beat 5-minute RV.

## 3. Data (point 9)

| # | Rule |
|---|---|
| 9.1 | FX day = 17:00 New York to 17:00 New York, built with `tools/r1_data.py` rules (dedup of repeated M1 records, holiday folding) |
| 9.2 | BTC day = 00:00 to 00:00 UTC |
| 9.3 | 5-minute price = last price in each 5-minute interval; an interval with no new price carries the previous price (0 return); r = ln(P_k / P_{k-1}) |
| 9.4 | The first 5-minute return of a day (spanning the overnight / weekend gap) is included: RV is close-to-close |
| 9.5 | A day counts only if >= 50% of its 288 intervals have a price (**convention, not sourced**). Dropped days are neither targets nor inputs; HAR averages use the last available days. Drop counts reported per market |
| 9.6 | FX prices = what `r1_data.py` reads from the `.t6` files (the template's series). Bid vs ask to be checked (b) and recorded, not assumed |
| 9.7 | BTC = Binance spot BTCUSDT **5m** klines, 2017-08 .. 2026-10, via `tools/fetch_binance_klines.sh` with the interval parameter changed; monthly CHECKSUM verification as for the 4h file |
| 9.8 | Guards with planted defects, each seen to fire: duplicated record, missing day, gap across a day boundary, day at 49.7% / 50.3% coverage |

Dev markets: EUR/USD, AUD/USD, EUR/JPY (M1, `C:/Zorro/History`), BTC/USDT (5m, above). Each market's data run to its last
available day; end dates recorded.

## 4. Models (point 2: M-a) — 4 models

Notation: RV_d(t) = RV(t); RV_w(t) = mean of the last 5 available RV up to t; RV_m(t) = mean of the last 22. Forecast F(t+1)
is made with information up to the close of day t.

| # | Model | Forecast |
|---|---|---|
| B1 | Trailing mean | F = RV_m(t) |
| B2 | EWMA, lambda = 0.94 fixed (point 8a, E-a) | F(t+1) = 0.94 F(t) + 0.06 RV(t); seeded F = RV of the market's first available day; (b) the seed weight at the first forecast is 0.94^1000, negligible |
| H | HAR-RV in logs (point 5: L-b) | §6 |
| T | Gradient-boosted trees on HAR's three inputs, log target (L-b) | §7 |

- (a, bibliographic) HAR-RV: Corsi (2009), "A Simple Approximate Long-Memory Model of Realized Volatility". Our log form
  and back-transform are our choices, defined in §6 (binding), not attributed to the paper.
- (a, secondary sources) lambda = 0.94 is the RiskMetrics daily decay factor (J.P. Morgan / Reuters 1996, Technical Document,
  4th ed.); the primary document was located but the page not yet read: page reference to be added before commit, or the
  label stays "secondary". (c) It was set for squared daily returns; applying it to RV is our adaptation.
- Not included (decided): GARCH(1,1), LSTM, HAR with a leverage term, trees with extra features.

## 5. Out-of-sample scheme (point 3: S-a) and pooling (point 6: P-b)

- Each market's first **1,000 available days** are training only; its forecasts start on day 1,001.
- **Refit at each 1 January** on all data of all markets available before that date (pooled); forecast every day of that
  calendar year with that fit. No information from the forecast year enters any fit, tuning or bias term.
- Pooled fit, per-market level: HAR has one intercept per market and shared slopes; trees see each market's log RV minus its
  training-window mean (§7). A market's rows enter the pooled fit from its first day (including before its own forecasts
  start).

## 6. HAR in logs (point 5: L-b)

- y(t+1) = ln RV(t+1); x_d = ln RV_d(t), x_w = ln RV_w(t), x_m = ln RV_m(t) (log of the averages, not the average of logs).
- Pooled OLS: y = a_market + b_d x_d + b_w x_w + b_m x_m + e.
- **F = exp(fit + s^2 / 2)**, s^2 = residual variance of the training fit (divisor n - number of parameters).
- (b) exp(fit) alone estimates the median, below the mean for skewed RV; (c) the s^2 / 2 term is exact only for normal log
  residuals. Each model's mean F / RV ratio is reported as information.

## 7. Trees (point 7: H-b)

- Inputs: x_d, x_w, x_m minus the market's training-window mean of y; target y minus the same mean; forecast back-transformed
  as F = exp(prediction + mean + s^2 / 2).
- Library: `xgboost` (or `lightgbm` if xgboost is absent; §15), fixed seed, single thread (byte-reproducible).
- **Inner split at each yearly refit:** the last 20% of the pooled training rows by date are validation; grid **depth {2, 3, 4}
  x learning rate {0.03, 0.1} = 6 settings**; number of trees by early stopping on validation QLIKE (cap 1,000, patience 50);
  the setting with the lowest validation QLIKE is refit on the whole window with its stopped tree count. All other
  hyperparameters at library defaults. Grid, cap and patience are conventional defaults, **not sourced**.
- For tuning, the per-market means are computed on the inner training part only.
- **s^2 for the trees = variance of the validation residuals** (in-sample tree residuals understate it (c)).
- Recorded per refit: chosen setting, tree count, s^2. The 6 settings are within-model tuning on training data, not test-set
  variants.

## 8. Loss (point 4)

- **QLIKE(t) = RV/F - ln(RV/F) - 1** per day (>= 0, = 0 iff F = RV).
- (b) It depends only on RV/F, so days on different markets are on one scale.
- (a, abstract + secondary) Patton (2011) derives the class of loss functions whose forecast rankings are robust to noise in
  a conditionally unbiased volatility proxy; a secondary source names MSE and QLIKE as the two robust losses in that paper.
  To be checked against the paper itself before commit, or the label stays "secondary".

## 9. Decision rule (point 4: G1 / G2, R-a)

For a comparison A vs B: per market m, Dbar_m = mean over its forecast days of (QLIKE_A - QLIKE_B) (negative = A better).
**Pooled statistic D = mean over the 4 markets of Dbar_m** (equal weights).

- **G1:** A = H, B = the better benchmark (lower pooled mean QLIKE of B1, B2 over the forecast days). **Pass iff** the one-sided
  bootstrap p-value of D < 0 is below 0.05 **and** Dbar_m < 0 on >= 3 of 4 markets.
- **G2 (only if G1 passes):** A = T, B = H, same rule.
- (a, secondary: clinical-trial statistical analysis plans and the fixed-sequence literature citing Maurer, Hothorn and
  Lehmacher 1995; Westfall and Krishen 2001) a fixed-sequence procedure, testing each hypothesis at level alpha only after
  every earlier one is rejected, controls the family-wise error rate in the strong sense. So no multiplicity correction.
- R-a: no minimum margin. The % QLIKE improvement is reported as information.
- (c) Choosing the better benchmark after seeing both pooled means picks the harder comparator; it can only make G1 stricter.

## 10. Bootstrap (point 8b: B-b)

- Circular block bootstrap over **calendar dates**: one resample of date blocks applies to all markets at once (keeps
  cross-market and serial dependence). Each market's Dbar_m* is its mean over the resampled dates where it has a forecast.
- Block length: Politis-White automatic length for the circular bootstrap (corrected per Patton, Politis and White 2009),
  computed on the daily pooled difference series (mean of the available markets' differences each date), **floored at 22
  days** (the longest HAR input window), rounded up. Recorded with the result.
- **10,000 draws**, `numpy.random.default_rng(20261130)`.
- p-value = share of draws with (D* - D) <= D (the centred bootstrap distribution as the null of no difference).

## 11. Controls (point 10) — run before the real read

Every arm simulates on the **real calendars** (each market's exact days, dropped days included), generates RV from **288
simulated 5-minute returns per day**, and runs the full pipeline (§5-§10). 200 draws per arm; inside controls 2,000 bootstrap
draws (compute concession, labelled). Seeds `default_rng(20261201)` (arms in the order below).

| Arm | Planted truth | Gate | Required |
|---|---|---|---|
| C-G1-null | Constant daily variance per market (= its dev mean RV) | G1 | pass count <= 18 of 200 (9.0%): (b) P(X > 18 \| Bin(200, 0.05)) = 0.006, so a true 5% rate fails this < 1% of the time |
| C-G1-power | Log-HAR with the pooled HAR coefficients fitted on all dev data, residuals drawn normal with the fitted s^2 | G1 | pass rate >= 90% |
| C-G2-null | Same log-HAR process | G2 (run regardless of G1 for this arm) | pass count <= 18 of 200 (as C-G1-null) |
| C-G2-ladder | Threshold-HAR: b_d + Delta/2 if x_d above its training median, b_d - Delta/2 below; **Delta in {0.10, 0.20, 0.40}** | G2 | report pass rate per Delta; **detection bound** = smallest Delta with >= 90% |

- (c) Calibrating C-G1-power on dev data is calibration of a control, not tuning of a tested model (as the PREM stochvol rows).
- Delta values are a judgement relative to typical daily slopes, **not sourced**.
- If a null arm (C-G1-null, C-G2-null) fails, the method is corrected by a dated amendment and the controls rerun **before** the
  real read. If the ladder misses 90%, it is extended by amendment before the read.

**Unit tests before any control (U-checks):** RV of a hand-calculated 5-minute path; QLIKE = 0 at F = RV and > 0 otherwise;
OLS recovers planted HAR coefficients on a long simulation (tolerance from the simulation's standard errors); EWMA recursion
by hand; refit-date leakage test (a planted future spike must not change any earlier forecast); the guards of 9.8.

## 12. Confirmation (point 11: K-b, F-b, 11c)

- **Markets (K-b):** GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD. Crosses, XAU, XAG, WTI stay untouched.
- **Data timing (D-a, decided 2026-11-30):** confirmation data are **not downloaded until the system is frozen** (data not on
  disk cannot be looked at). Source: Zorro's free M1 history packages, the same source as the dev pairs (§15). At freeze time
  the archives' file lists are checked first; if fewer than 4 of the 5 majors are present, K-b is revisited by amendment
  before any confirmation run.
- **Code guard:** `tools/vol1.py` refuses any confirmation market unless given the freeze commit hash recorded here; a planted
  call without it is a unit test (seen to fire).
- **Application (F-b):** for each calendar year, the models fitted on dev data before that 1 January (the very fits of the dev
  run) forecast the confirmation markets for that year. Only each confirmation market's own level is computed from its own
  past (HAR intercept = training-window mean of y - b·x; tree mean = training-window mean of y), after its own first 1,000
  days. Nothing else is refitted on confirmation data.
- **Pass condition (11c):** confirm only the claims that passed on dev, in the same fixed order: C1 = H vs the better benchmark
  (chosen on confirmation data by the §9 rule); C2 = T vs H, only if G2 passed. Same test, D pooled over the 5 markets, agreement
  **>= 4 of 5**. If G1 failed on dev: no confirmation run. **One run**, reported whichever way.
- Data rules §3 apply unchanged (17:00 New York days).

## 13. What a result leads to

- **G1 fails:** recorded "HAR does not beat simple benchmarks on the 4 dev markets at 1 day"; nothing frozen; no confirmation.
- **G1 passes, G2 fails:** frozen system = H; recorded "trees on HAR's inputs add nothing detectable over HAR (bound Delta = ...)".
  Confirmation C1.
- **G1 and G2 pass:** frozen system = T; confirmation C1 then C2.
- In every case: no model, grid or data rule is changed after the read; extensions (horizons, leverage term, extra features)
  are new counted studies.

## 14. Predictions (point 12; all (c), committed before any run)

| # | Item | Prediction |
|---|---|---|
| V1 | U-checks pass first time | 80% |
| V2 | C-G1-null pass rate | 2-6% |
| V3 | C-G1-power pass rate | >= 98% |
| V4 | C-G2-null pass rate | 0-4% |
| V5 | C-G2 detection bound | Delta 0.20 (50%); 0.10 (20%); 0.40 or unreached (30%) |
| V6 | Thin-day drops | FX < 1% per pair apart from the EUR/JPY hole (~15 days); BTC < 0.5% |
| V7 | Selected block length | 22-60 days |
| V8 | G1 on dev | pass 85%; H better on all 4 markets 70%; if one misses, BTC likeliest |
| V9 | Better benchmark | B2 (EWMA) 75% |
| V10 | G2 on dev | pass 15%; pooled QLIKE difference within +-2% 80% |
| V11 | Mean F / RV | H 0.95-1.05; T 0.92-1.05 |
| V12 | Confirmation, given a G1 pass | pass 80% |

## 15. Availability checks (done 2026-11-30, before commit)

- **A1 (b):** no M1 file of the 5 K-b markets in `C:/Zorro/History` (Step D extracted only AUD/USD and EUR/JPY). Pre-check
  prediction (all 5 present, 70%): **missed**. (b) zorro-project.com/download.php (read 2026-11-30) offers free M1 packages
  "Forex/CFD M1 History 2020+", "2010-2019", "Forex M1 History 2002-2009 - Main pairs" and "Forex-28 M1 History 2010-2022 -
  Additional pairs", without a per-pair list. (c) The majors are probably in them (the dev pairs came from them); not
  verified, by design (D-a, §12).
- **A2 (b):** `xgboost` 3.1.3, `arch` 8.0.0, `arch.bootstrap.optimal_block_length` importable. Predictions: xgboost present
  (75%) met; arch missing (50%) missed.
- Not done, labels stay "secondary": the primary RiskMetrics page for lambda = 0.94 and Patton (2011)'s text for QLIKE's
  membership of the robust class. To be read before the read-1 report cites them as (a).

## 16. Sources

- Corsi, F. (2009). A Simple Approximate Long-Memory Model of Realized Volatility. *Journal of Financial Econometrics* 7(2),
  174-196.
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics* 160(1),
  246-256. doi:10.1016/j.jeconom.2010.03.034.
- J.P. Morgan / Reuters (1996). *RiskMetrics — Technical Document*, 4th ed.
- Politis, D. N. and White, H. (2004). Automatic Block-Length Selection for the Dependent Bootstrap. *Econometric Reviews*;
  Patton, A., Politis, D. N. and White, H. (2009). Correction. *Econometric Reviews* 28(4), 372-375.
  doi:10.1080/07474930802459016.
- Maurer, W., Hothorn, L. A. and Lehmacher, W. (1995); Westfall, P. H. and Krishen, A. (2001): fixed-sequence testing (cited via
  secondary sources).
- Liu, L. Y., Patton, A. J. and Sheppard, K. (2015). Does anything beat 5-minute RV? *Journal of Econometrics* 187(1),
  293-311. doi:10.1016/j.jeconom.2015.02.008.

## Counts

Models 4; tree settings 6 (within-model tuning); RV definitions 1; horizons 1; dev markets 4; confirmation markets 5
(planned); control draws 1,000. Project-wide full-strategy variants: 2 (unchanged). Confirmation set: untouched until §12.

## Amendments

(none)
