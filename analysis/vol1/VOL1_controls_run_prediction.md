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
