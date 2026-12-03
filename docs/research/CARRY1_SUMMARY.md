# CARRY1 — FX carry sized by a volatility forecast: a pre-registered test that stopped at development

**Result.** Holding the higher-yielding currency of each pair, sized to a 10% volatility target with the VOL1 forecaster
(H), earned a **positive return before costs on all three development pairs** (annualised Sharpe +0.33, +0.30, +0.10),
but **after realistic costs only about +0.08 was left**, far below the **0.6 Sharpe the test was shown to detect**
(94.5% of simulated paths). The pre-registered gate failed (p = 0.33) and the held-out markets were not used. A second
finding came from the controls and the real data alike: **H's better forecast did not make better sizing** — its weights
move about 6 times as much as an EWMA's, and the extra trading cost outweighs the gain.

Full write-up: [`FINDINGS6_CARRY1.md`](FINDINGS6_CARRY1.md). Binding spec, 8 decisions and 10 dated amendments:
[`../preregistration/CARRY1_FXCarry_Criteria.md`](../preregistration/CARRY1_FXCarry_Criteria.md).

![Sharpe before and after costs, with the detection bound](figures/carry1_fig1_sharpe_costs.png)

## The question

After four studies found no directional edge (FINDINGS 1-4) and VOL1 confirmed a volatility forecaster (FINDINGS 5), the
next premise had to earn money without timing price. Carry does: the position earns the interest-rate difference, known
in advance. Two gates, fixed in advance:

- **G1:** does carry, sized by H, earn a positive return after costs on the development pairs?
- **G2 (only if G1 passes):** does sizing by H beat sizing by EWMA?

## Design

| Safeguard | What was done |
|---|---|
| Data check before design | Rate series located and judged against a written pass criterion before any pre-registration; OECD 3-month interbank rates (FRED), monthly, 8 currencies, hashed in a manifest |
| No look-ahead | Signal from the rate difference two months back (certainly published); a guard refuses a shorter lag |
| Costs from sources | Swap markup measured from the asset list in the units the Zorro 3.11 manual states (largest of the three pairs, 0.86% a year, applied everywhere); spread charged on every daily weight change, verdict at twice the listed spread |
| Power measured first | 1,600 simulated paths on the real dates, realized variance, forecasts and rates: no false pass under a no-premium null (0 / 200); detection 11.5 / 53.5 / **94.5** / 100 / 100% at Sharpe 0.2 / 0.4 / **0.6** / 0.8 / 1.0; a pre-committed rule would have stopped the read had the bound been 0.8 or worse |
| Guards seen to fire | Each guard (rate hashes, missing months, look-ahead, close days = VOL1 days, prediction record and code committed, no second run, no confirmation pair before a freeze) has a test that plants the fault; mutation checks showed three tests too weak, all fixed before the run |
| One shot | One real development run; 24 predictions committed before their runs, scored where reached (G2 and confirmation were not) |

## What came out

| Pair | Before costs | Spread x1 | **Spread x2 (verdict)** |
|---|---|---|---|
| AUD/USD (2005-2026) | +0.33 | +0.23 | **+0.21** |
| EUR/JPY (2013-2026) | +0.30 | +0.15 | **+0.10** |
| EUR/USD (2008-2026) | +0.10 | -0.05 | **-0.07** |

G1: mean daily net +0.30 basis points (+0.74% a year), p = 0.331, 2 of 3 pairs positive: **FAIL**. G2 was not reached;
its controls had already shown 0% power, because of the turnover cost below.

![Cumulative net return, H vs EWMA sizing](figures/carry1_fig2_cumulative_net.png)

## What it does and does not show

- It rules out a carry premium of Sharpe 0.6 or more on these three pairs with these costs. It does not rule out a small
  one: the measured after-cost Sharpe (~0.08) is what a test on three pairs cannot separate from zero.
- Costs are as large as the premium: the markup and the spread take 0.13-0.20 Sharpe per pair.
- A better volatility forecast is not automatically better sizing: daily rebalancing turns its responsiveness into
  trading cost. A rebalancing band, or a diversified multi-currency carry portfolio, are open leads that each need a
  new pre-registration; the held-out markets remain unread for this question.

## Reproduce

```bash
python -m unittest discover -s tools/tests            # 457 tests, synthetic data only
python tools/carry1.py rates                           # rate coverage and signal report (from the committed rate files)
python analysis/carry1/make_figures.py                 # the 2 figures, from the committed result files
```

The real read refuses a second run once its output exists (`python tools/carry1.py real <record>`). Pieces:
`tools/carry1.py` (rates, signal, positions and costs, gates, controls, the real read), `tools/fetch_oecd_rates.sh`,
records `analysis/carry1/`, results `analysis/carry1/results/`.
