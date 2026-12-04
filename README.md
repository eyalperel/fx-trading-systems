# FX & Crypto Algorithmic Trading Systems

Building algorithmic trading systems using the **Zorro platform**, **John Ehlers DSP-based
indicators**, and the **NNFX (No Nonsense Forex)** framework.

**Goal:** profitable, walk-forward validated trading systems.

> **Where this stands (2026-12).** Everything here is run under one rule set: criteria written and committed before a
> test, a development / confirmation split, controls that show what a test can detect, and every guard seen to fire.
>
> - **Confirmed result:** a HAR model forecasts next-day volatility (FX and BTC) **16-17% better** than the RiskMetrics EWMA, on 4
>   development markets and on 5 held-out USD majors run once after the model was frozen (**VOL1**, see
>   [Research](#research) and [`docs/research/VOL1_SUMMARY.md`](docs/research/VOL1_SUMMARY.md)).
> - **Carry, tested and stopped:** FX carry sized by that forecaster earned +0.10 to +0.33 Sharpe before costs on the 3
>   development pairs but about +0.08 after costs, below the 0.6 its pre-registered test could detect; held-out markets
>   unused (**CARRY1**, [`docs/research/CARRY1_SUMMARY.md`](docs/research/CARRY1_SUMMARY.md)).
> - **Negative results, kept:** two NNFX strategies and all 6 verified-library C1 readings showed no edge over random timing on
>   the D1 FX development pairs, and premise tests found no directional memory on any development market (FX D1, BTC H4),
>   overall or within volatility regimes. Price-timing research on this development set is stopped.

---

## Current Status

- ✅ Ehlers / NNFX indicator library: slot indicators verified against their source articles (Zorro harness)
- ✅ NNFX template in Zorro, checked trade by trade against an independent Python engine
- ✅ Strategy reads (PERF1, PERF2), random-timing nulls, C1 screens, premise tests PREM1-PREM3: no directional edge
- ✅ **VOL1: volatility forecaster confirmed on held-out markets** (2026-12-02)
- ✅ **CARRY1: FX carry sized by the forecaster: gate failed after costs** (2026-12-03); controls showed the test's
  detection bound (Sharpe 0.6) before the real read
- ⏹️ **Research phase closed** (decision N12, 2026-12-03): the confirmation crosses, XAU, XAG and WTI stay untouched, so a
  later study can still be pre-registered against them; current state in [`docs/PROJECT_STATE.md`](docs/PROJECT_STATE.md)


---

## Instrument Universe

Testing many instruments can turn into shopping for one that works, so the instruments were split in two before any
test, and the split never moved.

| Set | Instruments | Use so far |
|---|---|---|
| **Development** | EUR/USD D1, AUD/USD D1, EUR/JPY D1, BTC/USD H4 | Every decision was made here |
| **Confirmation** | Other majors and crosses, XAU/USD, XAG/USD, WTI/USD | USD majors used once (VOL1, volatility only); crosses, metals and oil untouched |

A result reaches the confirmation set only after the system is frozen, and then runs once with nothing changed. FX pairs
move together (dollar pairs correlate at roughly 0.6-0.9), so twenty pairs are far fewer than twenty independent tests;
metals and oil are in the confirmation set because they move for other reasons.

---

## Technology Stack

| Tool | Role |
|------|------|
| **Zorro Platform** (Light-C) | Indicator implementation, NNFX template, trade simulation |
| **Python / NumPy** | Independent reference engines, statistics, bootstraps, simulations, controls |
| **Git / GitHub** | Version control; every criterion and result is a commit |
| **102 Ehlers TASC articles** | Primary source for the indicators |

---

## The Indicator and NNFX Phase (2025-11 .. 2026-11)

**What was built.** Every indicator used in a strategy slot was checked against its source article by a reusable harness
(known-answer inputs, negative controls that must fail, start-up behaviour): SuperSmoother 2- and 3-pole, Ultimate
Smoother, HighPass, Roofing, MAMA / FAMA, FRAMA, Reflex, MESA Stochastic, Laguerre RSI, Fisher Transform and ATR(14).
Several library files did not implement their cited source (shared state between calls, float32 constants, wrong
windows) and were corrected; the rest of the library is implemented but not verified (`docs/PROJECT_STATE.md` §1.1). An
NNFX template in Zorro was checked trade by trade against an independent Python engine, then on real EUR/USD data.

**What the tests found** (each pre-registered; full records in `docs/research/FINDINGS1-4`):

| Study | Question | Result |
|---|---|---|
| PERF1 / PERF2 | Do the two NNFX strategies (FAMA + Fisher + Reflex; FRAMA + MESA Stochastic + Laguerre RSI) earn money on EUR/USD D1? | STOP: -0.030 and -0.048 R per signal at spread x2 (t -0.87, -1.18) |
| NULL1 | Is that different from random entry timing under the same money management? | No: both at the 43rd-48th percentile of the random-timing null |
| C1S1-S3 | Does any verified C1 indicator alone beat random timing on the 3 D1 FX pairs? | No: 1 of 6 passed on EUR/USD and failed on the other two; 0 survivors pooled |
| PREM1-PREM3 | Is there directional memory to time at all (2-60 days FX, 8 h-60 days BTC, within volatility regimes)? | No horizon flagged above the measured detection bounds |

The conclusion was to stop price-timing research on this development set and look for a premium that does not depend
on timing price: hence VOL1 and CARRY1 below.

**Earlier indicator-level findings that carried forward:** an indicator is judged by what it measurably does (lag,
frequency response), not by what its article claims; correlation between indicators flags redundancy but cannot show
that a component adds value; and the sources contain errors (Ehlers' 2015 "pink noise" measurement is brown noise).

---

## Method: Pre-Registration

Selection criteria go into this repository **before** the data that tests them exists. Once
results come in, the thresholds don't move.

**The RMO case is the worked example.** The criteria were committed with a prediction: RMO's
correlation with C1 would land between 0.40 and 0.65, and anything above 0.65 was out. It
measured 0.799 two days later. The prediction was wrong, the threshold stayed, and RMO was
dropped. Both the prediction and its timestamp are in the git history.

**Why the prediction was wrong.** RMO's median filter only does something when there's an
outlier. The rest of the time it behaves like an ordinary linear filter — which is exactly
what MESA Stochastic is. So they measured almost the same thing.

**When a criterion changes, the old one stays visible.** Amendments are dated and added below
the original text, never in place of it. Decisions already made under the old rule are not
revisited.

---

## Engineering Principles

- **Theory before code.** The first two days of each week are theory only. One indicator's
  lag was worked out on paper as 3.37 bars before anything was written; it measured 3.366.
- **Judge an indicator by what it does**, not by what its article claims it detects.
- **Combinations decide.** Indicator-level metrics narrow the field; the backtest picks the
  winner.
- **Decisions are made on the development set only.** The confirmation set checks them.
- **Test the measuring tool first.** An EMA has a known lag of 1.50 bars. One method for
  measuring lag reported 0.00 for it — so that method was broken, not the EMA. Any tool used
  for measurement gets checked against a known result before it's trusted.
- **Same parameters everywhere.** If an indicator needs different settings per asset, that's
  overfitting.
- **Failures stay documented.** ELI failed. RMO was dropped. The Alpha-Beta claims were
  retracted. Recursive Median's crypto rationale didn't survive testing.
- **The sources contain errors.** One week alone turned up three, including one indicator
  that manufactures the very signal it claims to detect.

---

## Research

### Volatility forecasting (VOL1): confirmed on held-out markets

Does yesterday's, last week's and last month's realized variance (a HAR model) forecast tomorrow's better than the
standard EWMA? Pre-registered, with controls run first and a one-shot confirmation on 5 USD majors that were not
downloaded until the model was frozen:

![HAR vs EWMA by market](docs/research/figures/vol1_fig1_gain_by_market.png)

HAR wins on all 9 markets: -17.2% QLIKE on development, -16.2% on the held-out majors (p < 1e-4 both). Boosted trees on
the same inputs did not improve on it. It is a forecasting component, not a trading result. Design, results and limits:
[`docs/research/VOL1_SUMMARY.md`](docs/research/VOL1_SUMMARY.md); full record
[`docs/research/FINDINGS5_VOL1.md`](docs/research/FINDINGS5_VOL1.md).

### FX carry sized by the forecaster (CARRY1): stopped at development

Does holding the higher-yielding currency, sized by the VOL1 forecast, earn money after costs? Pre-registered, with the
test's power measured on 1,600 simulated paths before the one real read:

![CARRY1 Sharpe before and after costs](docs/research/figures/carry1_fig1_sharpe_costs.png)

Positive before costs on all 3 pairs, about +0.08 Sharpe after them, below the 0.6 the test detects: the gate failed and
the held-out markets were not used. The forecaster's more reactive weights cost more in spread than they saved. Summary:
[`docs/research/CARRY1_SUMMARY.md`](docs/research/CARRY1_SUMMARY.md); full record
[`docs/research/FINDINGS6_CARRY1.md`](docs/research/FINDINGS6_CARRY1.md).

### Earlier: the cycle premise

**Testing the cycle premise.** Most of Ehlers' work assumes price contains a repeating cycle
worth extracting. That assumption was tested rather than accepted.

The method: take the real price history and shuffle the daily moves into a random order. The
same numbers are still there — so the average move, the spread of moves, the biggest gain and
the worst loss are all identical. Those depend on which numbers you have, not what order they
come in. A cycle is the opposite: it exists only in the ordering. Shuffle the order and any
cycle is destroyed, while everything that doesn't depend on order survives. That gives you a
version of the market with the cycle removed and nothing else changed.

Do that a thousand times. Then run a cycle detector on the real data and on all thousand
shuffled versions. If the real data has a cycle, it should score higher than the shuffled
ones.

It didn't. Across 64 tests on EUR/USD and BTC/USD, the real data scored no better. The
detector was checked first on artificial data with a cycle deliberately added, so we know it
works: it catches a cycle that accounts for more than about 5% of price movement.

A plain shuffle also destroys volatility clustering — the tendency of big moves to come in
bursts — which a critic could argue is what the detector was really missing. So three harder
comparisons were run alongside it, including one built to reproduce volatility clustering
with no cycle at all. The result held. Details in [`docs/research/`](docs/research/).

**This covers two assets and one set of settings.** It doesn't prove cycles never exist, and
it doesn't make these filters useless — a filter still does what it does, whatever the reason
it was built. It isn't used to accept or reject indicators here.

One result did carry forward: **volatility persists, direction doesn't.** Big moves cluster;
up and down don't.

**Shuffle testing will be more useful on strategies than on indicators.** Run a strategy on a
thousand shuffled histories and see whether its real result stands out. A walk-forward test
doesn't ask that.

---

## Repository Structure

```
fx-trading-systems/
├── indicators/ehlers/, nnfx/   # DSP indicators and ATR (Light-C), verified files listed in PROJECT_STATE §1.1
├── strategies/template/        # NNFX template (Zorro)
├── strategies/tests/           # Zorro test and probe scripts
├── tools/                      # Python: reference engines, study code (vol1.py, carry1.py, ...), tests/
├── analysis/                   # Per-study run records and results (harness, template, prem1-3, vol1, carry1, ...)
├── data/rates/                 # OECD interest-rate series used by CARRY1 (other market data stays local)
├── docs/
│   ├── PROJECT_STATE.md        # Current state, decisions N1-N12, every result
│   ├── preregistration/        # Criteria committed before each test, with dated amendments
│   ├── research/               # FINDINGS 1-6, VOL1 / CARRY1 summaries, figures
│   ├── harness/, template/     # Indicator source reviews; template decisions
│   └── ZORRO_LIGHTC_GOTCHAS.md # Platform reference: silent-failure modes
└── research/articles/          # 102 Ehlers TASC articles
```

---

## Reproducibility

```bash
python -m unittest discover -s tools/tests     # 457 tests, synthetic data only
python analysis/vol1/make_figures.py            # VOL1 figures, from committed result files
python analysis/carry1/make_figures.py          # CARRY1 figures, from committed result files
bash tools/check_carry1_hashes.sh               # CARRY1 rate and result files match their recorded hashes
cd analysis/null_tests && python run_experiment.py   # cycle-premise surrogate test (seeded)
```

Real-data runs are deliberately one-shot: each refuses to run again once its output exists, and every input is hashed in
its run record.

Every claim above traces to a commit. Predictions carry timestamps preceding the data
that tested them.

---

*Every component has to earn its slot, and every result has to survive a test that could have failed it.*
