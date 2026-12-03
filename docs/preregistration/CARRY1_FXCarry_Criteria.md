# CARRY1 — Per-pair FX carry, volatility-scaled by H: pre-registered criteria

**Date:** 2026-12-03. **Branch:** `carry1-prereg` (from `main` `b51345b`; N10 record `5a7b15e`).
**Decided in the planning chat, one point at a time, each "as recommended" by the user.**
Labels: (a) the source states, (b) measured, (c) inference. Open readings (§12) are settled by dated amendments
**before** the code that depends on them; nothing here is changed after a read.

## 1. Purpose

Decision N10: the project found no directional price-timing edge on the dev set (FINDINGS 1-4) and has a confirmed
volatility forecaster H (VOL1, FINDINGS5). CARRY1 asks whether a premium that does not depend on timing price,
per-pair FX carry, earns a return net of costs on the dev pairs when sized by H (G1), and whether sizing by H beats
sizing by EWMA (G2). (c) A carry rule departs from NNFX's direction-agnostic design: a framework change, recorded as one
(`docs/research/Swap_Cost_Modelling_Open.md`).

## 2. Rates (decision 1: R-a)

- Signal and accrual: OECD Main Economic Indicators, 3-month interbank rate, monthly, via FRED, series
  `IR3TIB01<cc>M156N` for USD, EUR (euro area 19), JPY, AUD; confirmation adds GBP, CHF, CAD, NZD
  (`docs/research/N10_CarryDataCheck.md`).
- Cross-check only: BIS central bank policy rates, daily (WS_CBPOL), with its documented breaks (JP no-policy periods,
  EA MRO vs deposit rate, CH 2019). Not used in any gate.
- Downloaded once, after this file is committed; vintage date and sha256 recorded (O3).

## 3. Signal (decision 3: S-a, L-2)

- Pair B/Q: differential d_m = r_B - r_Q (month-m OECD averages, % per year).
- Direction on every day of month m: sign(d_{m-2}) (long the higher-yielding currency). L-2: the month m-2 value is
  certainly published by the start of month m (b: FRED's JP table updated 2026-03-16 ended at 2026-02).
- d_{m-2} = 0 exactly: flat (O4 if it occurs).
- No size information from |d| (S-b not taken).

## 4. Scaling and arms (decision 4: V1-a, V2, V3)

- Window: each pair's VOL1 out-of-sample forecast dates only (b): AUD/USD 2005-11-10 .. 2026-05-29 (5,325 days),
  EUR/USD 2008-11-12 .. 2026-05-29 (4,547), EUR/JPY 2013-11-06 .. 2026-01-15 (3,146),
  `analysis/vol1/results/VOL1_real_forecasts.csv`. (c) Only AUD/USD contains the 2008 unwind; stated in the write-up.
- Arms, all on the same dates:
  - **AH**: scaled by frozen H (`F_H`), primary (G1).
  - **AE**: scaled by EWMA 0.94 (`F_B2`), comparator (G2).
  - **AU**: constant notional, descriptive only, no gate.
- Weight for target day t: w_t = TARGET / sqrt(252 F_t), F_t the forecast of day t's RV made at the close of t-1;
  TARGET = 0.10 per year per pair; |w| capped at CAP = 4 (equity notional); AU: w = 1. Named constants.
- Rebalanced every day at 17:00 New York (VOL1 day boundary), costs on turnover. H is not changed, refitted or
  extended (V1-b not taken).

## 5. Returns and costs (decision 5: K1-a, K2-a)

- Daily net return per pair and arm = w_t x (sign x spot return_t + accrual_t) - spread cost_t, as a fraction of
  notional (exact definitions: O1, O2).
- **Spread (K1-a):** asset-list spread (`config/assets/AssetsNNFX_FX.csv`), charged on |w_t - w_{t-1}| (and on the full
  |w| at a sign flip); verdict at spread x2, x1 reported.
- **Swap (K2-a):** accrual_t = (sign x d_m - MARKUP) x (calendar days covered by day t) / 365, d_m the current month's
  value (realised income, not a signal). MARKUP = the largest implied markup among the 3 dev pairs from the asset list's
  RollLong / RollShort, by m = -(RL + RS) / 2 in % per year after the unit conversion settled in O5 (c, before O5:
  ~0.86% per year, EUR/USD). One constant for every pair and year. Gross (MARKUP = 0) reported. (c) 2025 markups say
  nothing about 2005-2015.

## 6. Gates (decisions 2 and 6: Q-a, G-b)

- **G1 (AH):** pooled mean daily net return, equal weight over the 3 pairs on the union of dates (a pair contributes on
  its own dates; VOL1 A3.3 pattern), > 0 one-sided at 5% by circular block bootstrap **and** per-pair net mean > 0 on
  >= 2 of 3 pairs.
- **G2 (only if G1 passes):** annualised Sharpe(AH) - Sharpe(AE), pooled, > 0 one-sided at 5% by a paired circular
  block bootstrap (same index draws for both arms) **and** > 0 on >= 2 of 3 pairs.
- Bootstrap: VOL1 machinery (circular, Politis-White length, floor 22, own numpy draws, fresh
  `default_rng(20261130)` per comparison, p without +1; VOL1 A3.3-A3.6, A6.1).

## 7. Controls — run before any real read (decision 7, P-a)

Simulated spot returns on the real dates with true daily variance = the real 5-minute RV of that day (VOL1 RV files),
real signal, weights (H, EWMA forecasts), differentials and costs. (c) Keeps H's real relation to the variance; reveals
no direction. 200 paths per control, seeds per path (O6).

| Control | Truth | Required |
|---|---|---|
| C-G1-null | spot drift cancels the differential (zero expected return before costs) | G1 passes <= 10% |
| C-G1-ladder | planted premium = annual Sharpe of AH 0.2 / 0.4 / 0.6 / 0.8 / 1.0 | bound = smallest rung >= 80% passes |
| C-G2-null | true variance = EWMA's forecast (EWMA scaling optimal) | G2 passes <= 10% |
| C-G2-real | real RV truth, premium at the G1 bound | G2 power reported, no pass / fail |

1,600 paths. **P-a:** a failed null control stops the study for a fix (amendment); **G1 bound >= 0.8 -> no real read**,
decision N11 (wider dev set or stop). The real read runs only with both nulls passed and a bound < 0.8.

## 8. Confirmation (decision 8: C-a)

- Frozen system = AH (and AE if G2 passed) with every constant in this file; freeze by amendment before any data for
  the confirmation pairs is read for returns.
- Markets: GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD on their VOL1 confirmation forecast dates
  (`analysis/vol1/results/confirm/VOL1_confirm_forecasts.csv`; b: four from 2005-11, NZD/USD 2013-11 .. 2026-01).
- Rule: G1's rule with >= 3 of 5; G2 only if G2 passed on dev; one run.
- Disclosure: VOL1 used these majors once, for squared returns only; (c) the sign of their returns was never read.
- Crosses, XAU, XAG, WTI stay untouched.

## 9. What a result leads to

- Controls fail or bound >= 0.8: no real read; N11.
- G1 FAIL: carry on these pairs not supported at the bound; recorded; N11.
- G1 PASS, G2 FAIL: freeze AH, confirm (§8); H's role reported as risk control only.
- G1 and G2 PASS: freeze AH (and AE as comparator), confirm both.
- Confirmation PASS: a premium-bearing, volatility-managed system on 8 pairs; next: forward test design.

## 10. Predictions (all (c), committed before any run)

| Id | Prediction | P |
|---|---|---|
| P1 | O5: asset-list rollover is per 10,000 base units per day, account currency | 70% |
| P2 | Sign flips of d_{m-2} per dev pair over the window <= 6 | 75% |
| P3 | Cap binds on < 1% of days (each pair) | — (point) |
| P4 | corr(w_AH, w_AE) daily > 0.9 on each pair | — (point) |
| P5 | G1 bound: 0.2 / 0.4 / 0.6 / >= 0.8 | 5 / 30 / 40 / 25% |
| P6 | C-G2-real power < 30% | 80% |
| P7 | G1 pass (G-b), if read | 25% |
| P8 | Pooled G1 alone significant, if read | 40% |
| P9 | AUD/USD net mean > 0 / EUR/USD > 0 / EUR/JPY > 0 | 75 / 45 / 45% |
| P10 | G2 pass, if reached | 10% |
| P11 | Confirmation >= 3 of 5, if reached | 55% |
| P12 | Markup cost over the window ~0.5-0.9% per year of notional | — (point) |

## 11. Guards (seen to fire before the real run)

Rate series missing a month inside a window; a forecast row missing or F <= 0 (VOL1 A3.1); weight above CAP before
capping counted; a signal month later than m-2 (look-ahead guard, planted); hashes of the forecast CSVs and rate files
match the record; prediction record committed before the run; no second real run.

## 12. Open readings (amendments before the code that needs them)

- O1 Spot return: 17:00 New York close-to-close from the M1 data (`r1_data` bars) vs another price; ask / bid / mid.
- O2 Pair orientation and P&L currency (quote-currency return as a fraction of notional; EUR conversion ignored or not).
- O3 Download method, vintage, sha256, and the treatment of OECD revisions.
- O4 d = 0 and missing-month handling.
- O5 Zorro 3.11 RollLong / RollShort units (manual `C:/Zorro/manual_311`), then the markup formula's conversion.
- O6 Simulation details: Gaussian draws, per-path seeds, planted premium as a drift in return units, union-of-dates.
- O7 Weekend / holiday accrual mapping to VOL1's folded days.

## Counts

Full-strategy variants before CARRY1: 2. CARRY1 adds 3 arms (AH gated, AE gated if reached, AU descriptive).
Confirmation: USD majors second use (first for returns' sign); crosses, XAU, XAG, WTI untouched.

## Amendments

### Amendment 1 (2026-12-03): O5, rollover units and MARKUP

**A1.1 Units (a).** Zorro 3.11 manual, `en/account.htm` (asset list, RollLong / RollShort): rollover fee "in account
currency units for holding overnight a long or short position per calendar day and per 10000 units for currencies".
`en/spread.htm` agrees ("per 10000 contracts for currencies"). (b) The list's account currency is EUR: EUR/USD
PIPCost 0.08561 = 1,000 units x 0.0001 USD / 1.16815 (EUR/USD Price column) = 0.0856054. **P1 met.**

**A1.2 Formula.** Per pair, notional in EUR of 10,000 base units N (EUR base: 10,000; AUD/USD: 10,000 x Price(AUD/USD)
/ Price(EUR/USD), both from the list); long L = RL x 365 / N, short S = RS x 365 / N (fractions per year);
m = -(L + S) / 2; implied d = L + m. Prices from the same list (one snapshot; P6 recorded its rates as of 2025-07-28).

**A1.3 Values (b)** (`config/assets/AssetsNNFX_FX.csv` at `ca9d740`):

| Pair | N (EUR) | L % / yr | S % / yr | m % / yr | implied d % / yr |
|---|---|---|---|---|---|
| EUR/USD | 10,000.0 | -3.2657 | +1.5545 | **0.8556** | -2.4101 |
| EUR/JPY | 10,000.0 | +1.0322 | -2.2148 | 0.5913 | +1.6235 |
| AUD/USD | 5,615.8 | -0.6292 | +0.2951 | 0.1670 | -0.4621 |

**MARKUP = 0.8556% per year** (EUR/USD, the largest), every pair and year, per K2-a.
(c) The implied differentials agree in sign and rough size with mid-2025 policy rates (USD ~4.3, EUR 2.0, JPY ~0.5,
AUD ~3.85%): a consistency check on the units, not a measurement of the markup's history.

**A1.4 Recorded for O7 (a), not decided here.** `en/spread.htm`: in [Test] Zorro adds RollLong / RollShort for any trade
open longer than 12 hours "at any new day, including Saturday and Sunday"; some brokers charge three times on
Wednesdays or Fridays instead.

### Amendment 2 (2026-12-03): O1 spot return, O2 orientation and currency

**A2.1 Day and close (O1-a).** A day is a VOL1 FX day (17:00 New York to 17:00 New York, built by the VOL1 data layer in
`tools/vol1.py` on `tools/r1_data.py`: repeats removed, weekend-dated records left out before holiday folding; VOL1
criteria 9.1, Amendment 1 A1.2 / A1.6, Amendment 15 for the majors). The close C_t is the close of the last M1 record the
day holds. Prices as stored in the .t6 files (ask per the Zorro manual, not verified; VOL1 9.6). (c) Building days
the VOL1 way, rather than with `r1_data.daily_bars`, makes the return days and the forecast rows (`t1`) the same days.

**A2.2 Return.** R_t = C_t / C_p - 1, p = the previous day that has a close. Simple return, not log.

**A2.3 Days without a forecast row.** A day with a close and no forecast row inside the pair's window (first to last
`t1`) keeps the previous day's weight, no rebalance; such days are counted and reported. A forecast row whose day has no
close stops the run (guard).

**A2.4 Orientation and currency (O2-a).** Pair B/Q: a long position is long B. Returns, accrual and spread cost are
fractions of the B notional, in Q, not converted to EUR. Spread cost of a weight change = |dw| x Spread / C (the asset
list's Spread column is in Q price units). (c) Fraction-of-notional returns do not depend on the account currency up to a
second-order cross term; conversion would add EUR/Q noise unrelated to carry.

**Predictions (c), committed with this amendment:** P13 hold-weight days (A2.3) < 1% per pair, 80%; P14 the A2.3
stop guard never fires on the real data, 85%.

### Amendment 3 (2026-12-03): O3 rate download, O4 gaps, O7 accrual days

**A3.1 Download (O3-a).** FRED CSV export of `IR3TIB01<cc>M156N` for USD, EZ, JP, AU, GB, CH, CA, NZ, once, to
`data/rates/oecd_ir3tib/` (committed), with `MANIFEST.md`: download date (= vintage), URL, rows, first / last month,
sha256 per file. Later OECD revisions are ignored; a re-download needs an amendment.

**A3.2 Gaps (O4-a).** d_m = 0 exactly: flat that month. A month needed inside a pair's window (signal month m-2 or
accrual month m) missing from either currency's file: the run stops (guard); the fix is an amendment before the code.

**A3.3 Accrual days (O7-a).** Day t accrues (end_t - end_p) calendar days, end = the day's 17:00 New York, p the
previous day with a close (A2.2): 1 on a normal day, 3 on Monday, more on a holiday-folded day. (c) Same total as
Zorro's per-calendar-day charging (A1.4); a broker's triple Wednesday moves timing, not the total.

**Prediction (c), corrected before any download:** P15 the A3.2 guard fires on at least one pair, **80%**. Reason: on the
pages seen 2026-12-03 the euro-area monthly series ended 2026-01 while EUR/USD's window runs to 2026-05 (and GBP's
ended 2025-11 vs GBP/USD to 2026-05). (A 35% figure given earlier in the chat overlooked the window end; superseded here,
before any data.)

### Amendment 4 (2026-12-03): download attempt 1 interrupted; all-or-nothing script

**A4.1 (b).** Attempt 1 (`tools/fetch_oecd_rates.sh` at `d5e67e0`) wrote USM156N (749 rows, 1964-06 .. 2026-10, sha256
`241a25b4…0e37`) and EZM156N (385 rows, 1994-01 .. 2026-01, sha256 `bda18d6a…3ce5`), then failed on JPM156N (curl 28,
connect timeout). The second run refused (the A3.1 overwrite guard, seen to fire). Only the manifest lines (rows, first /
last month, hashes) were seen; no value was read. Nothing was committed.

**A4.2 Rule.** The script now downloads all 8 series to a temp folder (curl retries 5 x 10 s) and changes the repo
folder only if all succeed. A file already present is kept only if the new download is byte-identical; a different
file stops the script with no change (needs an amendment). The vintage is the download date of the complete set.
(b) EZ's last month 2026-01 is already visible: P15 stands as committed.

**Prediction (c):** P16 attempt 2 completes with USM156N and EZM156N byte-identical to attempt 1, 85%.

### Amendment 5 (2026-12-03): rate coverage fixes (A3.2 guard cases found at download)

**A5.1 (b)** Data at `4005974` (vintage 2026-12-03): no missing month in any file's date sequence; EZ and GB end at
2026-01 (EUR/USD and GBP/USD forecast windows run to 2026-05-29); US has one blank value, 2020-04, inside every USD
window. **P15 met** (EZ / GB ends). The US blank was not predicted.

**A5.2 Window ends (F-a).** EUR/USD (dev) and GBP/USD (confirmation) end on their last forecast day in 2026-01. No BIS
fill (F-b not taken: it mixes definitions, against R-a).

**A5.3 US 2020-04 (G-a).** Carried forward from 2020-03 (earlier data only, no look-ahead), flagged in the build output,
counted and labelled in the write-up. Not taken: G-b interpolation (uses 2020-05, which L-2 does not treat as published
for June 2020's signal); G-c another US rate (another definition). Any other blank or missing month still stops the
run (A3.2).

**Prediction (c):** P17 for June 2020 (signal month 2020-04), sign(d) under G-a equals sign(d) under G-b on every
affected pair, 85% (descriptive check after the build; not a gate).

### Amendment 6 (2026-12-03): step-2 mechanics (position timing, spread, accrual month, window ends)

**A6.1 Spread on a flip.** Weights are signed (w = sign x size). Spread cost on day t = |w_t - w_{t-1}| x MULT x
Spread / C_{t-1} (MULT 2 for the verdict, 1 reported): a full flip at equal size costs 2|w| once. §5's "(and on the full
|w| at a sign flip)" means the flip is included, not charged a second time.

**A6.2 Timing.** w_t is set at the close of day t-1 (price C_{t-1}) from F_t (the forecast row for day t, made at t-1's
close) and the signal for day t's month (§3, the month of t's yyyymmdd, the date its 17:00 New York end falls on).
Day t's net return = w_t R_t + w_t d_m / 100 x n_t / 365 - |w_t| MARKUP / 100 x n_t / 365 - spread cost_t.

**A6.3 Accrual month and days.** m = the month of day t's date; n_t = calendar days between the dates of p and t
(A3.3: 1 on a normal day, 3 on Monday). (c) Using dates, not 17:00 timestamps, avoids 23 / 25-hour DST days.

**A6.4 Window ends.** The first window day pays the entry spread from w = 0; no exit spread is charged after the last
window day (recorded; at most one spread per pair and arm).

**A6.5 Hold days (A2.3).** A day with a close and no forecast row inside the window keeps w_{t-1} (no rebalance, no
spread), its return counts, and it is flagged.

### Amendment 7 (2026-12-03): O6, simulation details for the controls (§7)

- **A7.1 Return.** r_t = mu_t + sqrt(V_t) z_t, z iid N(0, 1); truth variance V_t = the real day's 5-minute RV (VOL1 RV files)
  except in C-G2-null (A7.4). (c) Gaussian given the day's RV gives fat unconditional tails without a tail model.
- **A7.2 Null drift.** mu_t = -d_m n_t / 36500 (the base loses exactly its carry): zero expected position return before costs.
- **A7.3 Planted premium.** mu_t += sign_t c_pair, constant per unit notional, c_pair set so that AH's annual Sharpe before
  costs equals the rung S on the pair's real F_H and V path: c_pair = S sqrt(mean(w_H^2 V)) / (sqrt(252) mean(|w_H|)),
  w_H the uncapped-or-capped AH size. (c) A premium that does not move with volatility favours neither H nor EWMA.
- **A7.4 C-G2-null.** V_t = F_B2_t (EWMA's own forecast: EWMA scaling optimal); premium at the G1 bound rung; G2 evaluated
  on every path regardless of G1.
- **A7.5 Price path.** C_t = asset-list Price x prod(1 + r); spread from the asset list; no real price level used.
- **A7.6 Days.** Each pair's window forecast days (A5.2 ends), n_t from dates (A6.3); no hold days; union-of-dates pooling.
- **A7.7 Seeds and draws.** Path seed `default_rng(20261203 + 100000 x control + path)`, controls numbered C-G1-null 0,
  ladder 1-5 (0.2 .. 1.0), C-G2-null 6, C-G2-real 7; bootstrap seed = path seed + 50,000; 2,000 bootstrap draws inside
  controls (compute concession, labelled, as VOL1 §11); 10,000 and `default_rng(20261130)` in the real run (§6).
- **Prediction (c):** P18 the calibration hits each rung within +-0.05 Sharpe on average over the paths of that rung, 80%.

### Amendment 8 (2026-12-03): step-3 readings of §6 (before any run on real or simulated returns)

- **A8.1 G1 statistic.** "Pooled mean daily net, equal weight over the pairs" = D = mean over pairs of each pair's mean
  daily net (VOL1 `compare` pattern); the union-of-dates daily pooled series is used for the block length only.
- **A8.2 G2 block length.** Politis-White on the pooled daily AH - AE net difference series.
- **A8.3 p-value.** p = share of draws with D* - D >= D (ties count against), plus draws in which a pair has no
  resampled date (G1) or fewer than 2 (G2, Sharpe undefined); VOL1 A3.4 pattern.
- **A8.4 Sharpe.** Annualised mean / sd (ddof 1) x sqrt(252), on net daily returns.

### Amendment 9 (2026-12-03): control run order and predictions (step 4, before the control run)

- **A9.1 Order.** C-G1-null and the ladder (200 paths each) first; the bound is read from them; C-G2-null and C-G2-real run
  at the bound rung only if a bound < 0.8 exists (P-a: otherwise no real read, so the G2 controls are moot). The real
  read is allowed only if `summarize` reports G1 null <= 10%, G2 null <= 10%, a bound < 0.8 (§7).
- **A9.2 Runner.** `python tools/carry1.py controls`: one JSON line per path in
  `analysis/carry1/results/CARRY1_controls_run.jsonl`, resumable (a path already present is skipped); Politis-White from
  arch on each path's pooled series (VOL1 A3.5); 2,000 draws (A7.7). (b) VM timing with a block-length stand-in: one path
  0.2-0.45 s.
- **Predictions (c), committed before the run:** P5 (bound) and P6 (C-G2-real power < 30%, 80%) as committed; P18 as
  committed; P19 C-G1-null passes <= 10% of paths, 90% (expected near 0: costs make the null mean negative);
  P20 C-G2-null passes <= 10% of paths, 85%; P21 the run completes without a guard firing, 85%.

### Amendment 10 (2026-12-03): control results, decision X-a, step 5 (the one real dev read)

**A10.1 Controls (b)** (`3ad0e56`, `analysis/carry1/results/CARRY1_controls_run.jsonl`, sha256 `83eff155…0127`; 1,600 paths,
no guard fired): C-G1-null 0 / 200 (median p 0.87; mean daily net -0.6 bp, costs); ladder 0.2 / 0.4 / 0.6 / 0.8 / 1.0:
11.5 / 53.5 / 94.5 / 100 / 100% -> **bound 0.6**; calibration 0.199 / 0.413 / 0.604 / 0.805 / 0.985 (P18 met);
C-G2-null 0 / 200; C-G2-real power 0 / 200. P5 (modal bucket 0.6), P6, P18, P19, P20, P21 met. Real read allowed (§7).
Control draws: 1,600 paths.

**A10.2 G2 diagnostic and decision X-a.** (b) On C-G2-real, Sharpe(AH) - Sharpe(AE) net was negative on 99% of paths
(mean -0.045, sd 0.019). A diagnostic on 20 of the same seeded paths (VM, after the run, not a gate): before costs +0.011,
net -0.042; mean |dw| AH 0.093 vs AE 0.015. (c) Daily rebalancing turns H's more reactive weights into spread cost; as
registered G2 cannot pass. **Decision X-a (user, 2026-12-03):** read as registered; G2 unchanged; the turnover finding is
a lead for a later, separately pre-registered study (CARRY2: H-scaling with a rebalancing band), not a change here.

**A10.3 Step 5 run and guards.** `python tools/carry1.py real analysis/carry1/CARRY1_real_run_prediction.md
[C:/Zorro/History]`, once. Guards (each seen to fail its test when disabled, except the "tracked" check, which is
redundant with the uncommitted-change check: an untracked file shows in `git status`): outputs
`CARRY1_real_run.json` / `CARRY1_real_daily.csv` must not exist; the prediction record and `carry1.py`, `vol1.py`,
`r1_data.py` tracked and unmodified (sha256 + HEAD in the header); VOL1 forecast CSV sha256 `1f935a2b…0b17` (=
`VOL1_real_run.json`), asset list sha256 `35ed8044…e5`, rate files by MANIFEST; closes by VOL1's `fx_intervals` (A2.1), the
days equal to `VOL1_RV_<pair>.csv`'s days; no confirmation pair before a CARRY1 freeze (`FREEZE_HASH`). Order: nets at x2
(verdict), x1 and gross for every pair and arm; G1 on AH x2 (10,000 draws, `default_rng(20261130)`, Politis-White via
arch); G2 only if G1 passes. Daily x2 nets written to `CARRY1_real_daily.csv`.
