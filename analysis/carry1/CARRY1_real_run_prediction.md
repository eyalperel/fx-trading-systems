# CARRY1 — real dev read: predictions (committed before the run)

**Date:** 2026-12-03. Criteria `docs/preregistration/CARRY1_FXCarry_Criteria.md` (Amendments 1-10). One run
(A10.3). All predictions (c). Restated from §10 unless marked "added after the controls".

| Id | Prediction | P | Scored from |
|---|---|---|---|
| P3 | Cap binds on < 1% of days, each pair, AH and AE | point | counts.capped_* / days |
| P4 | corr(w_AH, w_AE) daily > 0.9, each pair | point | daily CSV |
| P7 | G1 passes (G-b) | 25% | G1.passed |
| P8 | G1 pooled p < 0.05 regardless of agreement | 40% | G1.p |
| P9 | Net mean > 0 (AH, x2): AUD/USD / EUR/USD / EUR/JPY | 75 / 45 / 45% | G1.mean |
| P10 | G2 passes, if reached | 10% (as committed) | G2.passed |
| P10a | G2 passes, if reached — **added after the controls** (power 0 / 200, A10.2) | 2% | G2.passed |
| P12 | Markup cost ~0.5-0.9% per year of notional (MARKUP x mean abs w), each pair, AH | point | mean_abs_w |
| P13 | Hold days (A6.5) < 1% per pair | 80% | counts.hold / days |
| P14 | The A2.3 guard (forecast row without a close) never fires | 85% | run completes |
| P22 | Close days equal VOL1_RV days on all 3 pairs (A10.3 guard does not fire) — **added** | 90% | run completes |
| P23 | AH x2 annualised Sharpe within -0.4 .. +0.6 on each pair — **added** | 80% | x2.AH.sharpe |
| P24 | Gross (no costs) AH Sharpe exceeds x2 AH Sharpe by 0.05-0.30 on each pair — **added** | 70% | gross vs x2 |

Variants: AH gated, AE gated only if G1 passes, AU descriptive (3 arms; full-strategy variants before CARRY1: 2).
Confirmation set untouched by this run (FREEZE_HASH None).

## Scoring (after the run, 2026-12-03; results `3f7edc0`, JSON sha256 `701dd95d…7909`)

| Id | Outcome | Scored |
|---|---|---|
| P3 | 0 capped days on every pair and arm | met |
| P4 | corr 0.995 / 0.992 / 0.993 (AUD/USD, EUR/JPY, EUR/USD) | met |
| P7 | G1 did not pass (p 0.331) | the 75% side |
| P8 | p 0.331 | not met |
| P9 | AUD/USD +, EUR/JPY +, EUR/USD - | 2 of 3 as the higher-probability side each (75 met, 45 met, 45 not met) |
| P10 / P10a | G2 not reached | not scored |
| P12 | markup 0.82 / 1.06 / 1.10% per year (mean abs w 0.955 / 1.238 / 1.284) | missed on 2 of 3 |
| P13 | hold days 4 / 3 / 3 (0.08 / 0.10 / 0.07%) | met |
| P14, P22 | no guard fired; close days = VOL1 days | met |
| P23 | AH x2 Sharpe +0.209 / +0.102 / -0.074 | met |
| P24 | gross - x2 Sharpe 0.125 / 0.198 / 0.169 | met |
