# VOL1 C1 confirmation run — predictions (committed before the run)

**Run (handoff item 20):** `python tools/vol1_real.py confirm --record analysis/vol1/VOL1_confirm_run_prediction.md`, single
process, repo root, **once** (A13.5). Rules: criteria §12 (K-b, F-b, 11c) + Amendments 13 (`d636862`, the freeze: A13.1
stored run-1 fits, A13.4 >= 4 agreeing markets, A13.5 one run), 14 (`9719e03`, sources, NZD/USD gap), 15 (`d2951e8`,
conflicting repeats). `FREEZE_HASH` = `d636862e0156e5eec71a01e761b547a0f14cdf45` (`5c00993`). Data: the confirmation data run,
attempt 2 (`analysis/vol1/VOL1_confirm_data_prediction.md`; RV CSV sha256 prefixes checked by the run). Frozen fits:
`analysis/vol1/results/VOL1_real_run.json` sha256 `5a2e5824...8555` (checked). Outputs
`analysis/vol1/results/confirm/VOL1_confirm_run.json`, `VOL1_confirm_forecasts.csv`.
Labels: (a) source states, (b) measurable, (c) inference. All predictions below are (c).

**Disclosure (b):** made after the dev read (H vs B2 -17.2%, 4 of 4; per FX pair -11.7% .. -22.7%), after the
calibration values, and after the confirmation data run's day counts and its 6 raw-record conflicts were seen. **No
confirmation RV level, forecast or loss has been computed or seen.** V12 below was committed before all of that.

## Settings (b)

- H = run 1's 22 yearly fits (slopes, s^2) read from the JSON; each major's intercept = mean(y - b.x) over its own rows
  before 1 January of the forecast year (F-b); forecasts from each major's day 1,001 (A3.1). Forecast rows (by
  construction): GBP/USD 5,327, USD/JPY 5,326, USD/CHF 5,328, USD/CAD 5,325, NZD/USD 2,626.
- B1, B2 on the majors; better benchmark by A3.2 on the majors; C1 = H vs it; D equal-weight over 5; circular block
  bootstrap over the union of dates, 10,000 draws, fresh `default_rng(20261130)`, L = max(22, ceil(PW circular)).
- **Pass iff p < 0.05 and Dbar_m < 0 on >= 4 of 5** (A13.4). Guards: output absent, this record and the code committed,
  frozen JSON and data hashes, FREEZE_HASH (each seen to fire in `tools/tests/test_vol1_real.py`).

## Already committed (criteria §14, 2026-11-30)

| # | Item | Prediction |
|---|---|---|
| V12 | Confirmation, given a G1 pass | pass 80% |

## Added here (made after the dev read; no confirmation RV seen)

- C1 passes (85%). (c) The dev gain was large (17%) and present on every market, including all three FX pairs; the majors
  are FX pairs of the same feed family; F-b keeps each market's own level.
- H better on all 5 majors (Dbar_m < 0) (75%); if one misses, NZD/USD likeliest (shortest series, two holes).
- C1 % improvement (100 D / Bbar) between -25% and -8% (70%).
- p < 0.01 (75%); L between 22 and 60 (75%).
- Better benchmark B2 (80%).
- Mean F / RV of H, pooled, between 0.92 and 1.05 (70%); B1 and B2 pooled between 0.97 and 1.04 (80%).
- A3.4 empty-market draws 0 (95%); no exception, every guard passing (90%); wall time under 2 minutes (90%).

## Branches fixed now (§12, §13, A13.5)

- **C1 passes:** H recorded "confirmed on 5 held-out USD majors (dev-only fits, F-b levels)"; VOL1 closes with a
  confirmed volatility forecaster; final write-up, PROJECT_STATE, merge to `main`; then decision N9.
- **C1 fails:** recorded "H's dev gain did not confirm"; nothing refitted, retuned or retried; final write-up; N9.
- An exception or a guard firing: no result is read; cause recorded here; a dated amendment decides before the run is
  repeated (outputs are written only at the end).

## Run (to be filled after the run)

### Run 1 (2026-12-02, record committed `85f463b`): complete

Console (b): `C1: H (F-b) vs B2: D -0.027924 (-16.22%), p 0.0000, L 27, agree 5/5 (need 4) -> PASS`; under 1 s. Outputs
`VOL1_confirm_run.json` sha256 `f59ecd83...f010`, `VOL1_confirm_forecasts.csv` sha256 `c3d1551e...54da`. Header: HEAD
`85f463b`, FREEZE_HASH `d636862`; every guard passed; no major left out.

| | GBP/USD | USD/JPY | USD/CHF | USD/CAD | NZD/USD | pooled (equal weight) |
|---|---|---|---|---|---|---|
| Forecast rows | 5,327 | 5,326 | 5,328 | 5,325 | 2,626 | union of dates N = 5,328 |
| Mean QLIKE B1 | 0.1503 | 0.2705 | 0.2051 | 0.1233 | 0.1522 | 0.1803 |
| Mean QLIKE B2 | 0.1421 | 0.2542 | 0.2013 | 0.1185 | 0.1446 | 0.1721 (better benchmark) |
| Mean QLIKE H (F-b) | 0.1131 | 0.2074 | 0.1719 | 0.1041 | 0.1245 | 0.1442 |
| C1 Dbar (H - B2) | -0.0290 | -0.0468 | -0.0294 | -0.0145 | -0.0200 | D -0.0279, **-16.22%** |
| % of B2 | -20.4% | -18.4% | -14.6% | -12.2% | -13.9% | |
| Mean F / RV H | 0.975 | 0.933 | 0.971 | 0.992 | 1.012 | 0.977 |

- (b) p = 0 of 10,000 draws (p < 1e-4); D* 1%-99% quantiles -0.0412 .. -0.0172; L 27 (Politis-White 26.17); A3.4 empty
  draws 0. B1 / B2 mean F / RV pooled 1.001 / 1.002.
- **Independent check (b):** B1 and B2 by hand, H rebuilt by hand from the stored fits with each major's own level
  (mean(y - b.x) over rows before 1 January of the year), and every Dbar_m: largest relative difference 2.2e-15.

**Scoring.** Committed: **V12 (pass 80%) met.** Added (made after the dev read): C1 pass (85%) met; all 5 better (75%) met;
% in -25% .. -8% (70%) met (-16.2%); p < 0.01 (75%) met; L 22-60 (75%) met (27); B2 (80%) met; H pooled F / RV 0.92-1.05
(70%) met (0.977); B1 / B2 0.97-1.04 (80%) met; empty draws 0 (95%) met; no exception (90%) met; under 2 minutes (90%)
met. 11 of 11.

**Branch taken (fixed above): C1 PASSES.** H recorded **"confirmed on 5 held-out USD majors (dev-only fits, F-b levels)"**.
VOL1 closes with a confirmed next-day RV forecaster; final write-up, PROJECT_STATE, merge to `main`; then decision N9.
- (c) The confirmation gain (-16.2%) is close to the dev gain (-17.2%), with every market on the same side: little sign
  of dev overfitting, as expected for a 4-coefficient model fitted on pooled data. Still a forecasting result, not a
  trading result.
- Counts (b): real dev runs 1; confirmation runs 1; models 4 (frozen H); control draws 1,200; full-strategy variants 2.
  Confirmation set: used once, by plan (the 5 USD majors); other confirmation assets (crosses, XAU, XAG, WTI) untouched.
