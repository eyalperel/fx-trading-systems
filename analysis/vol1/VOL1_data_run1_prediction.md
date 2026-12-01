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
