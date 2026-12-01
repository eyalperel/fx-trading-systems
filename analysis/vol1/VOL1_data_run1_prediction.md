# VOL1 data run 1 — predictions (committed before the run)

**Run:** `python tools/vol1.py data` (4 dev markets; defaults `C:/Zorro/History`, `data/crypto/binance_btcusdt_5m`, out
`analysis/vol1/results/`). Code: `tools/vol1.py` data layer + `tools/tests/test_vol1.py` (20 tests), committed with this file.
Rules: criteria `dc6daf1` + Amendment 1 `f67addc` + guard G0-a (2026-12-01: a counted day with RV = 0 stops the build;
a guard, not a rule; if it fires, an amendment decides the treatment before any model runs).
Labels: (a) source states, (b) measurable, (c) inference. All predictions below are (c).

## Already committed in Amendment 1 (A1.5)

- Stale-reference days: EUR/JPY >= 1 (first day after 2018-01-01); EUR/USD 0; AUD/USD 0; BTC 0.
- (ii) Friday-after-17:00 records: EUR/USD 0; AUD/USD, EUR/JPY on under 1% of Fridays.
- (iii) other weekend-dated records (Sunday 17:00:00): 0 or nearly 0 per FX market.
- Folded days: EUR/USD 30, AUD/USD 35, EUR/JPY 23 (each +-1).

## Added here

| Market | Days built | Dropped (9.5) | Other |
|---|---|---|---|
| EUR/USD | ~5,500 (+-250) | <= 1% of days built | |
| AUD/USD | ~6,250 (+-300) | <= 1% | |
| EUR/JPY | ~4,150 (+-200) | <= 1% | ~14 missing weekdays (2017-12-11 .. 2018-01-01 hole) |
| BTCUSDT | 3,363 (2017-08-17 .. 2026-10-31) | 1 (2018-02-08: 6 intervals before the outage) | off-grid 241; first day counts (240 of 288) |

- G0-a fires on no market (80%).
- Output: 4 summary lines, 4 CSVs, 1 JSON report; no error.

## Run 1 (2026-12-01, code d3143bf): FAIL — guard fired on AUD/USD

- EUR/USD completed: days 5,551 (met), counted 5,547, dropped 4 = 0.07% (met), stale 0 (met), missing weekdays 4,
  20050103 .. 20260529; **folded 3 vs predicted 30: missed**. (b) `_fold_holidays` moves only records that exist; most
  25 December / 1 January dates hold no records (they appear under missing holidays). The prediction counted calendar
  holidays, not holidays with data: a prediction-side error; rules and code unchanged. (b) R1 Amendment 1 found the same
  3 folds on EUR/USD.
- AUD/USD stopped: `ValueError: interval outside its segment` (fx_intervals). (b) Cause in `tools/r1_data.py`: the New York
  offset table started 2003-01-01; AUD/USD files start 2002; `ny_local` took index -1 = the last offset (EST, Nov 2027),
  so 2002 EDT records got UTC-5 and `classify` misdated 17:00-18:00 EDT records. Fixed in `9898c08` (table from 1999,
  `ny_local` raises outside it; 5 tests). (c) Earlier tools that read AUD/USD bars before 2003 had the same shift; their
  checked / traded spans start 2007: noted for PROJECT_STATE §4, not re-run.
- Not reached: EUR/JPY, BTC. No report JSON written; `analysis/vol1/results/VOL1_RV_EURUSD.csv` from run 1 is overwritten
  by run 2.
- Also found: 2 pre-existing Windows-only test errors in `test_prem3` (text-mode CRLF vs sha), fixed test-side `9a8f68b`.
  Full suite 285 OK.

## Run 2 (same command, code 9898c08): predictions

Unchanged from the tables above for every item, except one added after seeing EUR/USD's folded count (dated, the
original kept): folded days AUD/USD and EUR/JPY: few, 0-6 each (c), not 35 / 23. EUR/USD's line must reproduce run 1's
exactly (same code path, dates from 2005 unaffected by the fix).
