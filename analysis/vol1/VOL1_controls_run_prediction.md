# VOL1 controls run — predictions (committed before the run)

**Run:** `python tools/vol1_controls.py run --workers 15`, then `python tools/vol1_controls.py summary` (handoff step 4,
items 10-11). Code: `tools/vol1.py` + `tools/vol1_controls.py` at `5382267` (suite 375 OK). Rules: criteria `dc6daf1` +
Amendments 1-6 (`f67addc`, `28fc387`, `26c4fb5`, `d54f3fd`, `649297c`, `f3d67f4`) + 7 `aaa2f26` (control readings) +
8 `efe53ab` (ladder = shifted kink) + 9 `03df99e` (C-G1-null = EWMA truth). Calibration (A7.5): `VOL1_controls_calibration.json`
sha256 `3ca9622a122acb1c5dfaa7cdffe0bbe92c03241605c65d23191142af7ee09efb`, committed `3928660`, **not read by anyone**.
Decision 8: local, 15 worker processes, resumable (results `analysis/vol1/results/VOL1_controls_run.jsonl`).
Labels: (a) source states, (b) measurable, (c) inference. All predictions below are (c).

## Settings (b, from the code and the amendments)

1,000 paths: C-G1-null 200 (G1), log-HAR 200 (G1 = C-G1-power, G2 = C-G2-null), ladder Delta 0.10 / 0.20 / 0.40 x 200
(G2). Simulation `default_rng(20261201)` in A7.7 order; bootstrap 2,000 draws per comparison, `default_rng([20261130,
arm, path, comparison])`; T at the full §7 grid (6 settings, cap 1,000, patience 50). Real calendars (`ymd`, `counts`
only). Bounds (§11): null arms pass count <= 18 of 200; C-G1-power rate >= 90%; ladder detection bound = smallest Delta
with rate >= 90%.

## Already committed (criteria §14)

| # | Item | Prediction |
|---|---|---|
| V2 | C-G1-null pass rate | 2-6% (kept as committed after A9.1; a rate near 0% now expected, A9.1 (c)) |
| V3 | C-G1-power pass rate | >= 98% |
| V4 | C-G2-null pass rate | 0-4% |
| V5 | C-G2 detection bound | Delta 0.20 (50%); 0.10 (20%); 0.40 or unreached (30%) |

## Added here

- The run completes without an exception, the A7.3 stationarity guard included (85%). If the guard fires it does so
  within the first minutes (all paths are simulated before the pool starts), and an amendment decides before any rerun.
- Wall time 1-1.5 h (70%; under 1 h 15%, over 1.5 h 15%).
- C-G1-null: 0-4 passes of 200 (80%); better benchmark B2 on >= 190 of 200 paths (80%).
- C-G2-null: 0-8 passes of 200 (V4's range, restated as counts).
- Ladder pass rate rises with Delta (0.10 <= 0.20 <= 0.40) (80%).
- Median block length L over all comparisons 22-40 (60%); never below the floor 22 (b, by construction).
- A3.4 empty draws: 0 in total (85%).
- All 3 §11 bounds met on this run, so no rerun (70%).

## Branches fixed now

- A null arm fails its bound -> dated amendment correcting the method, controls rerun, before the real read (§11).
- The ladder misses 90% at every Delta -> extension by dated amendment before the read (§11); V5 scored "unreached".
- Either way the real run (Stage C) waits until the controls pass and its predictions are committed.

## Run (to be filled after the run)

### Attempt 1 (2026-12-01, `--workers 15`): stopped, resource error

A worker failed importing scipy: "DLL load failed ... The paging file is too small" (b): Windows ran out of virtual memory
with 15 workers. No method error; the run stopped at the exception (A7.9). Rerun with 8 workers (the worker count is not
part of any result, and finished paths are hash-checked on resume).

### Attempt 2 (2026-12-01/02, `--workers 8`): complete

`ran 1000, skipped (already done, hash checked) 0` (b). Results (b, from `VOL1_controls_run.jsonl` and `summary`):

| Arm | Passes | Detail | §11 bound |
|---|---|---|---|
| C-G1-null (EWMA truth) | 0 / 200 | better benchmark B2 on 200; p >= 0.986; H worse by 0.5-1.7% | <= 18: met |
| C-G1-power | 200 / 200 | H better by 18.7-23.8%; all 4 markets agree on every path | >= 90%: met |
| C-G2-null | 0 / 200 | T worse by 0.9-5.2% (median 1.6%) | <= 18: met |
| Ladder Delta 0.10 | 0 / 200 | | 90%: missed |
| Ladder Delta 0.20 | 0 / 200 | | 90%: missed |
| Ladder Delta 0.40 | 63 / 200 (31.5%) | pooled p < 0.05 on 39%; T's median gain 0.34%; T better on BTC 98% / EUR/JPY 96% / EUR/USD 48% / AUD/USD 21% of paths | 90%: missed |

Other (b): block length median 22 (the floor) over all comparisons, minimum 22; A3.4 empty draws 0; T's choices over
17,600 refits: depth 2 on 67%, median tree count 103.

**Scoring.** Committed: V2 (2-6%) **missed** (0%; low, as A9.1 expected); V3 (>= 98%) met; V4 (0-4%) met; V5 pending the
A10.1 rung (so far in the "0.40 or unreached" bucket, 30%; the modal 0.20 missed). Added here: no exception (85%)
**missed** (attempt 1, memory); wall time not scored (not recorded); C-G1-null 0-4 met; B2 >= 190 met (200); C-G2-null
0-8 met; rate rises with Delta met; median L 22-40 met (22); empty draws 0 met; the 3 bounds met (70%) met.

**Branch taken:** the ladder missed 90% at every Delta -> Amendment 10 (A10.1): one rung Delta 0.80, then stop.
- (c) G1 behaves as designed (null held, full power). G2 has low power against the planted nonlinearity: below a slope
  gap of 0.40 it never passes.

### Attempts 3-4 (2026-12-02): the A10.1 rung, Delta 0.80

Code `058801c`, Amendment 10 `091a7b2`. Attempt 3 (`--workers 8`): 168 of 200 paths finished, then a worker failed with
"XGBoostError: bad allocation" (b): out of memory again, no method error. Attempt 4 (`--workers 4`): `ran 32, skipped
(already done, hash checked) 1168` (b): every saved path re-simulated to its recorded hash.

| Arm | Passes | Detail | Bound |
|---|---|---|---|
| Ladder Delta 0.80 | 199 / 200 (99.5%) | T better by 1.3-5.3% (median 3.3%); max p 0.285; agreement 4 of 4 on 183 paths, 3 of 4 on 17; T better on AUD/USD 93%, EUR/USD 98.5%, BTC and EUR/JPY 100% of paths | 90%: met |

**Detection bound (b): Delta 0.80** (`summary`: `detection_bound 0.8`). A10.1 prediction (>= 90%, 75%): met. V5
(0.20 50% / 0.10 20% / 0.40 or unreached 30%): the bound lies beyond the original ladder, so the "0.40 or unreached"
bucket (30%); the modal call 0.20 **missed**. Totals (b): 1,200 paths, 1,200 unique records, A3.4 empty draws 0.

## Step 4 controls: PASS

All three §11 bounds met on the first full run (C-G1-null 0 / 200, C-G1-power 200 / 200, C-G2-null 0 / 200); detection
bound Delta 0.80 after the one extension rung A10.1. Results `analysis/vol1/results/VOL1_controls_run.jsonl` (1 header +
1,200 lines).

### Calibration values (A7.5), published here, first read 2026-12-02 after the controls finished

(b) From `VOL1_controls_calibration.json` (sha256 `3ca9622a122acb1c...`): pooled HAR on 19,292 rows, slopes b_d 0.3776,
b_w 0.2734, b_m 0.2750 (sum 0.926, so the A7.3 guard could not fire), s^2 0.2709; intercepts AUD/USD -0.790, BTC -0.676,
EUR/JPY -0.836, EUR/USD -0.839; dev mean RV AUD/USD 6.47e-5, BTC 1.60e-3, EUR/JPY 4.63e-5, EUR/USD 3.36e-5; A7.8
thresholds c_m (median ln RV, first 1,000 days) AUD/USD -10.016, BTC -6.793, EUR/JPY -9.765, EUR/USD -10.608.
- (c) These are an in-sample full-dev fit, not a forecast; they say nothing about G1 / G2 on the real data. Every real-run
  prediction made from now on is made after seeing them, and says so.

### What the controls show, and their limits

- (b) G1: no false pass when B2 is the truth; full power against the calibrated log-HAR (H better by 19-24%).
- (b) G2: no false pass when H is the truth; T needs a slope gap of about 0.80 to pass reliably (0.40: 31.5%; 0.20: 0%).
  (c) On the real data a G2 fail means only that no threshold effect of this kind smaller than about 0.80 could be seen.
- (c) Limits: in both null arms the comparator is the truth, so the tested model is truly worse; the arms check that a
  gate does not pass when there is nothing to find, not the exact 5% size at a tie (A9.1). Markets were simulated
  independently (A7.4), so the date bootstrap's handling of common shocks is not tested. Block length sat at the floor 22
  in most comparisons (median 22).
- Count (b): control draws 1,200 (1,000 + 200, A10.1); full-strategy variants 2; confirmation set untouched.
