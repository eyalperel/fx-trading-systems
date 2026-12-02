# FINDINGS 5 — HAR beats EWMA at forecasting next-day realized variance on the 4 dev markets; trees add nothing detectable (2026-11-30 .. 12-02)

**Status:** write-up of one pre-registered forecasting study (VOL1: data layer, models, controls, one real run); no new test.
Numbers are copied from `docs/preregistration/VOL1_RVForecast_Criteria.md` (`dc6daf1` + Amendments 1-12), the controls
record `analysis/vol1/VOL1_controls_run_prediction.md` and the real-run record `analysis/vol1/VOL1_real_run_prediction.md`
(results `analysis/vol1/results/VOL1_real_run.json`, `9ec5796`). Follows `FINDINGS4_PREM3_VolRegime.md`.
Labels as `docs/sources/NNFX_Sources.md`: (a) source states, (b) measurable, (c) inference.

## Short answer

(b) On EUR/USD, AUD/USD, EUR/JPY (17:00 New York days) and BTC/USDT (UTC days), a pooled log-HAR model (H) forecasts
next-day 5-minute realized variance (RV) with a **17.2% lower QLIKE** than the better simple benchmark (EWMA 0.94), better on
**4 of 4** markets, bootstrap p < 1e-4: **G1 passes**. Gradient-boosted trees on HAR's three inputs (T) are **3.2% worse**
than H (better on BTC only, p 0.81): **G2 fails**. Per the outcome mapping fixed before the run (§13), **the frozen system is
H**, to be confirmed once on 5 held-out USD majors (Stage D).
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
- (c) Not yet confirmed: the confirmation set (GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD) is untouched; the claim stands on
  dev data until C1 runs (pass needs >= 4 of 5 markets).
- (c) Not a comparison with GARCH, HAR with leverage or richer features (excluded by design, §4); not a horizon beyond 1 day.
- (c) Target is 5-minute RV from one feed per market (FX prices are ask closes, not verified as mid); a different RV
  definition or feed could change the levels.
- (c) H's level is biased low on BTC (pooled s^2 correction, one intercept); QLIKE punishes under-forecasts, so a per-market
  variance term might do better. Not tested; any such change is a new counted study.

## Predictions and corrections

- Committed before the calibration values were seen (§14): V7 block length 22-60 met for G1 (42), missed for G2 (111);
  V8 G1 pass (85%) met, all 4 markets (70%) met; V9 B2 (75%) met; V10 G2 fail (85% side) met, "within +-2%" missed (+3.2%);
  V11 mean F / RV met for H (0.950, at the edge) and T (1.000).
- Added after the calibration values were seen: 11 of 14 scored items met; missed: G1 range -15% .. -3% (H did better,
  -17.2%), L at the floor 22, B1 within 5% of B2.
- Controls: V2 missed low (0% vs 2-6%, expected after A9.1), V3 / V4 met, V5 in the "0.40 or unreached" bucket.
- Corrections made before the read, each by dated amendment: the control nulls and ladder (A8, A9: the first versions
  planted an effect or exploded), one ladder rung (A10), T only after a G1 pass and the one-run guards (A12). No rule changed
  after any real forecast existed.

## Counts

Real runs 1; models 4 (T evaluated once, after the G1 pass); tree settings 6 (within-model tuning); control draws 1,200;
full-strategy variants 2; confirmation set untouched.

## Next

- **Stage D** (criteria §12, handoff items 17-21): freeze amendment (`FREEZE_HASH`), archive file lists, download the 5
  majors, C1 predictions, the one confirmation run (H vs the better benchmark, >= 4 of 5), final write-up.
- **Decision N9:** whether and on which premise to re-open directional / NNFX work, given a validated volatility forecaster
  and no directional edge on the dev set.
