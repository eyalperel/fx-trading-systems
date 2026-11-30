# FINDINGS 4 — No volatility-regime memory above the bounds; price-timing research stops on this dev set (2026-11-28 .. 11-30)

**Status:** write-up of one pre-registered premise test (PREM3), its positive control, a failed cancellation check and three
amendments; no new test. Numbers are copied from the run records in `docs/preregistration/PREM3_VolRegime_Criteria.md` and the
report `analysis/prem3/PREM3_report.md`. Follows `FINDINGS3_PREM2_BTCH4.md`.
Labels as `docs/sources/NNFX_Sources.md`: (a) source states, (b) measurable, (c) inference.

## Short answer

(b) Split by a trailing volatility regime (20-day RMS above / below its trailing 1-year median), returns on the 3 D1 FX dev
pairs and BTC H4 show no directional memory above the detection bounds at 2-40 days, in either regime (FX max|z| 1.35 vs bar
3.09; BTC 2.92 vs 3.25). Per the outcome mapping fixed at Decision N7, **price-timing research stops on this dev set (S)**.
(c) The claim is narrow: no memory concentrated in one regime above the single-regime bounds; nothing is shown about a trend in
one regime offset by a reversal in the other. BTC came closest, with exactly that shape (reversal in high volatility, trend in
low volatility), short of the bar: kept as an untested hypothesis for new data only.

## The study

| Item | Result (b) |
|---|---|
| Question | Within high- and low-volatility regimes, do returns carry directional memory at 2, 5, 10, 20, 40 days? |
| Regime | sigma = trailing 20-day RMS of de-meaned returns; H if above its trailing 1-year median (sigma included), else L; label known at t - 1; from \|r\| only, so the random-sign null keeps the labels |
| Statistic | VR_R(q) = sum S^2 / sum of the same windows' r^2 over windows starting in R (null centre 1 by construction; reproduces PREM1 / PREM2 VRs to 2.2e-15 after the known factor) |
| Families | FX (EUR/USD, AUD/USD, EUR/JPY pooled) and BTC alone; bar 97.5th pct of max\|z\| over 10 each (family-wise 5%); flags also need the sign on >= 2 of 3 pairs (FX) and in >= 2 of 3 time thirds |
| Bars | FX **3.091**, BTC **3.245** (stochvol information 3.061 / 3.063) |
| H share / warm-up | 43.8 / 45.6 / 44.3 / 46.6%; 4.9 / 4.6 / 6.2 / 11.5% |
| FX read | M **1.352** (31st pct): **no flag**. D_H - 1 negative at every q (-0.015 .. -0.124, 8-21st pct); D_L about 0 |
| BTC read | M **2.919** (95.5th pct): **no flag**. H VR 0.78-0.96 (0.1-49th pct); L VR 1.20-1.58 (97.6-99.4th pct); sign agrees across thirds in 29 of 30 cells. Stochvol row flags L at all 5 q (information) |

## Detection power (positive control, memory planted in one regime only)

| Bound (>= 90%, both signs unless stated) | FX H | FX L | BTC H | BTC L |
|---|---|---|---|---|
| AR(1) phi | 0.12 | 0.08 | 0.20 | > 0.30 (trend side 0.25) |
| 20-day momentum kappa, trend side | 0.40 | 0.40 | 0.60 | 0.80 |
| 20-day momentum kappa, reversal side | 0.80 | 0.80 | > 1.20 | > 1.20 |

(b) Reversal-type momentum on BTC is detected in 0-9.5% of planted draws at every level to -1.20: PREM3 is blind to it there.
(b) Leakage: momentum planted in FX H produced L-regime flags in 53% / 93% of draws at 0.40 / 0.80; a regime label on a
momentum-type flag would be uncertain (A2.5). (b) Trend-side momentum with kappa >= 1.0 is a unit root / explosive and never
counts (A2.2).

## What the evidence supports

1. (b) No regime x horizon cell is flagged on either family. Per decision 8: S.
2. (b) The cancellation check (+0.80 momentum in H, -0.80 in L, FX) **failed on both arms**: PREM3 flagged both regimes in 0.5%
   of draws (the H plant leaked into L), and PREM1's whole-history test flagged 100%. (c) At strengths these tests detect, a
   trend in one regime and a reversal in the other do not cancel: positive momentum moves VR far more than negative momentum. So
   PREM1's whole-history no-flag already argues against that structure on FX at these strengths.
3. (c) With PREM1 and PREM2: on EUR/USD, AUD/USD, EUR/JPY D1 and BTC H4, no directional memory reaches the bounds, whether over
   the whole history or within a volatility regime. The C1 timing failures (FINDINGS1-2) and the two STOP strategies fit this.
4. (b) The only lean that recurs is toward reversal when volatility is high: FX D_H < D_L at 5 of 5 horizons, BTC 5 of 5; none
   significant.

## What it does not show

- Opposite-sign regime effects: uninformative on both families (FX check failed; BTC not demonstrable at its power; A3.2).
- Memory below the bounds, reversal-type momentum on BTC, any other regime definition (one was tested), other markets,
  timeframes or non-price information; the confirmation set (untouched).
- The BTC pattern (H reversal / L trend) is a post-read reading of an unflagged result: in the decisive null its sign pattern
  occurs in about 5% of draws (9% with the mirror); the stochvol and random-sign rows disagree. PREM2's one-bar reversal may
  account for part of H at 2 days.

## Predictions and corrections

- Met: U1 (known answer), U5 (warm-up), **U6 (no flag)**, U8 (FX D_H < D_L 5 / 5), U9 on FX. Missed: U2 (cancellation), U3
  (bounds; most above range or unreached), U4 (H share below 45% on EUR/USD, EUR/JPY), U9 on BTC (stochvol flags L), U10
  (leakage). U7 not applicable. Pre-run calls also missed: null bars (predicted 2.75-3.05), FX / BTC ladder sufficiency, the
  updated cancellation call. (c) Common cause: I underestimated what the regime split and the 97.5th-percentile bar cost in power.
- Corrections recorded, not edited in place: the de-meaning bias of the null centre is O(q/n), not O(1/n) (decision 2 note);
  the H(|r|) "0.66-0.85" in FINDINGS3 mixes two measurements (correction appended there).
- Amendments: 1 (clarifications, before the build), 2 (ladder extension; explosive rows; unreached bounds; cancellation kappa;
  regime attribution), 3 (read after the failed check, claims limited). Process: the BTC positive control was interrupted by a
  restart; rerun from scratch with the same seed, its first 4,962 rows byte-identical to the interrupted file (both kept).

## Counts

PREM3: 2 families x 10 z-scores; 1 regime definition; 1 cancellation run (200 draws); 23,200 planted draws (FX 9,600, BTC 13,600); 1
post-read look (sign pattern, information). No strategy, slot or C1 variant. Project-wide full-strategy variants: 2
(unchanged). Confirmation set untouched.

## Next (separate decision, N8)

S applies: no further price-timing research on this dev set. Kept untested, valid only on new data: (1) BTC reversal in high /
trend in low volatility (PREM3); (2) BTC reversal after > 3 sd 4h moves (PREM2). N8 chooses a direction outside price-timing on
this dev set.
