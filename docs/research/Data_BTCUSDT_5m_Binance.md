# Dev-set data: BTC 5m = Binance spot BTCUSDT 5m (2026-11-30), for VOL1

**Decision:** VOL1 pre-registration rule 9.7 (`docs/preregistration/VOL1_RVForecast_Criteria.md`, commit `dc6daf1`): BTC realized
variance from 5-minute returns, same source and months as the 4h dev file. Labels: (a) source states, (b) measurable, (c) inference.

## Source

- (a) Binance public data, https://data.binance.vision, spot monthly kline files with one `.CHECKSUM` (sha256) per zip; spot
  timestamps from 2025-01-01 in microseconds (binance-public-data README, as recorded in `Data_BTCUSDT_H4_Binance.md`).
- Symbol **BTCUSDT**, interval **5m**, months 2017-08 .. 2026-10. (c) Quote currency USDT, not USD (as the 4h file).

## Download and guards

- `tools/fetch_binance_klines.sh BTCUSDT 5m 2017-08 2026-10` (Git Bash, user's machine), unchanged script: `months: 111, not OK:
  0`; 49 MB; files in `data/crypto/binance_btcusdt_5m/` (git-ignored). `download_log.txt` sha256
  `93cf8cf050e0f7c55cda5efcec52693a3f7bce469edc9276c5ce1e9d127afc23`.
- Guards (MISSING, BADSUM / repair): seen to fire with this same script for the 4h download (2026-11-27); not re-fired here
  (script unchanged).
- Manifest: `docs/research/Data_BTCUSDT_5m_Binance_manifest.csv` (sha256 and row count of all 111 zips; sha256 equal to every
  `.CHECKSUM`: 0 mismatches).
- Pre-run predictions (c): 111 months, 0 not OK (90%): **met**; size 100-250 MB: **missed** (49 MB).

## Bar check (b), all 111 files (2026-11-30, read-only, before any VOL1 code)

| Check | Result |
|---|---|
| Bars | 966,793 |
| Span (UTC, bar open times) | 2017-08-17 04:00 .. 2026-10-31 23:55 (a complete grid would hold 968,496) |
| Timestamp units | ms 774,121 bars (to 2024-12), us 192,672 (2025 on); no other length |
| Header rows / duplicates / non-increasing / outside the file month | 0 / 0 / 0 / 0 |
| OHLC violations (low <= min(open, close), high >= max(open, close), low > 0) | 0 |
| Off the 5-minute UTC grid | **241 bars, one run: 2018-02-09 09:58:14 .. 2018-02-10 05:58:14** (3 min 14 s off, after the 2018-02-08 outage); 0 intervals hold more than one bar after flooring to the grid |
| Gaps > 5 min | **33** (1,703 intervals missing, 0.18%); **12 start after 2020-03-31** (longest 4.7 h, 2021-04-25) |

Gaps (bar open before -> bar open after, UTC; missing intervals; hours):

| Before | After | Missing | Hours |
|---|---|---|---|
| 2017-09-06 15:55 | 2017-09-06 23:00 | 84 | 7.0 |
| 2017-12-18 10:00 | 2017-12-18 10:10 | 1 | 0.1 |
| 2017-12-18 12:25 | 2017-12-18 13:30 | 12 | 1.0 |
| 2018-01-04 03:00 | 2018-01-04 05:05 | 24 | 2.0 |
| 2018-02-08 00:25 | 2018-02-09 09:58 | 401 | 33.5 |
| 2018-02-10 05:58 | 2018-02-10 06:15 | 3 | 0.2 |
| 2018-02-11 04:00 | 2018-02-11 04:35 | 6 | 0.5 |
| 2018-06-26 01:55 | 2018-06-26 12:00 | 120 | 10.0 |
| 2018-06-27 12:55 | 2018-06-27 14:45 | 21 | 1.8 |
| 2018-07-04 00:20 | 2018-07-04 08:00 | 91 | 7.6 |
| 2018-10-19 05:55 | 2018-10-19 09:30 | 42 | 3.5 |
| 2018-11-14 01:55 | 2018-11-14 09:00 | 84 | 7.0 |
| 2019-03-12 01:55 | 2019-03-12 08:00 | 72 | 6.0 |
| 2019-05-15 02:55 | 2019-05-15 13:00 | 120 | 10.0 |
| 2019-06-07 21:10 | 2019-06-07 22:15 | 12 | 1.0 |
| 2019-08-15 01:55 | 2019-08-15 10:00 | 96 | 8.0 |
| 2019-11-13 01:55 | 2019-11-13 04:20 | 28 | 2.3 |
| 2019-11-25 01:55 | 2019-11-25 04:00 | 24 | 2.0 |
| 2020-02-09 01:55 | 2020-02-09 03:00 | 12 | 1.0 |
| 2020-02-19 11:35 | 2020-02-19 17:30 | 70 | 5.8 |
| 2020-03-04 09:20 | 2020-03-04 11:30 | 25 | 2.1 |
| 2020-04-25 01:55 | 2020-04-25 04:30 | 30 | 2.5 |
| 2020-06-28 01:55 | 2020-06-28 05:30 | 42 | 3.5 |
| 2020-11-30 05:55 | 2020-11-30 07:00 | 12 | 1.0 |
| 2020-12-21 14:05 | 2020-12-21 18:00 | 46 | 3.8 |
| 2020-12-25 01:55 | 2020-12-25 03:00 | 12 | 1.0 |
| 2021-02-11 03:40 | 2021-02-11 05:00 | 15 | 1.2 |
| 2021-03-06 01:55 | 2021-03-06 03:30 | 18 | 1.5 |
| 2021-04-20 01:55 | 2021-04-20 04:30 | 30 | 2.5 |
| 2021-04-25 04:00 | 2021-04-25 08:45 | 56 | 4.7 |
| 2021-08-13 01:55 | 2021-08-13 06:30 | 54 | 4.5 |
| 2021-09-29 06:55 | 2021-09-29 09:00 | 24 | 2.0 |
| 2023-03-24 12:35 | 2023-03-24 14:00 | 16 | 1.3 |

- (b) Correction to a planning-chat remark (VOL1 point 9, 2026-11-30): "BTC's gaps all end by 2020-03" holds for the 4h file
  only. At 5m, 12 short gaps fall after 2020-03, inside BTC's out-of-sample years. No rule changes: each stays under rule 9.5
  (a day counts if >= 50% of its 288 intervals have a price) unless it removes more than half a day, and under rule 9.3 the
  return spanning a gap enters RV as one return. (c) That adds noise to those days' RV, not bias.
- (b) Missing counts are on the 5-minute grid after flooring (rule 9.3); the two gaps bounding the off-grid run (2018-02-08 / 2018-02-10) are therefore 401 and 3, total 1,703.
- (b) Off-grid bars are assigned to the interval they fall in (rule 9.3, floor to the 5-minute grid); they lie in BTC's first
  1,000 days (training only).
- (c) Gaps are probably exchange downtime; no cause is claimed.
