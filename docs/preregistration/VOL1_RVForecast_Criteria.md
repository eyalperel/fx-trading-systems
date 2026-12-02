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

### Amendment 1 — data-layer clarifications (Q1-Q4, 9.6), 2026-11-30, before any VOL1 code exists (no RV computed, no data read by VOL1)

Clarifications only: each item fixes a reading that 9.1-9.6 leave open. No model, loss, decision rule, bootstrap or control
changes; nothing is tuned. Decided in the planning chat one item at a time (Q1-b, Q2-c, Q3-a + Q3-s, 9.6 record, Q4-a; user:
as recommended on each), committed before `tools/vol1.py` exists. Labels (a) / (b) / (c) as above.

**A1.1 (Q1-b; 9.3 / 9.4): the price a day's first return starts from.** The first 5-minute return of a day starts from the
last price before the day's first interval, taken from any earlier day whether or not that day counts under 9.5, **provided
that price is stamped no more than 96 h before the day's start** (FX 17:00 New York, BTC 00:00 UTC). If it is older, the day
has no first return: its RV starts at its own first price. Such days are counted and listed per market ("stale reference").
A market's first day has no earlier price and so no first return (reported on its own line, "first day").
- 96 h is a **convention, not sourced**, set before any RV exists.
- (b) Reason: EUR/JPY has no quotes 2017-12-11 .. 2018-01-01 (PROJECT_STATE §7, step D); 9.4 covers "the overnight /
  weekend gap", not a multi-week hole, which would enter one day's RV (and 22 days of HAR inputs) as a single squared return.
- (b, by construction) An FX weekend reference is 48 h old at Monday's day start (Friday 17:00 close, A1.2, to Sunday
  17:00); with a Monday holiday folded into Tuesday (A1.6) 72 h. (b) BTC's longest gap is 32 h (data record).

**A1.2 (Q2-c + Q3-s; 9.1): FX records outside weekday days.** Order of operations on the M1 records returned by
`r1_data.load_m1`:
1. `classify(t, edge="same")` (`BAR_RULE`);
2. every record whose day from step 1 (before holiday folding) is a Saturday or Sunday is **left out of the 5-minute price
   series**;
3. `_fold_holidays` on the remaining records.

Step 2 covers, and the report counts separately: (i) weekend-gap records (Friday 20:00 .. Sunday 17:00 New York; r1_data
drops these already); (ii) Friday records after 17:00:00 and before 20:00, which r1_data puts in a bar of their own dated
Saturday; (iii) a record stamped exactly Sunday 17:00:00, which `classify` with edge "same" dates Sunday (it is neither in the
gap, `< 17:00`, nor "after"). These records are not "dropped days" under 9.5.
- Effect (b, by construction): Monday's first return starts from Friday's 17:00 close (A1.1), so the whole Friday 17:00 ->
  Monday 17:00 move lies inside Monday's RV, as 9.4 ("RV is close-to-close") requires.
- Why step 2 comes before step 3 (b): when 25 December or 1 January falls on a Saturday (2021, 2022), records dated that
  Saturday would otherwise be folded into Monday by `_fold_holidays`.
- (b) `r1_data.daily_bars` docstring: on EUR/USD the 453 records at or after Friday 17:00 are all stamped 17:00:00, so under
  edge "same" they close Friday's day and (ii) may be empty there. (c) VOL1's day calendar differs from the template's Zorro
  bars (`BAR_RULE` "own", which keeps the Saturday bar) only in (ii) and (iii).

**A1.3 (Q3-a; 9.3): interval edges.** Interval k = 1..288 of a day starting at S is **(S + 5(k-1) min, S + 5k min]**: a record
stamped exactly at an interval's end closes that interval, the same reading as `BAR_RULE` edge "same" for the day (the 17:00:00
record closes interval 288). The interval's price is the close of the last record in it; an interval with no record carries the
previous price (9.3).
- (a) `barperiod.htm` states the opposite for Zorro's bars (a record stamped at the bar end belongs to the next bar); (b) R1
  Amendment 1 (R1a run 1) found Zorro's daily bars follow "same". VOL1 follows the measured behaviour at both levels.
- FX: the M1 stamp is the minute's close time ((a) `history.htm`, T6 "UTC timestamp of the close").
- BTC: kline open time in ms (13 digits) or us (16 digits, divided by 1,000; any other length is an error), floored to the
  5-minute grid; the kline closes the interval ending 5 min after the floored open time, and its close is that interval's
  price. (b) The 241 off-grid bars (2018-02-09 09:58:14 .. 02-10 05:58:14) floor without collisions (data record `30ba95b`).

**A1.4 (9.6, record only; no rule change): bid or ask.** (a) Zorro 3.11 manual, `price.htm`: "If not otherwise mentioned, all
prices are ask prices." `history.htm`: candles "usually contain ask prices"; original bid data is to be converted to ask by
adding the spread; T6 `fVal` = "additional data, usually ask-bid spread". (c) The quote side of the free history packages is
not stated per file: VOL1's FX prices are recorded as **ask, taken as the template's series, not verified**. (c) If ask = bid
+ a time-varying spread, spread changes enter the 5-minute returns (most likely near the 17:00 rollover). Report item (not used
by any rule): per FX market and year, the share of records with `fVal != 0` and its median.

**A1.5 Data-layer report items and predictions.** Per market: days built; days dropped under 9.5; stale-reference days and the
first day (A1.1); records left out by A1.2 by kind (i) / (ii) / (iii); folded days (A1.6); `fVal` summary (FX, A1.4); end
date. Predictions (c),
committed with this amendment, before the data layer runs:
- stale-reference days: EUR/JPY >= 1 (the first day after 2018-01-01); EUR/USD 0; AUD/USD 0; BTC 0;
- (ii) Friday-after-17:00 records: EUR/USD 0; AUD/USD and EUR/JPY on under 1% of Fridays;
- (iii) Sunday 17:00:00 records: 0 or nearly 0 per FX market ((b) S4: real EUR/USD 2024 opens Sunday 17:01-17:09 New York);
- folded days (A1.6): about the number of weekday 25 Decembers and 1 Januarys in each market's span (b, calendar count):
  EUR/USD 30, AUD/USD 35, EUR/JPY 23, each +-1 for the first and last file's coverage.

**A1.6 (Q4-a; 9.1 / 9.3 / 9.5): holiday-folded days.** A day that receives a holiday's records under `_fold_holidays` (A1.2
step 3) is built from **n x 288 intervals**: each folded holiday day's 288 intervals (from that day's own 17:00 New York start)
followed by its own 288, in time order. Records left out by A1.2 (the weekend between, e.g. Christmas on a Friday folded into
Monday) are not in any interval; the price carries across them, so the first return after them lies inside the folded day.
The 50% rule (9.5) applies to n x 288. The day's RV is close-to-close from the last close before the earliest folded holiday
(A1.1 applies to that start). Folded days are counted and listed per market.
- (a) 9.1 names holiday folding as a rule of the FX day; (b) R1 Amendment 1 (R1a run 1): Zorro's bars fold 2018-01-01,
  2023-12-25 and 2024-01-01 into the next bar (Monday holidays); (c) folding across a weekend (a Friday holiday) is assumed to
  follow the same rule, not checked against Zorro.
- (c) A folded day holds about one to two days of variance: an outlier target about 1.4 times a year per FX market. Not
  removed (no rule change); visible in the report. BTC has no holidays (9.2).

### Amendment 2 — model clarifications (HAR window start, trees T-1..T-5), 2026-12-01, before any tree code exists and before any model has been run on dev data

Clarifications only: each item fixes a reading that §4 or §7 leaves open. No model, input, grid, loss, decision rule,
bootstrap or control changes; nothing is tuned. Decided in the build chat one item at a time (T-1a, T-2a, T-3a, T-4a, T-5a;
user: as recommended on each). State when decided (b): `tools/vol1.py` holds the data layer, the HAR inputs, B1, B2, H and the
expanding window (commits `475fcf1` .. `be20aa7`), all tested on synthetic data only; no forecast has been computed on any
dev market; the RV CSVs have not been read by any model code and no RV level has been looked at. Labels (a) / (b) / (c) as
above.

**A2.1 (§4; already implemented in `475fcf1`, recorded here): first HAR row.** RV_m(t) is "the mean of the last 22"
available RV; with fewer than 22 available days it is undefined, so a target has a HAR row only when at least 22 available
days precede it. Affects each market's first 22 available days only (training rows; forecasts start at day 1,001, §5). The
same rows serve B1, H and T. B2's recursion runs from the first available day (§4 seed).

**A2.2 (T-1a; §7): inner validation cut by whole dates.** Training rows are sorted by target date (the date `train_cutoff`
uses, §5). The cut date is the target date of the row at position ceil(0.8 n) (0-based) in that order; every row with that
target date or later is validation. A date is never split between inner training and validation. (b) Validation = the
rows from position ceil(0.8 n) on (floor(0.2 n) rows) plus any earlier rows with the cut date (at most 3, with 4 markets).
- (b) Same-date RV across markets share shocks; a split date would put part of one shock on each side.

**A2.3 (T-2a; §7): a market with no inner-training rows.** If a market has no row in the inner training part, its
validation rows are left out of the validation QLIKE (no inner-training mean exists to demean them, and §7 allows no other
mean for tuning). Its rows still enter the final refit on the whole window, demeaned by its whole-window mean (§7). Any
market with >= 1 inner-training row uses that mean. The number of left-out validation rows is recorded per refit.
- (c, from calendar spans only) expected for BTC at the 2018 and 2019 refits, before BTC's own forecasts start (~mid-2020).

**A2.4 (T-3a; §7): s^2 inside early stopping.** At each boosting round, validation QLIKE is computed with s^2 = the
variance (A2.5) of that round's validation residuals r = y - prediction (demeaned log units). (b) Then RV / F =
exp(r - s^2/2), the market mean cancels, and QLIKE = mean[exp(r - s^2/2) - (r - s^2/2) - 1]. The s^2 at the stopped round
of the chosen setting is the trees' s^2 for the year's forecasts (§7). The same rule scores each of the 6 settings.
- (c) s^2 is estimated on the rows it scores, so validation QLIKE is slightly optimistic, equally for all settings.

**A2.5 (T-4a; §7): "variance of the validation residuals".** Centred, divisor n - 1 (`numpy.var(r, ddof=1)`), n = validation
rows scored (A2.3). No bias term is added: a nonzero mean of r is not corrected; it shows in the mean F / RV ratio (§6, V11).

**A2.6 (T-5a; §7): seed, determinism, ties.** `xgboost` parameters passed: `max_depth`, `eta`, `seed = 20261130`,
`nthread = 1`; all others at the defaults of the installed version, which is recorded with every run (3.1.3 at §15).
- Stopped tree count: the round with the lowest validation QLIKE; an improvement must be strictly lower; ties go to the
  earliest round; stop after 50 rounds without improvement or at 1,000 trees.
- Setting: lowest validation QLIKE; ties go to the first setting in grid order (depth 2, 3, 4; within a depth, learning
  rate 0.03 then 0.1).
- A unit test fits twice and requires byte-identical forecasts (§7 "byte-reproducible", checked).
- (c) With default subsampling (none) the seed is expected to have no effect; fixed anyway.

Counts unchanged: models 4; tree settings 6 (within-model tuning); full-strategy variants 2. Confirmation set untouched.

### Amendment 3 — loss, decision-rule and bootstrap clarifications (A3.1-A3.6), 2026-12-01, before any step-3 code exists and before any model has been run on dev data

Clarifications only: each item fixes a reading that §8, §9 or §10 leaves open. No model, input, grid, loss, decision rule,
bootstrap size, seed value or control changes; nothing is tuned. Decided in the build chat one item at a time (A3.1-a,
A3.2-a, A3.3-a, A3.4-a, A3.5-a, A3.6-a; user: as recommended on each), committed before any step-3 code exists. State when
decided (b): `tools/vol1.py` holds the data layer, B1, B2, H, T, the expanding window, `qlike` and the F-b path (commits
`475fcf1` .. `42bfefb`), all tested on synthetic data only; no forecast has been computed on any dev market; the RV CSVs have
not been read by any model code and no RV level has been looked at. Labels (a) / (b) / (c) as above.

**A3.1 (A3.1-a; §8 / §9): the forecast rows.** Every comparison uses one row set per market: all its HAR rows with k >= 1,000
(forecast targets from its day 1,001, §5). Each of B1, B2, H and T must have a finite F > 0 on every one of those rows; if
any does not, the run stops with an error naming the market, the model and the date. No row is dropped for one model or
for all. A unit test plants a NaN forecast and sees the guard fire.
- (b) By construction every model has a forecast there (B1 from 22 available days, B2 from day 1, H and T from the yearly
  fits of `expanding`); a missing one is a bug, which must not shrink the test sample silently.

**A3.2 (A3.2-a; §9): "pooled mean QLIKE" for the better benchmark.** The better benchmark is the one of B1, B2 with the lower
**equal-weight mean over markets of each market's mean QLIKE** over the A3.1 rows: the weighting of D (4 markets on dev, 5 on
confirmation). An exact tie goes to B1 (first in §4 order). Both values are reported with the result, as information.
- (b) The spec defines "pooled" for D as the equal-weight mean over markets (§9). A mean over all market-days weights the
  markets by their number of forecast days and can pick the other benchmark on the same data.
- (c) Only with the weighting of D does §9's reasoning ("picks the harder comparator; it can only make G1 stricter") hold.

**A3.3 (A3.3-a; §10): the date list of the circular resample.** The bootstrap index is the sorted union of all dates on which
at least one market has an A3.1 forecast row (N dates). The daily pooled difference series (mean of the available markets'
differences each date, §10) is defined on exactly these dates. Blocks run along this list; "circular" wraps its last date to
its first. Dates with no forecast in any market are not in the list.
- (b) A block of 22 entries spans about 22 FX trading days before BTC's forecasts start and 22 calendar days after (BTC has
  a forecast every day).

**A3.4 (A3.4-a; §10): a draw in which a market has no resampled forecast date.** Its Dbar_m* is undefined (0 / 0). Such a
draw counts in the p-value's numerator (as a draw with (D* - D) <= D); their number is recorded with the result. A date drawn
more than once counts as many times in each Dbar_m* (bootstrap multiplicity).
- (c, from calendar spans only) BTC's forecasts cover about 30% of the list (start ~mid-2020, A2.3); with ~N / 22 blocks per
  draw the chance of a draw without a BTC date is negligible. The rule only gives the code a defined answer, and can only
  raise p. Prediction (c): 0 such draws on dev and in every control.

**A3.5 (A3.5-a; §10): block length.** L = max(22, ceil(b_cb)), b_cb = column `b_cb` of `arch.bootstrap.optimal_block_length`
on the A3.3 pooled difference series (1-D array in date order). Computed **separately for each comparison** (G1: H vs the
better benchmark; G2: T vs H; likewise C1, C2) on its own difference series, and recorded with its result. The same rule
applies inside every control draw (§11).
- (a) arch documentation (`optimal_block_length`, read 2026-12-01, latest version online): returns a DataFrame with columns
  `b_sb` (stationary bootstrap) and `b_cb` (circular bootstrap); cites Politis and White (2004) and the correction by Patton,
  Politis and White (2009). It does not say whether the lengths are integers.
- (b) Flooring at 22 then rounding up equals rounding up then flooring: the order does not matter.
- Guards: a non-finite b_cb stops the run; a unit test checks that the installed arch (8.0.0 at §15) returns `b_cb`.
- Prediction V7 (22-60 days) applies to G1; the same range is predicted (c) for G2.

**A3.6 (A3.6-a; §10): the draws and the random numbers.** Own numpy code, not arch's bootstrap classes (whose rng call order
is internal to the library). Per comparison: a **fresh** `numpy.random.default_rng(20261130)`; one call
`starts = rng.integers(0, N, size=(10000, ceil(N / L)))`; draw j uses row j: block i covers list positions
(starts[j, i] + 0 .. L - 1) mod N, blocks are concatenated in order and the first N positions kept.
p = (number of draws with (D* - D) <= D, A3.4 draws included) / 10,000 (no +1 correction: §10 "share of draws").
- (b) Worked example (N = 10, L = 4, starts [8, 2, 5]): positions 8 9 0 1 | 2 3 4 5 | 5 6 7 8 -> kept 8 9 0 1 2 3 4 5 5 6.
- Fresh seed per comparison: each p-value reproduces on its own, whatever ran before it.
- The bootstrap seeding inside the controls (2,000 draws, §11) is decided at step 4, not here.
- Tests: the worked example with a stubbed start array; a planted large difference -> p near 0; a zero-mean difference -> p
  roughly uniform; the floor 22 seen to bind; same seed -> byte-identical p; an A3.4 draw seen to count in the numerator.

Counts unchanged: models 4; tree settings 6 (within-model tuning); full-strategy variants 2. Confirmation set untouched.

### Amendment 4 — the mean F / RV report (A4.1), 2026-12-01, before any step-3 code exists and before any model has been run on dev data

Clarification only: fixes a reading that §6 and V11 leave open. No model, loss, decision rule, bootstrap or control changes;
nothing is tuned; the quantity is information and the scoring of V11, not a pass condition. Decided in the build chat
(A4.1-a; user: as recommended). State when decided (b): as Amendment 3 (`26c4fb5`); no step-3 code exists. Labels as above.

**A4.1 (A4.1-a; §6 / V11): "mean F / RV".** Per market and model: mean(F) / mean(RV) over the A3.1 rows. Per model, the
pooled value is the equal-weight mean over markets of the per-market values (the weighting of D and A3.2); **V11 is scored
on the pooled value.** Reported alongside as information only: mean(RV / F) per market and model.
- (b) Worked example: RV = 1, 3 and F = 2, 2: mean F / mean RV = 1.00; the mean of daily F / RV = (2 + 2/3) / 2 = 1.33, a
  bias that is not there (low-RV days in the denominator).
- (c) RV's right skew would make the daily-ratio reading systematically high on real data.

Counts unchanged: models 4; tree settings 6 (within-model tuning); full-strategy variants 2. Confirmation set untouched.

### Amendment 5 — the % QLIKE improvement (A5.1), 2026-12-01, before any §9 code exists and before any model has been run on dev data

Clarification only: fixes a reading that §9 (R-a) and V10 leave open. No model, loss, decision rule, bootstrap or control
changes; nothing is tuned; the quantity is information and the scoring of V10, not a pass condition. Decided in the build
chat (A5.1-a; user: as recommended). State when decided (b): step 3.1 committed (`ed265e9`: A3.1 rows, daily QLIKE, A4.1);
no §9 or §10 code exists; no forecast computed on any dev market. Labels as above.

**A5.1 (A5.1-a; §9 R-a / V10): "% QLIKE improvement".** For a comparison A vs B: 100 x D / Bbar, D as §9 and Bbar = the
equal-weight mean over markets of B's mean QLIKE over the A3.1 rows (the weighting of A3.2). Negative = A better. Reported
for G1, G2 (and C1, C2); **V10's "within +-2%" is scored on it.** Never a pass condition (R-a).
- (b) Worked example: B 0.20, 0.40 and A 0.18, 0.39 on two markets: D = -0.015, Bbar = 0.30, -5.00%; the mean of the
  per-market percentages would be (-10% - 2.5%) / 2 = -6.25%.

Counts unchanged: models 4; tree settings 6 (within-model tuning); full-strategy variants 2. Confirmation set untouched.

### Amendment 6 — correction of A3.5's column name (A6.1), 2026-12-01, before any model has been run on dev data

Correction only: A3.5 names the wrong column label; the rule is unchanged. No model, loss, decision rule, bootstrap or
control changes; nothing is tuned. Decided in the build chat (A6.1-a; user: as recommended). State when decided (b): step
3.3 code written but not committed; the suite on the user's machine failed 2 arch tests (below); no forecast computed on
any dev market. Labels as above.

**A6.1 (A6.1-a; A3.5): the circular-bootstrap column of `optimal_block_length`.** L = max(22, ceil(b)), b = column
**`circular`** of `arch.bootstrap.optimal_block_length` (arch 8.0.0). Everything else in A3.5 stands. The unit test checks
that the returned columns are exactly `stationary`, `circular` (in that order), so a rename fails loudly.
- (b) Installed arch 8.0.0 returns columns `['stationary', 'circular']` (suite run 2026-12-01: `KeyError: 'b_cb'`).
- (a) The online documentation's "Returns" text names the two lengths b_sb (stationary bootstrap) and b_cb (circular
  bootstrap), in that order; A3.5 took these descriptive names for the column labels without checking the installed
  version. (b) Same quantities, same order: `circular` is the length A3.5 means.
- The column is selected by name, never by position.

Counts unchanged: models 4; tree settings 6 (within-model tuning); full-strategy variants 2. Confirmation set untouched.

### Amendment 7 — control readings (A7.1-A7.9), 2026-12-01, before any step-4 code exists and before any model has been run on dev data

Clarifications only: each item fixes a reading that §11 (or A3.6, which left the control seeding to step 4) leaves open. No
model, input, grid, loss, decision rule, bootstrap size, arm, Delta value, pass bound or seed value of §10 / §11 changes;
nothing is tuned. Decided in the build chat (A7.1-a one item at a time; A7.2-A7.9 put to the user together, each with a
recommendation, at the user's request to move faster; user: as recommended on each), committed before any step-4 code
exists. State when decided (b): step 3 PASS on unit tests (`4bf3ea2`); `tools/vol1.py` holds the data layer, B1, B2, H, T,
the expanding window, QLIKE, §9 and §10 (synthetic data only); no forecast has been computed on any dev market; no step-4
code exists; the `rv` column of the RV CSVs has not been read by any model or control code and no RV level has been looked
at. Labels (a) / (b) / (c) as above.

**A7.1 (A7.1-a; §11 "real calendars ... dropped days included"): which days are simulated.** Every row of each market's
real `VOL1_RV_<market>.csv` (data run 2), with its real date, is simulated, including rows with `counts = 0` (9.5-dropped).
The simulated series then passes through the unchanged `available()` with the real `counts` flag, so dropped rows are
simulated and then removed exactly as in the real run. Calendar days with no row (weekends, data holes, missing holidays)
are not simulated. The calendar is read from the `ymd` and `counts` columns only.
- (b) Dev rows with `counts = 0`: EUR/USD 4, AUD/USD 6, EUR/JPY 3, BTC 1 (data run 2).
- (c) Simulating only counted days would remove the gaps the pipeline meets on real data; simulating every weekday would
  add days the real data do not have.

**A7.2 (A7.2-a; §11 "288 simulated 5-minute returns per day"): inside a day.** For a row with planted daily variance
sigma^2(t): 288 returns drawn independent normal, mean 0, variance sigma^2(t) / 288; RV(t) = sum of their squares. No
intraday pattern, no microstructure noise, no separate overnight return (the 288 cover the day close-to-close). Folded rows
(n_seg > 1, A1.6) also get 288 returns.
- (b) All 7 folded rows on dev have `counts = 0` (data run 2), so they never reach the pipeline.
- (b) RV(t) = sigma^2(t) x chi^2_288 / 288: coefficient of variation sqrt(2 / 288) = 0.083; variance of ln RV about this
  noise about 2 / 288 = 0.007.

**A7.3 (A7.3-a; §11 C-G1-power / C-G2-null / C-G2-ladder): the planted log-HAR process.** ln sigma^2(t+1) = a_m + b_d x_d(t)
+ b_w x_w(t) + b_m x_m(t) + e, e independent normal, mean 0, variance s^2; a_m, b, s^2 = the A7.5 pooled fit (the ladder
changes b_d only, A7.8). x(t) is computed by `har_rows`' definition from the simulated RV of the **available** days up to t
(9.5, "HAR averages use the last available days"), so the planted truth has the tested model's form. A `counts = 0` row gets
sigma^2 and an RV from the recursion and is then removed by `available()` (A7.1); it is never an input. Start: each
market's first 22 rows (before its first HAR row) have sigma^2 = its dev mean RV (A7.5). No adjustment of s^2 for the RV
noise of A7.2 ((c) small next to a log-HAR residual variance; the fitted s^2 also contains real RV noise).
- Guard: b_d + b_w + b_m >= 1 (non-stationary) stops the simulator; a unit test plants it and sees the guard fire. Under
  the ladder the guard uses the larger of b_d +- Delta / 2.
- C-G1-null (A7.2 with sigma^2(t) = the market's dev mean RV on every row) needs no recursion.

**A7.4 (A7.4-a; §11 silent): across markets.** Each market draws its own independent shocks (returns and e). No
cross-market correlation is planted: it would be a further quantity calibrated on dev data, which §11 does not define.
- (c) Limitation, stated in the controls report: the controls do not test how the date bootstrap (§10) handles common
  shocks across markets.

**A7.5 (A7.5-a; §11 "calibration of a control"): what is computed from real RV, when, and what is looked at.** One script,
run once, after this amendment and the simulator's tests are committed and before the control runner. It checks each RV
CSV's sha256 against the data run 2 prefixes (EURUSD `19abca9818af5b6a`, AUDUSD `875548da8c567a47`, EURJPY
`89c66ae62d633d36`, BTCUSDT `0bdd1ad40467b8fb`; a mismatch stops it), then computes on the `available()` series:
1. per market, dev mean RV = mean of RV over all its available days (C-G1-null level; A7.3 start);
2. the pooled HAR fit (`har_fit`, §6: one intercept per market, shared slopes, s^2 with divisor n - p) on all HAR rows of
   all 4 markets, all dates (§11 "fitted on all dev data");
3. per market, the A7.8 threshold.
It writes one JSON (values, CSV hashes, code commit) committed to the repo, and prints only "written" + the JSON's sha256.
**No value is read by anyone before the controls report**, which publishes them.
- (c) No rule is left to choose from these values; keeping them unread keeps every later real-run prediction free of
  them. Any prediction made after they are read is labelled so.
- (b) This is the first read of real RV levels by any VOL1 code; it is calibration of a control (§11), not tuning of a
  tested model.

**A7.6 (A7.6-a; §11 "200 draws per arm", Counts "control draws 1,000"): draw structure.** 1,000 simulated paths:
C-G1-null 200 (G1); log-HAR 200, **shared** by C-G1-power (G1 on each path) and C-G2-null (G2 on the same paths, run whether
or not G1 passes); C-G2-ladder 200 per Delta x 3 (G2 only).
- (b) 200 + 200 + 3 x 200 = 1,000, the criteria's Counts line; §11 states C-G2-null uses the "same log-HAR process".
- (c) HANDOFF_VOL1's "4 x 200" was a slip; the criteria win.

**A7.7 (A7.7-a; §11 seeds, A3.6 "decided at step 4"): random numbers.**
- Simulation: one `numpy.random.default_rng(20261201)` for all paths, consumed in the fixed order: arms C-G1-null, log-HAR,
  ladder Delta 0.10, 0.20, 0.40; within an arm, paths 0..199; within a path, markets in sorted order (AUDUSD, BTCUSDT,
  EURJPY, EURUSD); within a market, rows in date order (for each row: e if the arm has one, then its 288 returns).
- Bootstrap inside a control: **2,000 draws** (§11), A3.6's procedure with its own generator per comparison and path:
  `numpy.random.default_rng([20261130, arm, path, comparison])`, arm = 0..4 in the order above, path = 0..199, comparison
  = 1 (G1), 2 (G2).
- (c) Reusing a fresh `default_rng(20261130)` on every path would give every path the same block starts, so the
  bootstrap's own random error would be common to all 200 paths of an arm; independent generators make the pass rate
  measure the whole procedure. The real run keeps A3.6 unchanged.
- Test: the same (arm, path, comparison) gives a byte-identical p.

**A7.8 (A7.8-a; §11 C-G2-ladder "x_d above its training median"): the threshold.** Per market, a fixed constant c_m = the
median of the **real** x_d over the HAR rows of the market's first 1,000 available days (its §5 training window), computed
in the A7.5 calibration and applied on every row of every ladder path. Planted slope: b_d + Delta / 2 if x_d(t) > c_m,
b_d - Delta / 2 otherwise (x_d = c_m takes the lower slope); a_m, b_w, b_m, s^2 unchanged.
- (c) A median taken from the simulated path itself would be circular (the threshold shapes the days it is computed from);
  the real training median is fixed before any simulation.

**A7.9 (A7.9-a; §11 "pass"): what counts as a pass.** G1 arms: the §9 rule as `gates()` applies it (p < 0.05 and Dbar_m < 0
on >= 3 of 4 markets; H vs the better benchmark). G2 arms: the same rule for T vs H. Bounds as §11. Recorded per path and
comparison: p, each Dbar_m, D, L (A3.5 / A6.1), the better benchmark (G1), the A3.4 count, T's chosen setting, tree count
and s^2 per refit. Any exception on any path stops the run; no path is skipped or replaced.

Counts unchanged: models 4; tree settings 6 (within-model tuning); control draws 1,000; full-strategy variants 2.
Confirmation set untouched.

### Amendment 8 — the ladder's planted form (A8.1), 2026-12-01, before any step-4 code is committed and before any real RV is read by VOL1 code

Correction of a control (§11: the method of a control may be corrected by dated amendment before the real read). Replaces
§11's C-G2-ladder slope rule as A7.8 implements it, and A7.3's ladder guard. Unchanged: the arm, the 3 Delta values, 200
paths each, the threshold c_m (A7.8), the 90% bound, every model, rule, bootstrap and seed. Decided in the build chat
(A8.1-a; user: as recommended). State when decided (b): Amendment 7 committed (`aaa2f26`); simulator code written in the
workspace, not committed; its tests run on synthetic numbers only; no calibration run; **no real RV read by any VOL1 code**;
nothing chosen from data. Labels as above.

**A8.1 (A8.1-a): the shifted kink.** On a ladder path, with c_m the A7.8 threshold:
ln sigma^2(t+1) = a_m + b_d x_d - Delta (x_d - c_m) 1[x_d <= c_m] + b_w x_w + b_m x_m + e.
Above c_m the slope of x_d is b_d (the fitted value); at or below c_m it is b_d - Delta. The slope gap is Delta, as §11
states; the pair is centred on b_d - Delta / 2 instead of b_d. The A7.3 guard for every arm is b_d + b_w + b_m < 1.
- (b) Why §11's centred form cannot stand, synthetic runs 2026-12-01 (slopes 0.40, 0.35, 0.20; s^2 0.25; 20,000 days):
  read on raw x_d ("level"), a slope change is a jump of Delta |c_m| in ln sigma^2 at the threshold (Delta 0.20, c_m -11:
  2.2), and the process depends on the units of RV (Delta 0.20 stationary in raw units, explodes with RV x 1e4); read on
  x_d - c_m ("kink", centred), the upper regime's slope sum is the fitted sum + Delta / 2 and the process explodes at every
  rung, Delta 0.10 included (days 4,041 / 330 / 161).
- (b) Same runs, shifted kink: stationary at slope sums 0.95 and 0.98 for Delta 0.10, 0.20, 0.40; identical in raw and
  x 1e4 units; continuous at c_m.
- (c) The fitted slope sum of the dev data is unknown (not looked at); log-HAR slope sums near 1 are common (recalled, not
  checked), so the centred form risked an arm with no runnable rung. The choice is made before any real RV is read.
- (c) What the arm now plants: below its training median, variance reverts faster (less persistence); above, the fitted
  process. V5's prediction is unchanged and is scored on this arm.

Counts unchanged: models 4; tree settings 6 (within-model tuning); control draws 1,000; full-strategy variants 2.
Confirmation set untouched.

### Amendment 9 — C-G1-null's planted truth (A9.1), 2026-12-01, before any real RV is read by VOL1 code

Correction of a control (§11: a control's method may be corrected by dated amendment before the real read). Replaces
§11's C-G1-null planted truth (constant daily variance). Unchanged: the arm's gate (G1), 200 paths, the bound (pass count
<= 18 of 200), 288 returns per day, the calendars, every model, rule, bootstrap and seed (A7.7 order: this arm draws one
row's 288 returns at a time, as before). Decided in the build chat (A9.1-a; user: as recommended). State when decided (b):
Amendments 7-8 committed (`aaa2f26`, `efe53ab`); simulator committed (`fdb4326`); control runner written in the
workspace, not committed; **no real RV read by any VOL1 code**; nothing chosen from data. Labels as above.

**A9.1 (A9.1-a): EWMA truth.** On a C-G1-null path each market's planted variance follows B2's recursion: sigma^2 = the
market's dev mean RV (A7.5) up to and including its first available row; after each **available** row t,
sigma^2 <- 0.94 sigma^2 + 0.06 RV(t) (lambda as §4); a `counts = 0` row gets the current sigma^2 and does not update it (as
B2 steps over dropped days, §4 / 9.5). So B2's forecast is the planted conditional variance, apart from its seed
(weight 0.94^k, 1.3e-27 at k = 1,000).
- (b) Why §11's constant variance is not a null for G1, toy dry run 2026-12-01 (synthetic calendars, placeholder level,
  about 1,500 forecast rows per market, 20 paths, block length stand-in 25): G1 passed 20 of 20, H better than the better
  benchmark by 1.7-3.7% (median -2.9%); H's fitted slopes near 0. (c) Under constant variance the best forecast is the
  constant; H estimates it from thousands of pooled days, B1 / B2 from about 22 / 30, so H has a real precision
  advantage: the arm plants an effect for H, and would fail its bound for that reason.
- (b) Same toy setup with the EWMA truth: 0 of 20 passes; H worse than the better benchmark (median +1.3%), lowest p 0.24;
  better benchmark B2 on 19 of 20.
- (c) As in C-G2-null (where H, the comparator, is the truth), the tested model is truly worse in this arm: both null arms
  check that a gate does not pass when there is nothing to find; neither measures the exact 5% size at a tie. Stated in the
  controls report. V2 (2-6%) is kept as committed and scored as is; a pass rate near 0% is expected (c).

Counts unchanged: models 4; tree settings 6 (within-model tuning); control draws 1,000; full-strategy variants 2.
Confirmation set untouched.

### Amendment 10 — ladder extension (A10.1), 2026-12-02, after the controls run and before the real read

Extension required by §11 ("If the ladder misses 90%, it is extended by amendment before the read"). Decided in the build
chat (A10.1-a; user: as recommended). State when decided (b): controls run complete (1,000 paths, code `5382267`,
calibration sha256 `3ca9622a...`, results `analysis/vol1/results/VOL1_controls_run.jsonl`): C-G1-null 0 / 200, C-G1-power
200 / 200, C-G2-null 0 / 200 (all three bounds met); ladder pass rate 0% (Delta 0.10), 0% (0.20), 31.5% (0.40): no rung
reached 90%. No real-run forecast exists; the real read has not started. Labels as above.

**A10.1 (A10.1-a): one rung, Delta 0.80, then stop.** One more C-G2-ladder rung, Delta = 0.80 (the ladder's doubling),
200 paths, G2 only, A8.1 form, everything else as A7. It is arm index 5, appended after the 1,000 paths on the **same**
generator `default_rng(20261201)` (A7.7 order continues: the rerun re-simulates the 1,000 paths, checks their hashes,
then simulates and runs the new 200); bootstrap seeds `[20261130, 5, path, 2]`. Detection bound = smallest Delta in
{0.10, 0.20, 0.40, 0.80} with pass rate >= 90%; if 0.80 also misses, the bound is "unreached at 0.80" and **the ladder is
not extended again**.
- (c) 0.60 and 0.80 would locate the bound more finely; the difference does not change any decision of this study, so the
  cheaper single rung is used. The stop rule keeps the extension from becoming an open search.
- (c) What the run already shows (b, above): G2 has low power against this nonlinearity; on the real data a G2 fail will
  mean only that no effect of this kind smaller than the bound could have been seen. Stated in the controls report.
- Prediction (c), committed here: Delta 0.80 pass rate >= 90% (75%).

Counts: control draws 1,000 + 200 = 1,200 (was 1,000); models 4; tree settings 6 (within-model tuning); full-strategy
variants 2. Confirmation set untouched.

### Amendment 11 — the two 'secondary' sources read (A11.1-A11.2), 2026-12-02, before any real-run code exists and before the real read

Source record only (§4, §8, §15 "labels stay 'secondary' ... to be read before the read-1 report cites them as (a)"). No
model, loss, decision rule, bootstrap, control or prediction changes; nothing is tuned. Decided in the build chat (Stage C
item 13). State when recorded (b): controls PASS (Amendment 10, detection bound Delta 0.80); calibration values published;
no `real` code exists; no model has been run on real RV. Both texts were read through a text extraction of the full PDF
(page numbers as printed), not from page images. Labels as above.

**A11.1 (§4 B2): RiskMetrics lambda = 0.94.** J.P. Morgan / Reuters (1996), *RiskMetrics — Technical Document*, 4th ed.
- (a) §5.3.2 (p. 97) names one decay factor for the daily data set, 0.94, and one for the monthly, 0.97; §5.3.2.2
  (p. 100) and Table 5.9 (p. 100) restate 0.94 for 1-day forecasts.
- (a) The recursion is applied to squared returns with the daily mean set to zero (eq. [5.23], p. 89; §5.3, pp. 92-93).
- (a) How it was chosen (pp. 98-100, eqs. [5.30]-[5.35]): per series, the factor minimising the RMSE of the one-day
  variance forecast; the published 0.94 is a weighted average of those per-series optima over several hundred series (the
  text says 450 on p. 97 and 480 on p. 99).
- (b) B2's recursion (§4) has the same form with RV(t) in place of r^2(t). The label of §4's citation changes from
  "secondary" to (a), p. 97 / p. 100.
- (c) 0.94 was set for squared daily returns under a squared-error criterion, not for RV under QLIKE: B2 is the
  conventional fixed benchmark, not one tuned to this target (as §4 already says, the RV application is our adaptation).

**A11.2 (§8): QLIKE in Patton (2011).** Patton, A. J. (2011), *Journal of Econometrics* 160(1), 246-256.
- (a) Proposition 1, eq. (23): necessary and sufficient form of a loss whose ranking of forecasts is robust to noise in a
  conditionally unbiased volatility proxy. Section 2.1: MSE (eq. (5)) is robust. QLIKE is defined in eq. (6) as
  L = log h + sigma-hat^2 / h. Proposition 4, eq. (24): the robust homogeneous family; b = 0 gives MSE, b = -2 gives QLIKE,
  up to additive and multiplicative constants. Proposition 2: QLIKE is the only robust loss that depends on the forecast
  only through sigma-hat^2 / h.
- (b) §8's QLIKE(t) = RV/F - ln(RV/F) - 1 equals the paper's eq. (6) minus (ln RV + 1), a term that does not depend on the
  forecast. So for any two forecasts the daily difference QLIKE_A - QLIKE_B is identical in both forms: Dbar_m, D, the
  bootstrap p and the G1 / G2 verdicts do not depend on the choice. **A5.1's % improvement (100 D / Bbar) does**, because
  Bbar is a level; it stays defined on §8's form (unchanged).
- (b) The §8 citation changes from "abstract + secondary" to (a), Prop. 1 / Prop. 4 / eq. (6), (24).
- (c) The robustness result needs the proxy to be conditionally unbiased for the target. Our target is RV itself (§2),
  so the forecasts are scored against the quantity they forecast; the result matters for reading the gain as a gain in
  forecasting latent variance, which this study does not claim.

Counts unchanged: models 4; tree settings 6 (within-model tuning); control draws 1,200; full-strategy variants 2.
Confirmation set untouched.

### Amendment 12 — the real run's order and guards (A12.1-A12.2), 2026-12-02, before any real-run code exists and before the real read

Clarifications only: each item fixes a reading §9 / §13 leave open or adds a procedural guard. No model, input, grid, loss,
decision rule, bootstrap size, seed or prediction changes; nothing is tuned. Decided in the build chat (A12.1-a, A12.2-a;
user: as recommended). State when decided (b): Amendment 11 committed (`a1ce942`); controls PASS (detection bound Delta
0.80); calibration values published; no `real` code exists; **no model has been run on real RV**. Labels as above.

**A12.1 (A12.1-a; §9 "G2 (only if G1 passes)"): when T is computed.** The real run computes B1, B2 and H, aligns them
(A3.1) and runs G1 first. **T is fitted and forecast only if G1 passes**; then T joins the aligned rows (A3.1 applies to it
unchanged) and G2 runs. If G1 fails, no T forecast exists and nothing about T is reported (V10 and V11's T part are then
recorded "not reached").
- (c) Fitting T first and skipping G2 would leave T's forecasts on disk after a G1 fail: numbers of an untested comparison
  that could still be looked at. The order costs nothing (T is fitted once either way when G1 passes).
- Unchanged: each comparison's own block length (A3.5) and fresh `default_rng(20261130)` (A3.6), 10,000 draws (§10).

**A12.2 (A12.2-a; §14 "committed before any run", §13 one read): guards of the one real run.**
1. The four RV CSVs' sha256 must start with the data run 2 prefixes (as A7.5); a mismatch stops the run.
2. `--record <path>`: the real-run prediction record must be tracked by git with no uncommitted change; otherwise the run
   refuses to start. Its sha256 and the HEAD commit are written into the output header.
3. If the output JSON already exists the run refuses: there is no silent second run (a rerun needs a dated amendment
   stating why).
Each guard has a unit test that plants the failure and sees it fire.

Counts unchanged: models 4; tree settings 6 (within-model tuning); control draws 1,200; full-strategy variants 2.
Confirmation set untouched.

### Amendment 13 — FREEZE: system H (A13.1-A13.5), 2026-12-02, after the dev read and before any confirmation data exist on disk

The dated freeze amendment of §12. Fixes what is frozen and the readings §12 leaves open for C1. No dev rule, model or
result changes. Decided in the build chat (Decision: Stage D before N9; A13.1-a .. A13.5-a; user: as recommended). State
when decided (b): real run 1 complete and committed (`9ec5796`: G1 PASS, G2 FAIL -> frozen H, §13); FINDINGS5 `cee77d5`;
**no file of GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD on disk** (A1, §15; to be re-checked at item 18); `FREEZE_HASH`
is `None`. Labels as above.

**A13.1 (A13.1-a): what is frozen.** System H exactly as run 1 used it: the 22 yearly pooled log-HAR fits (years
2005-2026: slopes b, dev intercepts a, s^2) **read from `analysis/vol1/results/VOL1_real_run.json`** (`9ec5796`, sha256
`5a2e582440b8ae40863d78f82f80f0a8f61e193532557eb6df91fba897418555`; a mismatch stops the confirmation run), not refitted.
Unchanged code paths: `har_rows` (inputs), `forecast_H` (F = exp(a + b.x + s^2 / 2)), `confirm_level` (§12 F-b: each
confirmation market's intercept = mean(y - b.x) over its own rows with t1 before 1 January of the forecast year), `align`,
`qlike`, §9 / §10 as A3 / A5 / A6. T is not frozen (G2 failed; C2 does not run).
- (b) Reading the stored fits and refitting give the same numbers (the run-1 check reproduced the 2020 fit exactly);
  reading them removes any dependence on the dev CSVs at confirmation time.
- A confirmation forecast year with no stored dev fit (before 2005 or after 2026) stops the run (`confirm_forecasts`
  raises); (c) not expected: forecasts start after each major's own first 1,000 available days.

**A13.2 (A13.2-a): the freeze hash.** `FREEZE_HASH` = the commit that adds this amendment. A commit cannot contain its own
hash, so it is written into `tools/vol1.py` by the **next** commit (code only: the constant, `FX_YEARS` for the majors per
A13.3, and the test that asserted `FREEZE_HASH is None`, replaced by one asserting the recorded value). Every confirmation
call passes that hash (`check_market`); the guard tests keep planting a wrong or missing hash and seeing it fire.

**A13.3 (A13.3-a): confirmation data.** Item 18: the Zorro free M1 packages' file lists are checked first; if fewer than 4
of the 5 majors are present, K-b is revisited by amendment before any download (§12). Then every year file present for
each major is used (as the dev pairs: "files on disk"), built by the unchanged data layer (§3, Amendment 1: 17:00 New York
days, 9.5 coverage, 9.8 guards, G0-a). The data report and the RV CSVs' sha256 are committed before C1's predictions; the
C1 run checks those hashes (as A12.2 guard 1).

**A13.4 (A13.4-a): the C1 comparison.** As §12 / 11c: B1, B2 computed on the confirmation markets; the better benchmark
chosen on confirmation data by A3.2; C1 = H (F-b) vs it; A3.1 rows (forecasts from each major's day 1,001); D pooled with
equal weights over the markets; circular block bootstrap over the union of dates, **10,000 draws, fresh
`default_rng(20261130)`**, L = max(22, ceil(Politis-White circular)); pass iff p < 0.05 and Dbar_m < 0 on **>= 4 of 5**.
- Reading fixed now: a major present in the files but with **fewer than 1,001 available days** has no forecast row and is
  left out of C1. **If 4 majors remain, the pass needs Dbar_m < 0 on 4 of 4** (the same count of agreeing markets as
  "4 of 5"; (c) applying §9's 3 of 4 would loosen the confirmation bar after the dev read). Fewer than 4 usable majors:
  no C1 run; K-b revisited by amendment.

**A13.5 (A13.5-a): the one confirmation run.** Same guards as A12.2: C1 predictions committed (tracked, unmodified) before
the run; the frozen-fit JSON and the confirmation CSV hashes checked; output must not exist (no second run). One run,
reported whichever way (§12). Outcome mapping (§13, 11c): **C1 passes** -> H recorded "confirmed on 5 held-out majors";
**C1 fails** -> recorded "H's dev gain did not confirm"; nothing is refitted or retried either way.

Counts unchanged: models 4 (frozen: H); real dev runs 1; control draws 1,200; full-strategy variants 2. Confirmation set:
**first planned use opens with item 18**; still untouched at this commit.

### Amendment 14 — confirmation data: sources, NZD/USD gap, extraction (A14.1-A14.3), 2026-12-02, before any confirmation price is on disk

Readings A13.3 leaves open, found in the item-18 file lists (`analysis/vol1/VOL1_majors_filelists.txt`, read by
`tools/zip_list_remote.py` from the archives' central directories only: member names, sizes, dates; no price read). No
rule of §3, §9, §10 or Amendment 13 changes. Decided in the build chat (A14.1-a, A14.2-a, A14.3; user: as recommended).
State (b): freeze `d636862`; 5 of 5 majors present; GBP/USD, USD/JPY, USD/CHF, USD/CAD 2002-2026 in the main packages
(`history_2002/2010/2020.zip`); NZD/USD only in Forex-28 (`history_28.zip`): 2010-2022, 2025, 2026 (2026 file 420 kB);
USD/CHF and USD/CAD 2020 also in Forex-28 with other sizes (11,808,768 / 11,848,096 vs 11,820,064 / 11,873,152 bytes,
dated 2025-06-08 vs 2021-01-25). Labels as above.

**A14.1 (A14.1-a): one source per market.** GBP/USD, USD/JPY, USD/CHF, USD/CAD from the main packages only; NZD/USD from
Forex-28 only. The Forex-28 copies of USDCHF_2020 / USDCAD_2020 are not used and not read. (c) Keeps one export per
market, as for the dev pairs EUR/USD and AUD/USD (main packages); the newer copies may be re-exports, which would splice
two exports into one series.

**A14.2 (A14.2-a): NZD/USD's 2023-2024 gap: rules unchanged.** The missing days are listed by the data layer (9.8);
the first day after the gap has no first return if its reference price is older than 96 h (A1.1); HAR inputs use the last
available days (9.5), so the first forecasts after the gap use 2022 levels; those rows stay in C1 (A3.1: no row dropped).
(c) NZD/USD keeps more than 1,001 available days (A13.4); restarting the inputs after the gap would be a new rule made for
one confirmation market after its file list was seen.

**A14.3: extraction.** `python tools/zip_list_remote.py extract --dest C:/Zorro/History --manifest
analysis/vol1/VOL1_majors_manifest.csv`: HTTP Range reads of the 115 selected members only (4 x 25 + 15); before any write
it checks that each major's selected years equal `vol1.FX_YEARS` exactly once and that no destination file exists (dev
files never overwritten); each member is CRC-checked while read (zipfile), written to `.part`, then renamed; the manifest
(file, archive, member, bytes, zip date, sha256) is committed before the data layer runs. Guards seen to fire in
`tools/tests/test_zip_list_remote.py` (missing / extra year, existing destination, corrupt member, short range read).

Counts unchanged. Confirmation set: files listed, no price read at this commit.

### Amendment 15 — conflicting repeated M1 records (A15.1), 2026-12-02, after confirmation data attempt 1 stopped and before any confirmation RV is read

Found at item 19 (b): the data build stopped on USD/JPY (`r1_data.load_m1`: "2 repeated records differ from the kept record
with the same time"); GBP/USD had built (days only printed). A record check over the 5 majors' raw M1 files (no RV
computed): of about 111,000 repeated records dropped, **6 conflict** with the kept record of the same minute: USD/JPY
2016-08-31 00:46 (open only), 2016-09-02 01:54 (high and close, 103.381 vs 103.380); USD/CHF 2020-01-14 23:22,
2022-06-28 03:03; USD/CAD 2016-07-28 00:46 (none in the close); NZD/USD 2016-09-02 01:52 (close). GBP/USD 0. The dev
pairs had none (their builds passed the same check). Decided in the build chat (A15.1-a; user: as recommended). Labels as
above.

**A15.1 (A15.1-a): keep the first, and require the choice not to matter.** For VOL1's data build only, a conflicting
repeat no longer stops `load_m1`; the record the existing order keeps (the first with that time) is used and every conflict
is listed in the data report (time, both records). **Guard:** the build recomputes the market's daily table with every
conflicting repeat substituted for its kept record (same close clipping as `load_m1`) and requires every day's `counts` and
`rv` to be **bitwise identical**; any difference stops the build. `load_m1`'s default (raise) is unchanged for every other
tool. The guard's test plants a conflict in a close at an interval end and sees it fire.
- (b) RV uses only each 5-minute interval's last close (9.3, A1.3); a conflict in open / high / low, or in a close that is
  not the last record of its interval, cannot change RV.
- (c) Alternatives not taken: treating the minute as missing (changes data for no gain), averaging (a price neither record
  holds).

Counts unchanged. Confirmation set: raw records inspected for the 6 conflicts only; no RV read.
