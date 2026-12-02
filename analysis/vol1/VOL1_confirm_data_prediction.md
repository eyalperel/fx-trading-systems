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

### Attempt 2 (2026-12-02, code `dc34114`, Amendment 15 `d2951e8`): complete

Printed (b):

| Major | Days built | Counted (available) | Dropped 9.5 | Stale | Folded | Missing | Span | A15 conflicts accepted |
|---|---|---|---|---|---|---|---|---|
| GBP/USD | 6,331 | 6,327 | 4 | 0 | 1 | 3 | 2002-01-02 .. 2026-05-29 | 0 |
| USD/JPY | 6,331 | 6,326 | 5 | 0 | 2 | 3 | same | 2 |
| USD/CHF | 6,331 | 6,328 | 3 | 0 | 0 | 3 | same | 2 |
| USD/CAD | 6,331 | 6,325 | 6 | 0 | 0 | 3 | same | 1 |
| NZD/USD | 3,630 | 3,626 | 4 | 2 | 1 | 532 | 2010-01-04 .. 2026-01-15 | 1 |

- (b) A15.1: all 6 conflicts accepted, i.e. every day's counts and RV bitwise identical with the other record substituted.
- (b) NZD/USD missing days: 519 in 2023-2024 (A14.2), **12 in 2017-12-13 .. 12-29** (a quote hole in the Forex-28 file,
  the same span as the dev pair EUR/JPY's, PROJECT_STATE §7; not visible in the file lists), and 2017-01-02. Stale
  references (A1.1, > 96 h): 2018-01-02 and 2025-01-02, the first days after the two holes; 2025-01-02 also `gap_across`.
  Rules unchanged for both holes (A14.2's reading; no amendment needed: the data layer treated the dev EUR/JPY hole the
  same way).
- No RV level was printed or read. Outputs `analysis/vol1/results/confirm/` (report + 5 RV CSVs; sha256 below).

**Scoring (attempt 2):** A15 guard does not fire (85%) met; days built 4 majors 6,280-6,360 (70%) met (6,331 each),
NZD/USD 3,550-3,700 (70%) met (3,630); dropped 0-12 (80%) met (3-6); NZD/USD gap listed, stale first day after it, and
`gap_across` there (80%) met; every major >= 1,001 available days (95%) met (min 3,626). Attempt 1's "no guard raises"
(75%) stays missed.
52187bc0dc5970f5ce8df937374e44f66a8f08b5c57992be5d2f496f9dd794d0    VOL1_RV_GBPUSD.csv
caa6495d38cfdc15e421f0e1c2bfb849c736842b90567aed2d5a89f6afdec8af    VOL1_RV_NZDUSD.csv
5f26c1f3ed2aee1872e49762f45c7314c792fb5f8b47ce928e4586f573b849c7    VOL1_RV_USDCAD.csv
66aee045326ac37ff6edb129711570e50f7be68e163a8d8351d8ae35a76b848b    VOL1_RV_USDCHF.csv
9ca53516e5896b6d5aa5b7f86a2f77d51c9d2cc3fbb46497c55d72226b80a4a7    VOL1_RV_USDJPY.csv
