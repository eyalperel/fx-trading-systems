# PREM3 — Is there directional memory inside volatility regimes on the 4 dev markets? — Criteria

**Status:** pre-registered 2026-11-29, before any conditional variance ratio is computed and before any code for this step is
written. Amendments are dated and appended below, never edited in place (PROJECT_STATE §2.2).
**Decided:** planning chat 2026-11-28 / 29 (decision N7: V1 + S; decisions 1-8: R-a, A-1, H-b, P-b, F-b + 2,000 draws, PC-a,
predictions U1-U10, outcome mapping M-a; user: as recommended on each). Branch `prem3-vol-regime` off `main` 7231c5e (N7 record
`f87b6dd`).
Labels as `docs/sources/NNFX_Sources.md`: (a) source states, (b) measurable, (c) inference.

## Purpose

(b) PREM1 (EUR/USD, AUD/USD, EUR/JPY D1, q = 2-60 days) and PREM2 (BTCUSDT 4h, q = 2-360 bars) found no trend memory above
their bounds, testing direction over the whole history. (c) Volatility sizing or a volatility filter can lift a zero-mean
signal only if the expected directional return differs by volatility regime; opposite-sign effects in two regimes could cancel
in a whole-history test. PREM3 asks: **within high- and low-volatility regimes, do returns carry directional memory?**
Premise test only: no system, no variant, no slot is selected.

## Data (carried, no decision)

- **FX:** EUR/USD, AUD/USD, EUR/JPY D1 bars and returns exactly as PREM1 (verified 17:00 New York bars, cut to Zorro's logged
  bars; r_t = ln(C_t / C_{t-1}); each pair de-meaned by its own mean; EUR/JPY's 3 filler bars kept).
- **BTC:** Binance BTCUSDT 4h exactly as PREM2 (20,160 bars, 2017-08-17 .. 2026-10-31; 9 gaps kept as single returns, G-a;
  de-meaned).
- (b) Days: FX counts trading days (about 252 a year), BTC calendar days (6 H4 bars a day, 7 days a week), as PREM1 / PREM2.
  (c) So "20 days" is about 4 weeks on FX and about 3 weeks on BTC; accepted, recorded.

## Regime definition (decision 1: R-a, 2026-11-29, user: as recommended)

- **Measure:** trailing 20-day RMS of returns, sigma_t = sqrt(mean of r^2 over the 20 days ending at bar t): 20 bars on D1,
  120 bars on BTC H4 (6 bars a day, 7 days a week).
- **Input:** the de-meaned returns e_t = r_t - mu (mu the series' own mean, as the estimator). On a random-sign surrogate the
  labels are computed from r*_t = s_t e_t as drawn (no further de-meaning), so |r*_t| = |e_t| and the labels equal the real
  ones exactly; on a planted series from x_t as planted.
- **Threshold:** sigma_t's own trailing 1-year median (252 bars D1, 2,190 bars H4), computed from past values only.
- **Regimes:** two; H if sigma_t > its trailing median, else L. The label used for a return starting at bar t + 1 is the one
  known at the close of bar t (no look-ahead).
- **Why |r| only (b, design):** the random-sign null keeps every |r| in place, so every null draw has exactly the real labels;
  the null then tests direction within regimes only. ATR (needs High / Low) would change labels across draws.
- **Warm-up:** the first 20 days + 1 year carry no label (about 5% of the D1 histories, 11% of BTC H4; measured at build).
- Rejected: R-b full-sample median (threshold uses future data; not usable as a filter), R-c ATR(14) (breaks label invariance
  under the null), R-d terciles (more tests, about a third of the data each).
- Count: 1 regime definition; no alternative definition is tested after the read.

## Assignment and statistic (decision 2: A-1, 2026-11-29, user: as recommended)

- A q-bar window starting at bar t (returns r_t .. r_{t+q-1}, overlapping, step 1 bar) belongs to the regime labelled at the
  close of bar t - 1, whatever happens inside the window.
- **Statistic:** VR_R(q) = sum over windows starting in R of S_t^2 / sum over the same windows of (r_t^2 + .. + r_{t+q-1}^2),
  S_t = r_t + .. + r_{t+q-1}; r de-meaned as PREM1 / PREM2.
- (b, algebra) Under random signs with |r| fixed, the cross terms average zero, so E[VR_R(q)] = 1 exactly, also when
  volatility changes inside a window. VR_R > 1: continuation (trend); < 1: reversal.
- **Build check (known answer):** with every window included (no label), the statistic must reproduce PREM1's and PREM2's
  published VRs after the known factor below, to <= 1e-10 relative (U1); any larger difference explained (and the check
  passed) before any labelled run. (b, algebra, noted at
  decision 4) PREM1 / PREM2's estimator (Lo-MacKinlay) divides by m = q (n - q + 1)(1 - q / n) times the one-bar variance; the
  A-1 denominator counts each window's own r^2 (no (1 - q / n) factor, edge returns counted fewer times). Expected relative
  difference of order q / n (about 0.8% at q = 40 on about 5,000 D1 returns): the check compares after that known factor.
- (b, algebra) Under the null the denominator is fixed (|r| and labels kept), so E[VR_R(q)] = E[numerator] / denominator = 1;
  de-meaning inside the estimator moves this by O(1/n), absorbed by the null's own mean in z.
- Rejected: A-2 per-regime one-bar variance denominator (volatility mean reversion moves the null centre away from 1),
  A-3 windows lying entirely in R (uses labels not known at entry; long-q data shrinks).

## Horizons (decision 3: H-b, 2026-11-29, user: as recommended)

- Clock-matched on all four markets: q = 2, 5, 10, 20, 40 days = D1 q 2, 5, 10, 20, 40 bars; BTC H4 q 12, 30, 60, 120, 240
  bars (6 bars a day). 5 horizons x 2 regimes per market.
- Dropped against PREM1 / PREM2: 60 days ((b) not flagged in either; (c) such windows mostly span several regimes) and BTC's
  sub-day q 2-10 bars. **Decided knowing PREM2's result:** BTC q = 2 bars held PREM2's only flag (one-bar reversal, cost gate
  failed, closed); keeping it would very likely re-flag a known non-tradable effect. (c) The exclusion can only make a flag
  less likely; it does not favour the hypothesis.
- (c) 2-40 days covers NNFX holding horizons as used for PREM1's range; not re-sourced here.
- Rejected: H-a PREM1 / PREM2 horizons (largest family, clock times not aligned), H-c 5 and 20 days only (sparse).

## Pooling (decision 4: P-b, 2026-11-29, user: as recommended)

- **Two families**, each with its own max-statistic: **FX** = EUR/USD, AUD/USD, EUR/JPY D1 pooled per (q, R) as PREM1
  (D_R(q) = equal-weight mean over the 3 pairs of VR_R(q) - 1); **BTC** = BTCUSDT 4h alone as PREM2. 10 z-scores per family
  (5 q x 2 regimes).
- **Family-wise false-flag rate 5%:** each family's bar = the **97.5th** percentile of its own null max|z|.
- (a/b) Rule 6 (same parameters across assets) needs an effect common to the FX pairs; (c) a crypto-only effect could still
  justify a crypto-only system, so BTC is not averaged with FX (no FX vs crypto sign cancellation).
- Rejected: P-a one family over all 4 markets (hides a crypto-only effect), P-c four single-market families (loses FX pooling
  power; invites one-pair readings, cf. C1S2).

## Null and flag rule (decision 5: F-b + 2,000 draws, 2026-11-29, user: as recommended)

- **Null:** random-sign surrogate as PREM1 / PREM2: r*_t = s_t (r_t - mu), independent fair signs, independent per pair; every
  |r_t| kept in order, so every draw has the real regime labels. **2,000 draws** per family (25 -> 50 draws above a 97.5th
  percentile bar). Draw i of the FX pooled null uses draw i of each pair (as PREM1). Seeds fixed at decision 6.
- z_R(q) = (statistic - null mean) / null sd, per (q, R); **M = max |z| over the family's 10** (two-sided); bar = 97.5th
  percentile of M over the null draws, each draw standardised with the same null mean / sd.
- **Thirds:** each series split by count of returns into three consecutive equal parts (remainder to the last parts, as PREM2);
  a window belongs to the third its start falls in. VR_R,k(q) per third k; FX pooled D_R,k(q) per third.
- **Flag, FX family:** |z_R(q)| > bar **and** VR_R(q) - 1 has the sign of D_R(q) on >= 2 of the 3 pairs **and** D_R,k(q) has
  that sign in >= 2 of the 3 thirds.
- **Flag, BTC family:** |z_R(q)| > bar **and** VR_R,k(q) - 1 has the sign of VR_R(q) - 1 in >= 2 of the 3 thirds.
- |z| > bar but a sign rule fails: recorded "episode-driven (or pair-driven), not flagged", naming the driving third / pair.
- (c) Why the thirds rule on FX too: the high-volatility regime is concentrated in a few episodes (2008, 2020, 2022) that all
  three pairs share, which the pair-sign rule cannot guard. Its cost is measured by the positive control.
- **Information row (never decisive):** stochvol surrogate as PREM1 / PREM2, labels recomputed on each surrogate, 2,000 draws.
- Rejected: F-a sign rules as PREM1 / PREM2 only (no time guard on FX), F-c bar only.

## Positive control and bounds (decision 6: PC-a, 2026-11-29, user: as recommended)

- **Planted series** start from a random-sign surrogate of each market (real sizes and clustering kept, as PREM1 / PREM2);
  memory is added only on bars whose label known at t - 1 is the planted regime R:
  - **Regime AR(1):** x_t = phi * 1[R at t-1] * x_{t-1} + r*_t; phi = +-0.02, +-0.03, +-0.05, +-0.08, +-0.12.
  - **Regime momentum:** x_t = r*_t + kappa * 1[R at t-1] * mean(x over the previous 20 days) (20 D1 bars, 120 H4 bars;
    starts after 20 days); kappa = +-0.10, +-0.20, +-0.30, +-0.40, +-0.60.
  - **Labels are recomputed on the planted series** (as the real test computes them on the series it reads).
  - Planted in H and, separately, in L; both signs; the same strength on all three FX pairs (FX family) and on BTC.
- Each planted draw is scored with the **full decision-5 test** (null mean / sd, 97.5th percentile bar, sign and thirds rules).
  **Detected** = flagged in the planted regime with the planted sign (any q). 200 planted draws per level.
- **Detection bound** = the smallest |level| detected >= 90% for both signs, per family x regime x kind; reported as the
  parameter and as the median VR_R(q) it produces. (c) Starting ladders allow for about sqrt(2) wider bounds than PREM1 / PREM2
  (half the data per regime). A ladder that misses 90% is extended by a dated amendment **before the read**, never after.
- **Cancellation check (required, rule 4):** plant regime momentum +kappa in H and -kappa in L together, kappa = the family's
  momentum bound (90% level, the larger of the H and L bounds), 200 draws. **Pass:** PREM3 flags both H (with +) and L (with -)
  in >= 90% of draws **and** the whole-history test (PREM1 statistic and flag rule for FX, PREM2 for BTC, on the same planted
  series, against their own random-sign null) flags in <= 20%. **Fail:** no read without a dated amendment.
- **Information row:** leakage, the share of H-planted draws flagged in L (and vice versa).
- **Seeds:** null `default_rng(20261211)`, stochvol 20261212, positive control 20261213, ladder extension 20261214.
- Rejected: PC-b whole-history plants only (do not test the conditional premise), PC-c without the cancellation check.

## Predictions (decision 7, 2026-11-29, user: as recommended; all (c), graded met / not met at the read)

- **U1** Known-answer check: unlabelled A-1, after the known (1 - q/n) and edge-count factor, reproduces PREM1's and PREM2's
  VRs to <= 1e-10.
- **U2** The cancellation check passes on both families.
- **U3** Detection bounds per regime: FX phi 0.05-0.08, kappa 0.30-0.40 (trend side 0.20-0.30); BTC phi 0.08-0.12,
  kappa 0.30-0.60 (trend side 0.20-0.40).
- **U4** H share of labelled windows 45-55% on every market.
- **U5** Warm-up loss 4-6% of D1 returns, 10-13% of BTC returns.
- **U6** Main call: **no flag in either family** (75-80%).
- **U7** If anything flags, it is a reversal (VR < 1) in H.
- **U8** FX pooled: D_H(q) < D_L(q) at >= 3 of the 5 horizons (not significant).
- **U9** The stochvol information row agrees with the random-sign result (flag / no flag) in each family.
- **U10** Leakage (H-plant flagged in L or the reverse) <= 10% at the bound level.

## What a result leads to (decision 8: M-a, 2026-11-29, user: as recommended)

- **No flag in either family:** recorded as "no regime-conditional directional memory at 2-40 days on the 4 dev markets, above
  bounds X". Next: **S, stop price-timing research on this dev set** (pre-committed at N7); FINDINGS4 closes the line;
  decision N8 chooses a direction outside price-timing.
- **Episode- or pair-driven only** (|z| > bar, a sign rule fails): recorded "not flagged", naming the third / pair; treated as
  no flag: **S**.
- **Trend flag (VR > 1) in regime R:** recorded with q and size. Next (separate decision): **cost gate first** (method as
  decision N6, FINDINGS3; FX at template costs, spread x2 + rollover; BTC at Binance spot 0.10% per fill). Gate passes: one
  new counted variant, a volatility-regime filter (NNFX volume slot) using exactly R-a, on an existing verified C1, dev set
  only, with its own pre-registered read. Gate fails: **S**.
- **Reversal flag (VR < 1) in R:** recorded with q and size. Cost gate first; passes: a scope decision (mean reversion is outside
  NNFX rules); fails: **S**.
- **Flag in BTC only:** as above, for a crypto-only system.
- **Cancellation check fails:** no read; a dated amendment or PREM3 abandoned.
- In every case: PREM3 selects no system or variant; regime definition and q are not tuned on PREM3's numbers; the
  confirmation set stays closed.
- Rejected: M-b no cost gate, M-c require a significant H vs L contrast (a filter needs the effect only where it trades).

## Checks before the read

- **K1 generator:** PREM1 / PREM2 generator tests pass unchanged; regime labels computed on a random-sign draw equal the real
  labels exactly (|r| kept); regime-only planting: the planted term is zero on every bar whose label is not R (row-wise vs
  vectorised equal).
- **K2 labels:** sigma_t and the trailing median hand-checked on a small series (window ends at t, label used from t + 1, no
  future value enters: changing r after t leaves the label at t unchanged); warm-up rows unlabelled.
- **K3 estimator:** the known-answer check of decision 2 (U1); VR_R on hand-built tables (all-continuation windows 2.0,
  all-reversal 0.0, mixed 1.0); thirds assignment by window start; both families' flag rules on hand-built tables (bar-only
  spike in one third blocked; one pair against blocked on FX; wrong planted sign not counted; episode / pair rows named).
- **K4 data:** FX bars equal PREM1's inputs and BTC bars PREM2's (counts, first / last dates, BTC gaps).
- **K5 order:** null, stochvol and positive-control (incl. cancellation check) files computed and their sha256 recorded
  **before** any real labelled VR is computed.

## Run order

1. Commit this file (before any code).
2. Build `tools/prem3.py` (labels, A-1 statistic, families, flag rules, null / stochvol / pc / cancellation runs, read;
   reusing `tools/prem1.py` / `tools/prem2.py` loaders, surrogates and planting where they fit) + `tools/tests/test_prem3.py`
   (K1-K3); commit; reviewed line by line against this file before any run.
3. K4; null, stochvol, positive-control and cancellation runs (exclusive create); sha256 recorded (appended); ladder amendment
   if needed; cancellation pass / fail recorded.
4. Read: real labelled VRs; report `analysis/prem3/PREM3_report.md`; appended below as "PREM3 read 1".

## Count

Premise test: 2 families x 10 z-scores (5 q x 2 regimes); 1 regime definition. No strategy, slot or C1 variant. Project-wide
full-strategy variants: 2 (unchanged); C1-only readings unchanged.

## Amendments

### Amendment 1 — clarifications found while writing the build, 2026-11-29, before any run (no data read, no VR computed)

Each item fixes a reading the criteria text leaves open; none changes a decision. Written before `tools/prem3.py` was run on
any real or surrogate data.

- **A1.1 Planting labels.** "Memory is added only on bars whose label known at t - 1 is R" uses the labels of the unplanted
  surrogate r* (equal to the real labels, since |r*_t| = |e_t|); the labels used to **score** the planted series are
  recomputed on x (decision 6, unchanged). Reason: labels computed causally on x while planting need a rolling median per bar
  per draw inside the recursion (impractical); r*'s labels are the planted series' unplanted component and are known at t - 1.
  (c) Effect: the planted regime and the scored regime differ only where the plant itself moves sigma_t across its median;
  measured as the leakage row.
- **A1.2 Trailing median window** = the 252 (D1) / 2,190 (H4) sigma values ending at t, sigma_t included (all known at the
  close of t). Median of an even count = mean of the middle two (numpy convention).
- **A1.3 Indexing.** In return index i (r_i ends at bar i + 1): sigma_i uses e_{i-19..i} (D1; e_{i-119..i} H4); a window
  starting at return t uses the label at return t - 1. First labelled return: index 20 + 252 - 2 = 270 (D1), 120 + 2,190 - 2 =
  2,308 (H4); first usable window start one later.
- **A1.4 FX thirds** are each pair's own thirds (by its own return count, as PREM2's split); D_R,k(q) = mean over the 3 pairs
  of each pair's third-k VR_R,k(q) - 1.
- **A1.5 Seeds and runs.** The null, stochvol and positive-control runs are made per family (FX, BTC), each with the seed of
  decision 6 (FX pairs drawn in the order EUR/USD, AUD/USD, EUR/JPY within each draw, as PREM1). The cancellation check (seed
  not listed in decision 6) uses `default_rng(20261215)`.
- **A1.6 Cancellation, whole-history arm.** PREM1's / PREM2's committed random-sign null files and flag rules, unchanged
  (sha256 prefixes checked as in their reads); "flags" = any q, any sign. PREM3 arm: a draw passes when it is flagged in H with
  + and in L with -.
- **A1.7 Leakage row** = share of draws planted in R that are flagged in the other regime with any sign.

## Record: build (run order 2) — 2026-11-29, before any run

- **Provenance:** `tools/prem3.py` and `tools/tests/test_prem3.py` written in the planning chat after the criteria commit
  `8f179d1`; Amendment 1 written before the code. No `analysis/prem3/` output exists; nothing run on real or surrogate data
  (only synthetic series in the tests).
- **Reuse:** data loaders, sign / stochvol surrogates, PREM1 / PREM2 estimators, null statistics and flag rules (cancellation
  whole-history arm) from `tools/prem1.py` / `tools/prem2.py`, unchanged.
- **Reviewed against this file:** constants (q, 20-day / 1-year windows, 2,000 / 200 draws, 97.5th percentile, seeds, ladders:
  test `test_constants_match_criteria`); labels from de-meaned r (real) and as drawn (surrogates), strict >, A1.2 / A1.3;
  A-1 statistic with labels at t - 1 and thirds by window start; family pooling; flag rules with blocked rows named
  (pair / episode); planting per A1.1, scoring labels recomputed; detection = planted regime and sign; bounds both signs;
  cancellation kappa = max of the H / L momentum bounds, pass rule as decision 6 / A1.6; leakage as A1.7; outputs exclusive
  create; every input sha256-checked before `cancel` and `read`; real labelled VRs computed in `read` only (K5).
- **One build change:** sigma uses direct window sums, not a running cumsum (a test with constant |r| caught rounding that
  turned exact ties into H; decision 1's strict > now holds on ties).
- **K4 extended:** U1 is also checked on the real series in `k4` (unlabelled VRs only, which PREM1 / PREM2 published; K5
  unaffected).
- **Guards seen to fire (rule 4):** four mutants of `prem3.py`, each caught by the tests: M1 window label at t (look-ahead),
  M2 median one step late, M3 FX thirds rule dropped, M4 planting on every bar. File restored and byte-identical.
- **Tests:** PREM3 33 / 33; all tools tests 258 / 258 OK (VM shell, python 3.10, numpy 2.2.6).
