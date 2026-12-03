# FINDINGS 6 — CARRY1: per-pair FX carry, volatility-scaled by H

**Date:** 2026-12-03. **Verdict: G1 FAIL.** Criteria `docs/preregistration/CARRY1_FXCarry_Criteria.md` (Amendments 1-10);
record `analysis/carry1/CARRY1_real_run_prediction.md`; results `analysis/carry1/results/` (`3f7edc0`).
Labels: (a) source states, (b) measured, (c) inference.

## Question

Decision N10: with no directional edge on the dev set (FINDINGS 1-4) and a confirmed volatility forecaster H (FINDINGS 5),
does a premium that does not time price, per-pair FX carry, earn a net return when sized by H (G1); and does H sizing beat
EWMA sizing (G2)?

## Design (pre-registered, decisions 1-8 + Amendments 1-10)

| Item | Choice |
|---|---|
| Rates | OECD 3-month interbank, monthly, FRED (`data/rates/oecd_ir3tib/`, vintage 2026-12-03); US 2020-04 blank carried forward |
| Signal | sign(r_base - r_quote) of month m-2, long the higher yielder |
| Sizing | 10% per year / sqrt(252 F), cap 4; arms AH (H, gated), AE (EWMA 0.94), AU (constant) |
| Window | VOL1 out-of-sample forecast days: AUD/USD 2005-11..2026-05, EUR/USD 2008-11..2026-01, EUR/JPY 2013-11..2026-01 |
| Costs | asset-list spread on daily turnover, x2 for the verdict; swap markup 0.8556% per year (largest implied, Zorro manual units) |
| G1 | mean over pairs of mean daily net > 0, one-sided 5%, circular block bootstrap, and > 0 on >= 2 of 3 pairs |
| G2 | paired Sharpe difference AH - AE (only if G1 passes) |
| Controls first | 1,600 simulated paths on real dates, RV, forecasts and rates; stop if bound >= 0.8 |

## Controls (b)

G1 null 0 / 200; detection 11.5 / 53.5 / 94.5 / 100 / 100% at Sharpe 0.2 / 0.4 / 0.6 / 0.8 / 1.0 -> **bound 0.6**;
calibration within 0.02 of each rung; G2 null 0 / 200; **G2 power 0%** at the bound. Diagnostic (after the run, 20
paths): H sizing +0.011 Sharpe before costs, -0.042 after; H's daily |dw| ~6x EWMA's.

## Real read (b)

| Pair | Gross AH Sharpe | x1 | **x2** | x2 ann. mean | mean abs w | mean abs dw AH / AE |
|---|---|---|---|---|---|---|
| AUD/USD | +0.33 | +0.23 | **+0.21** | +1.96% | 0.955 | 0.072 / 0.012 |
| EUR/JPY | +0.30 | +0.15 | **+0.10** | +0.98% | 1.238 | 0.104 / 0.019 |
| EUR/USD | +0.10 | -0.05 | **-0.07** | -0.71% | 1.284 | 0.109 / 0.017 |

G1: D = +0.30 bp per day (+0.74% per year), p = 0.331 (L 22, 10,000 draws), 2 of 3 positive -> **FAIL** (p). G2 not
reached. AE x2 Sharpe +0.18 / +0.17 / -0.02; AU +0.15 / +0.17 / +0.03 (descriptive). Sign flips 3 per pair; hold days
<= 0.10%; no cap hit.

## What this does and does not show

- (b) Carry was positive before costs on all three dev pairs over their windows.
- (c) After costs about +0.08 Sharpe remains (equal-weight mean of per-pair x2 Sharpe), far below the 0.6 detection
  bound: the result excludes a premium of Sharpe >= 0.6 on these pairs (94.5% detection), not a small one.
- (c) Costs matter as much as the premium: spread turnover and the markup take 0.13-0.20 Sharpe per pair.
- (c) H's better variance forecast (FINDINGS 5) does not become better sizing here: its more reactive weights cost more
  spread than they save; EWMA sizing beat H sizing after costs on two of three pairs (description, not a gate).
- Not shown: anything about the confirmation majors (their return signs unread; confirmation set untouched) or about
  a diversified multi-currency carry portfolio.

## Counts

Dev real runs 1; control paths 1,600; full-strategy variants 2 + 3 arms = 5. Confirmation: USD majors unread for
returns; crosses, XAU, XAG, WTI untouched.

## Leads (not tested; each needs its own pre-registration)

1. CARRY2: a rebalancing band (or slower forecast) for vol-scaled carry: the turnover cost is the measured obstacle.
2. A diversified carry portfolio over the 8 currencies (more breadth for power); needs a split other than by asset.
