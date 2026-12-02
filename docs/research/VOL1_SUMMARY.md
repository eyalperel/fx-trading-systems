# VOL1 — Forecasting next-day FX and crypto volatility: a pre-registered study with held-out confirmation

**Result.** A pooled HAR model forecasts tomorrow's realized variance **17.2% better** (QLIKE loss) than the RiskMetrics
EWMA on 4 development markets, and, frozen and run once on **5 held-out USD majors**, **16.2% better**, with the gain
present on **every one of the 9 markets** (bootstrap p < 1e-4 in both). Gradient-boosted trees on the same inputs did not
improve on HAR. This is a forecasting result, not a trading result.

Full write-up with every number and caveat: [`FINDINGS5_VOL1.md`](FINDINGS5_VOL1.md). Binding spec and its 15 dated
amendments: [`../preregistration/VOL1_RVForecast_Criteria.md`](../preregistration/VOL1_RVForecast_Criteria.md).

![HAR vs EWMA QLIKE change by market](figures/vol1_fig1_gain_by_market.png)

## The question

Volatility is the one property that persisted on every development market in this project's earlier studies (direction
did not: FINDINGS 1-4). VOL1 asked two questions, fixed in advance:

- **G1:** does a log-HAR model (yesterday's, last week's and last month's realized variance) beat simple benchmarks at
  forecasting **next-day 5-minute realized variance**?
- **G2:** do gradient-boosted trees on HAR's three inputs beat HAR?

## Design: how the result was protected from self-deception

| Safeguard | What was done |
|---|---|
| Pre-registration | Target, data rules, 4 models, loss, decision rule, bootstrap and 12 predictions committed (`dc6daf1`) before any model touched real data; every later reading added as a dated amendment, never edited in place |
| Development / confirmation split | 4 dev markets (EUR/USD, AUD/USD, EUR/JPY, BTC/USDT); 5 USD majors (GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD) not even downloaded until the model was frozen |
| Out-of-sample only | Expanding window, yearly refit on data before 1 January; each market's first 1,000 days are training only |
| Loss robust to proxy noise | QLIKE, whose ranking of forecasts survives noise in the realized-variance proxy (Patton 2011, Prop. 1) |
| Benchmarks that are hard to beat | Trailing 22-day mean and EWMA 0.94 (RiskMetrics 1996); the better one chosen by the rule, on the data being tested |
| Inference across markets and time | Circular block bootstrap over calendar dates (Politis-White block length, floor 22), 10,000 draws; a pass also needs the per-market means to agree (3 of 4 dev, 4 of 5 confirmation) |
| Controls before the real read | 1,200 simulated paths on the real calendars: no false pass when EWMA is the truth (0 / 200) or HAR is the truth (0 / 200); full power for a calibrated HAR effect (200 / 200); the trees' detection bound measured (a slope gap of ~0.80) |
| Guards seen to fire | Every guard (data hashes, frozen-model hash, prediction record committed first, no second run, freeze-hash gate on confirmation data, repeated-record check) has a unit test that plants the failure; each was also disabled in turn to see its test fail |
| One shot | One development run, one confirmation run; predictions committed before each and scored after |

## What came out

| | Development (4 markets) | Held-out confirmation (5 majors) |
|---|---|---|
| HAR vs better benchmark (EWMA) | -17.2% QLIKE, p < 1e-4 | -16.2% QLIKE, p < 1e-4 |
| Markets where HAR is better | 4 of 4 | 5 of 5 |
| Trees vs HAR (G2) | +3.2% worse, p 0.81 (not run on confirmation) | — |
| Forecast days | 15,380 | 23,932 |

![Cumulative loss difference](figures/vol1_fig2_cumulative_loss_difference.png)

- The advantage builds up over the whole sample: HAR has the lower loss on 55-65% of days in every market. Some large
  days add visible steps (the 5 best days give 14-46% of a market's total; the Swiss franc floor removal on
  2015-01-15 alone gives 35% of USD/CHF's); described after the fact, not a pre-registered test.
- The confirmation gain (-16.2%) is close to the development gain (-17.2%), with every market on the same side.

![EUR/USD forecasts around March 2020](figures/vol1_fig3_example_eurusd_2020.png)

## What it does not show

- **Nothing about profit.** A better volatility forecast changes the risk of a position, not its expected return; the
  project's direction studies found no edge on these markets.
- Confirmed on USD majors from one data vendor; not on crosses, metals, energy or another feed.
- Not compared with GARCH-family or richer HAR variants (excluded by design); 1-day horizon only.
- The trees' fail means only that no threshold effect larger than the measured bound exists, not that trees cannot help.

## Predictions vs outcomes

12 predictions were committed with the spec and more before each run; they were scored, not edited. Missed calls are
kept in the records (for example: G2's block length, the size of G1's gain, a data-build guard firing on 6 conflicting
duplicate records out of ~111,000, resolved by an amendment that required the choice to leave every day's variance
bitwise unchanged).

## Reproduce

```bash
python -m unittest discover -s tools/tests            # 409 tests, synthetic data only
python analysis/vol1/make_figures.py                   # the 3 figures, from the committed result CSVs
```

The real runs are deliberately not repeatable from the command line: `tools/vol1_real.py` refuses a second run once its
output exists. Every input is hashed in the records (`analysis/vol1/*_prediction.md`); raw M1 data come from Zorro's free
history packages and Binance's public archive (manifests in `analysis/vol1/` and `docs/research/`).

| Piece | File |
|---|---|
| Data layer, models, loss, bootstrap, controls simulator | `tools/vol1.py` |
| Control runner | `tools/vol1_controls.py` |
| The two real runs and their guards | `tools/vol1_real.py` |
| Remote file lists / range extraction of the confirmation data | `tools/zip_list_remote.py` |
| Run records (predictions, results, scoring) | `analysis/vol1/VOL1_*_prediction.md` |
| Results | `analysis/vol1/results/` |
