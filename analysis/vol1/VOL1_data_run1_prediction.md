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

## Run 2 (2026-12-01, code 9898c08): PASS — all guards held, data layer accepted

Output `analysis/vol1/results/`: `VOL1_RV_<market>.csv` x 4 + `VOL1_data_report.json` (csv sha256 prefixes in the report:
EURUSD `19abca9818af5b6a`, AUDUSD `875548da8c567a47`, EURJPY `89c66ae62d633d36`, BTCUSDT `0bdd1ad40467b8fb`).

| Item | Predicted (c) | Result (b) | |
|---|---|---|---|
| Days built | 5,500 / 6,250 / 4,150 / 3,363 | 5,551 / 6,331 / 4,149 / 3,363 | met (BTC exact) |
| Dropped (9.5) | <= 1%; BTC 1 (2018-02-08) | 4 / 6 / 3 (<= 0.1%); BTC 2018-02-08 (6 of 288) | met |
| Stale reference | EUR/JPY >= 1 (first day after 2018-01-01); others 0 | EUR/JPY 2018-01-02 (478.4 h); others 0 | met |
| EUR/JPY missing weekdays | ~14 | 13 (2017-12-13 .. 12-29) + 2017-01-02 | met |
| (ii) Friday after 17:00 | EUR/USD 0; others < 1% of Fridays | 0 / 0 / 0 | met |
| (iii) other weekend-dated | 0 or nearly 0 | 0 / 575 / 312 | **missed** (see below) |
| (i) weekend gap | not predicted | 0 / 0 / 0 | |
| Folded days | 30 / 35 / 23 (original); 0-6 (run 2 addition) | 3 / 2 / 2 | original missed (run 1 note), addition met |
| BTC off-grid; first day | 241; counts | 241; counts (2017-08-17) | met |
| G0-a | does not fire (80%) | did not fire | met |
| EUR/USD = run 1 | exactly | identical summary line | met |

Spans: EUR/USD 2005-01-03 .. 2026-05-29; AUD/USD 2002-01-02 .. 2026-05-29; EUR/JPY 2010-01-04 .. 2026-01-15; BTC 2017-08-17 ..
2026-10-31.

Findings (recorded, no rule change):
- **(iii) are all Sunday 17:00:00 stamps** (b, check 2026-12-01: AUD/USD 575, EUR/JPY 312; New York minute-of-day {1020},
  weekday {Sunday} only). The prediction missed on the count; the records are what A1.2 (Q3-s) leaves out. (c) These feeds
  often print exactly at the Sunday open.
- **Every folded day was dropped by 9.5** (7 of 7: EUR/USD 2018-01-02 265/576, 2023-12-26 237/576, 2024-01-02 217/576;
  AUD/USD 2018-01-02 249/576, 2023-12-26 206/576; EUR/JPY 2018-01-02 242/576, 2023-12-26 208/576). (b) The holiday segment
  holds few records, so the pair stays under 50% of n x 288. (c) In practice A1.6 drops the day after a holiday with data
  (2-3 days per market), not an outlier target as A1.6's note expected. Committed rule; not changed after seeing counts.
- Missing weekdays outside holidays (b): EUR/USD 2005-12-26, 2006-01-02, 2016-12-26, 2017-01-02; AUD/USD 2005-12-26,
  2006-01-02, 2017-01-02 (Mondays after a Sunday 25 Dec / 1 Jan); missing holidays 27 / 32 / 20.
- Other dropped days (b): EUR/USD 2007-12-26 (6); AUD/USD 2002-11-01 (66), 2003-08-15 (39), 2007-12-26 (5), 2022-12-26
  (141); EUR/JPY 2017-12-12 (19, the hole's first day).
- Report-only (A1.4): `fVal` nonzero on 75-100% of records per year, medians EUR/USD 0.2-1.2 pip, EUR/JPY 0.8-2.5 pip;
  **AUD/USD 2002 median negative** (-0.0002): noted, not used. Gap-across days 378 / 589 / 131 / 1 (FX: mostly Mondays
  in early years, Friday's 16:55-17:00 interval empty). Largest accepted reference age 77.0 h (< 96 h).

Variants: none (data layer). Confirmation set untouched. Full-strategy variants 2.
