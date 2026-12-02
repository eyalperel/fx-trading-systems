# VOL1 confirmation data run — predictions (committed before the run)

**Run (handoff item 19):** `python tools/vol1.py data --markets GBPUSD USDJPY USDCHF USDCAD NZDUSD --freeze-hash
d636862e0156e5eec71a01e761b547a0f14cdf45 --out analysis/vol1/results/confirm` (its own folder: the default folder holds the
dev `VOL1_data_report.json`, which the command would overwrite). Code `tools/vol1.py` at `5c00993` (FREEZE_HASH, majors'
FX_YEARS; data layer unchanged since data run 2). Rules: criteria §3, 9.1-9.8, Amendment 1 (Q1-Q4, G0-a), 13 (A13.3),
14 (A14.1 sources, A14.2 NZD/USD gap). Inputs: the 115 files of `analysis/vol1/VOL1_majors_manifest.csv` in
`C:/Zorro/History` (sizes checked against the item-18 listings; A14.1 sources confirmed).
Labels: (a) source states, (b) measurable, (c) inference. All predictions below are (c), made from the dev data run
(AUD/USD 2002-2026: 6,331 days built, 6 dropped) and the file lists; no confirmation price has been read.

## Predictions

- The run completes with no guard raising (9.8 duplicates / ordering, G0-a, `ny_local` range) (75%). If a guard fires,
  no RV is read; the cause is recorded here and a dated amendment decides before a rerun.
- Days built: GBP/USD, USD/JPY, USD/CHF, USD/CAD each 6,280-6,360 (70%); NZD/USD 3,550-3,700 (70%).
- Dropped by 9.5 (< 50% coverage): 0-12 per major (80%).
- NZD/USD: the 2023-01 .. 2024-12 gap appears in `missing_days` (b, by construction); the first built day after it has
  a stale reference (> 96 h, A1.1) and no first return (b, by A1.1); `gap_across` flagged there (80%).
- Every major has >= 1,001 available days, so C1 uses all 5 markets (A13.4) (95%).
- No RV level is printed or read in this step; the RV CSVs and the report are committed with their sha256 before the C1
  predictions (A13.3).

## Run (to be filled after the run)

### Attempt 1 (2026-12-02, data at `c2c98c9`): stopped by a guard

Printed (b): `GBPUSD: days 6331, counted 6327, dropped 4, stale 0, folded 1, missing 3, 20020102..20260529`; then USD/JPY
stopped in `r1_data.load_m1`: "2 repeated records differ from the kept record with the same time". No report or CSV was
written (the command writes after all markets). Diagnosis over all 5 majors' raw records (no RV): 6 conflicting repeats
of ~111,000 (USD/JPY 2, USD/CHF 2, USD/CAD 1, NZD/USD 1, GBP/USD 0), 2 of them in the close. Decided: Amendment 15
(A15.1: keep the first; the build must show every day's RV identical with the other record). Scoring: "no guard raises"
(75%) **missed**; GBP/USD days 6,331 (6,280-6,360) met, dropped 4 (0-12) met; the rest unscored until attempt 2.
