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
