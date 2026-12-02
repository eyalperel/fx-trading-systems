# FINDINGS 5 — HAR beats EWMA at forecasting next-day realized variance, confirmed on 5 held-out majors; trees add nothing detectable (2026-11-30 .. 12-02)

**Status:** write-up of one pre-registered forecasting study (VOL1: data layer, models, controls, one dev run, one
confirmation run); no new test. Numbers are copied from `docs/preregistration/VOL1_RVForecast_Criteria.md` (`dc6daf1` +
Amendments 1-15), the controls
record `analysis/vol1/VOL1_controls_run_prediction.md` and the real-run record `analysis/vol1/VOL1_real_run_prediction.md`
(results `analysis/vol1/results/VOL1_real_run.json`, `9ec5796`) and the confirmation records
`analysis/vol1/VOL1_confirm_data_prediction.md`, `analysis/vol1/VOL1_confirm_run_prediction.md` (results
`analysis/vol1/results/confirm/`). Follows `FINDINGS4_PREM3_VolRegime.md`.
Labels as `docs/sources/NNFX_Sources.md`: (a) source states, (b) measurable, (c) inference.

## Short answer

(b) On EUR/USD, AUD/USD, EUR/JPY (17:00 New York days) and BTC/USDT (UTC days), a pooled log-HAR model (H) forecasts
next-day 5-minute realized variance (RV) with a **17.2% lower QLIKE** than the better simple benchmark (EWMA 0.94), better on
**4 of 4** markets, bootstrap p < 1e-4: **G1 passes**. Gradient-boosted trees on HAR's three inputs (T) are **3.2% worse**
than H (better on BTC only, p 0.81): **G2 fails**. Per the outcome mapping fixed before the run (§13), **the frozen system is
H**. Frozen with its dev-only fits (Amendment 13) and run once on 5 held-out USD majors, it beats EWMA there by **16.2%**,
**5 of 5** markets, p < 1e-4: **C1 passes; H is confirmed.**
(c) This is the project's first positive pre-registered result, and it is about **forecasting volatility, not direction**:
it is not a trading result and says nothing about P&L.

## The study

| Item | Setting (b) |
|---|---|
| Target | Next-day RV = sum of squared 5-minute log returns over one day (288 intervals); FX 17:00 -> 17:00 New York, BTC 00:00 -> 00:00 UTC; a day counts if >= 50% of intervals hold a price |
| Data | Zorro free M1 history (FX, ask closes per the manual, not verified); Binance BTCUSDT 5m. Available days 5,551 / 6,331 / 4,149 / 3,363 (EUR/USD, AUD/USD, EUR/JPY, BTC) |
| Models | B1 trailing 22-day mean; B2 EWMA lambda 0.94 (RiskMetrics daily factor, p. 97, A11.1); H log-HAR (daily / weekly / monthly averages, pooled slopes, one intercept per market, F = exp(fit + s^2/2)); T xgboost on HAR's inputs, 6 settings tuned on an inner split |
| Out of sample | First 1,000 available days per market training only; refit every 1 January on everything before it; 15,380 forecast days |
| Loss | QLIKE = RV/F - ln(RV/F) - 1 (robust to proxy noise, Patton 2011 Prop. 1 / eq. 24, A11.2) |
| Rule | G1 = H vs the better of B1 / B2, then G2 = T vs H only if G1 passes (A12.1: T not even fitted otherwise). Pass iff one-sided circular-block bootstrap p < 0.05 (10,000 draws over calendar dates) and the market means agree on >= 3 of 4 |
| Run | One real run, 64 s, every guard passed (CSV hashes, prediction record committed first, no second run) |

## Results (b)

| | AUD/USD | BTC | EUR/JPY | EUR/USD | Pooled |
|---|---|---|---|---|---|
| Mean QLIKE B2 (better benchmark) | 0.146 | 0.399 | 0.240 | 0.152 | 0.234 |
| Mean QLIKE H | 0.118 | 0.338 | 0.186 | 0.135 | 0.194 |
| Mean QLIKE T | 0.150 | 0.319 | 0.192 | 0.140 | 0.200 |
| H vs B2 (% of B2's mean) | -18.9% | -15.3% | -22.7% | -11.7% | **-17.2%**, p < 1e-4, L 42 |
| T vs H (% of H's mean) | +27.4% | -5.6% | +3.3% | +4.0% | **+3.2%**, p 0.81, L 111 |
| Mean F / RV, H | 0.95 | 0.88 | 0.97 | 1.00 | 0.95 |

- (b) B2 beat B1 (pooled 0.234 vs 0.253). H's slopes were stable across the 22 yearly refits (daily 0.21-0.38, weekly
  0.25-0.33, monthly 0.25-0.34). Every reported number was recomputed independently from the CSVs (largest difference
  2.2e-15).
- (b) H under-forecasts BTC's mean level (F / RV 0.88) while still beating EWMA there by 15%.

## Detection power (controls, run before the real data were modelled)

| Control | Result (b) | Meaning |
|---|---|---|
| G1 null (EWMA is the truth) | 0 / 200 false passes | G1 does not pass when there is nothing to find |
| G1 power (calibrated log-HAR truth) | 200 / 200 | G1 finds a HAR effect reliably |
| G2 null (HAR is the truth) | 0 / 200 | G2 does not pass on HAR data |
| G2 ladder (threshold slope gap Delta) | 0% / 0% / 31.5% / 99.5% at 0.10 / 0.20 / 0.40 / 0.80 | **G2 detection bound Delta 0.80** |

(c) G1 is well powered, so its pass is informative. G2 is weak: its fail means only that no threshold nonlinearity of slope
gap ~0.80 or more was present, not that trees can never help.

## What the evidence supports

- (b) On these 4 markets, past RV at daily / weekly / monthly horizons forecasts tomorrow's RV clearly better than an EWMA
  or a 22-day mean, out of sample, over 2005-2026 (FX forecasts from 2005-11 / 2008-11 / 2013-11 for AUD/USD,
  EUR/USD, EUR/JPY) and 2020-05 .. 2026-10 (BTC).
- (c) Volatility is forecastable on every dev market, consistent with the persistence measured earlier (H(|r|) 0.66-0.85,
  PROJECT_STATE §3). A component that needs tomorrow's volatility (position sizing, stop distance, risk targeting) has a
  better input available than the trailing means it uses now: the template sizes by ATR(14), a trailing 14-day mean
  of true range.

## What it does not show

- (c) Nothing about direction or P&L: a better volatility forecast cannot create an edge in a zero-mean signal; it can
  only change the risk profile of one that exists. Earlier studies found no directional edge on this dev set (FINDINGS 1-4).
- (c) Confirmed on USD majors from the same data vendor only; not on crosses, metals or energy (still untouched), nor on
  another feed.
- (c) Not a comparison with GARCH, HAR with leverage or richer features (excluded by design, §4); not a horizon beyond 1 day.
- (c) Target is 5-minute RV from one feed per market (FX prices are ask closes, not verified as mid); a different RV
  definition or feed could change the levels.
- (c) H's level is biased low on BTC (pooled s^2 correction, one intercept); QLIKE punishes under-forecasts, so a per-market
  variance term might do better. Not tested; any such change is a new counted study.

## Confirmation (C1, Stage D)

| | GBP/USD | USD/JPY | USD/CHF | USD/CAD | NZD/USD | Pooled |
|---|---|---|---|---|---|---|
| Forecast days | 5,327 | 5,326 | 5,328 | 5,325 | 2,626 | 23,932 |
| Mean QLIKE B2 (better benchmark) | 0.142 | 0.254 | 0.201 | 0.119 | 0.145 | 0.172 |
| Mean QLIKE H (frozen, F-b) | 0.113 | 0.207 | 0.172 | 0.104 | 0.125 | 0.144 |
| H vs B2 | -20.4% | -18.4% | -14.6% | -12.2% | -13.9% | **-16.2%**, p < 1e-4, L 27 |

- (b) Procedure: freeze amendment first (`d636862`: run 1's 22 yearly fits stored, not refitted; >= 4 agreeing markets),
  then the file lists of Zorro's free packages (5 of 5 majors present), then range extraction of 115 year files with a
  sha256 manifest (A14: one export per market; NZD/USD from Forex-28 with holes 2017-12 and 2023-2024, rules unchanged),
  then the data build (A15: 6 conflicting repeated M1 records of ~111,000, accepted only because every day's RV was
  bitwise identical with the other record), then predictions, then one run. Recomputed independently (2.2e-15).
- (b) Each major's level comes from its own past only (F-b); the slopes and s^2 are the dev fits of that year.
- (b) Descriptive, after the reads (not a pre-registered test; `analysis/vol1/make_figures.py`, figure 2): H has the
  lower daily loss on 55-65% of days in every market; the 5 best days give 14-46% of a market's total gain (USD/CHF
  2015-01-15 alone 35%; other large shared days 2016-06-24, 2019-01-03, 2020-03-09). The gain is broad, with visible steps.
- (c) Dev -17.2% vs confirmation -16.2%, every market on the same side: the gain carries over to unseen markets almost
  intact, as expected for a 4-coefficient pooled model.

## Predictions and corrections

- Committed before the calibration values were seen (§14): V7 block length 22-60 met for G1 (42), missed for G2 (111);
  V8 G1 pass (85%) met, all 4 markets (70%) met; V9 B2 (75%) met; V10 G2 fail (85% side) met, "within +-2%" missed (+3.2%);
  V11 mean F / RV met for H (0.950, at the edge) and T (1.000).
- Added after the calibration values were seen: 11 of 14 scored items met; missed: G1 range -15% .. -3% (H did better,
  -17.2%), L at the floor 22, B1 within 5% of B2.
- Confirmation: V12 (pass 80%) met; 11 of 11 added predictions met; data run: attempt 1 stopped on the repeat-record guard
  ("no guard raises" 75% missed), attempt 2 all met.
- Controls: V2 missed low (0% vs 2-6%, expected after A9.1), V3 / V4 met, V5 in the "0.40 or unreached" bucket.
- Corrections made before the read, each by dated amendment: the control nulls and ladder (A8, A9: the first versions
  planted an effect or exploded), one ladder rung (A10), T only after a G1 pass and the one-run guards (A12). No dev rule changed
  after any real forecast existed; A13-A15 (freeze, data sources, conflicting repeats) fixed confirmation readings
  before any confirmation RV was computed.

## Counts

Real dev runs 1; confirmation runs 1 (5 USD majors; crosses, XAU, XAG, WTI untouched); models 4 (T evaluated once, after
the G1 pass; H frozen); tree settings 6 (within-model tuning); control draws 1,200; full-strategy variants 2.

## Next

- VOL1 is closed: merge `vol1-rv-forecast` to `main`.
- **Decision N9:** whether and on which premise to re-open directional / NNFX work, given a confirmed volatility
  forecaster and no directional edge on the dev set.
