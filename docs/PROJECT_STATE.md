# Project State — fx-trading-systems

**As of:** 2026-12-03 (**CARRY1 G1 FAIL** (`3f7edc0`): H-scaled per-pair carry on AUD/USD, EUR/USD, EUR/JPY, spread x2:
D +0.30 bp/day (+0.74%/yr), p 0.331, 2 of 3 positive; Sharpe +0.21 / -0.07 / +0.10 (gross +0.33 / +0.10 / +0.30); controls
PASS (bound 0.6, G2 power 0%: H's turnover ~6x EWMA's eats its forecasting gain); G2 not reached; confirmation untouched;
`docs/research/FINDINGS6_CARRY1.md`; tools 457 OK; **N11: (a) consolidated** (`docs/research/CARRY1_SUMMARY.md`); merged to `main` (`ba7b2b0`); **N12: (d) research phase
closed** (README rewritten to the current record); confirmation crosses, XAU, XAG, WTI untouched; before that: **N10: A1, per-pair FX carry volatility-scaled by H; data check PASS** (monthly OECD 3-month
interbank rates on FRED, 8 of 8 currencies; BIS daily policy rates as cross-check only, with breaks; `docs/research/N10_CarryDataCheck.md`); first pre-registration decision R-a (rate source); next: the carry pre-registration, one
decision at a time (**done: CARRY1 pre-registered**, 8 decisions; next: open readings O1-O7, then controls); before that: **VOL1 C1 PASS: H confirmed on 5 held-out USD majors** (`d636862` .. C1 run): frozen H (run-1 fits,
F-b levels) beats EWMA by 16.2% QLIKE on GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD, 5 of 5, p < 1e-4; Amendments 13 (freeze),
14 (data sources), 15 (conflicting repeated M1 records); one confirmation run, every guard passed; tools 409 OK; VOL1 closed
(`docs/research/FINDINGS5_VOL1.md`); merged; **N9: (a) packaged as the portfolio piece** (`docs/research/VOL1_SUMMARY.md`); next: decision N10; before that: **VOL1 read 1: G1 PASS, G2 FAIL -> frozen H** (`a1ce942` .. `9ec5796`): log-HAR beats EWMA 0.94 by
17.2% QLIKE on next-day RV, 4 of 4 dev markets, p < 1e-4; trees on HAR's inputs +3.2% worse (p 0.81); Amendments 11 (sources
read) and 12 (T only after a G1 pass, one-run guards); one real run, every guard passed; tools 386 OK; write-up
`docs/research/FINDINGS5_VOL1.md`; next: decision N9 (directional / NNFX re-open or not) and Stage D (freeze H, confirmation
C1 on 5 USD majors); before that: **VOL1 step 4, controls PASS** (`aaa2f26` .. `058801c`): Amendments 7-10 (`aaa2f26` control readings,
`efe53ab` ladder = shifted kink, `03df99e` C-G1-null = EWMA truth, `091a7b2` one extension rung); 1,200 control paths:
C-G1-null 0 / 200, C-G1-power 200 / 200, C-G2-null 0 / 200, ladder detection bound Delta 0.80; tools 376 OK; no model run on
real RV; next: Stage C, real-run predictions + the one real run (`HANDOFF_VOL1.md`); after the VOL1 read: decision N9,
whether and on which premise to re-open directional / NNFX work (user, 2026-12-01: move fast, no resources on an approach
that is not profitable); before that: **VOL1 step 3, loss / G1-G2 rule / bootstrap PASS** (unit tests only, `ed265e9` .. `8a86a3c`): A3.1
forecast rows + daily QLIKE, mean F / RV (A4.1), better benchmark, D and % improvement (A3.2, A5.1), decide (3 of 4 / 4 of
5), circular block bootstrap over dates (A3.3-A3.6; arch column `circular`, A6.1), gates G1 -> G2; VOL1 Amendments 3-6
(`26c4fb5`, `d54f3fd`, `649297c`, `f3d67f4`); tools 346 OK; no model run on real data; next: VOL1 step 4 (controls, §11),
then the one real run (`HANDOFF_VOL1.md`); before that: **VOL1 step 2, models PASS** (unit tests only, `475fcf1` .. `42bfefb`): B1, B2, H, T, yearly refit,
QLIKE, F-b confirmation path behind the freeze-hash guard (seen to fire); VOL1 Amendment 2 (`28fc387`, A2.1-A2.6, model
clarifications); tools 327 OK; no model run on real data; next: VOL1 step 3 (loss, G1 / G2, bootstrap), then step 4
(controls), then the one real run (`HANDOFF_VOL1.md`); before that: **VOL1 data layer PASS** (data run 2, `02ac18b`): daily 5-minute RV on the 4 dev markets, every
guard held; VOL1 Amendment 1 (`f67addc`, clarifications Q1-Q4 + 9.6); `r1_data` New York offset table fixed (`9898c08`, AUD/USD
2002); next: VOL1 step 2, models (`HANDOFF_VOL1.md`); before that: 2026-11-30 **Decision N8: V, volatility forecasting component; VOL1 pre-registered** (`dc6daf1`, branch
`vol1-rv-forecast`): does HAR-RV beat simple benchmarks at forecasting next-day 5-minute realized variance on the 4 dev
markets (G1), and do boosted trees on HAR's inputs beat HAR (G2)? Winner frozen, confirmed on 5 held-out USD majors (first
planned use of the confirmation set; data downloaded only after the freeze, D-a); BTC 5m data recorded (`30ba95b`); next:
build `tools/vol1.py`, data layer first (fresh session, `HANDOFF_VOL1.md`); before that: **PREM3 read 1: no flag** (FX M 1.35 vs bar 3.09; BTC M 2.92 vs 3.25, H reversal / L trend pattern
short of the bar, kept as an untested hypothesis for new data); **S: price-timing research stops on this dev set**
(`docs/research/FINDINGS4_PREM3_VolRegime.md`); next: Decision N8 (direction outside price-timing); before that: 2026-11-28
**Decision N7: V1, PREM3** = PREM1/PREM2's variance-ratio test conditioned on volatility regime, 4 dev
markets; pre-committed: no flag = stop price-timing research on this dev set (S); branch `prem3-vol-regime`; **PREM3
pre-registered 2026-11-29** (`docs/preregistration/PREM3_VolRegime_Criteria.md`: R-a, A-1, H-b, P-b, F-b, PC-a, U1-U10, M-a);
next: build `tools/prem3.py` + tests (run order 2); before that: **PREM2 read 1: BTC H4 has no trend memory at 2-360 bars** (8 h .. 60 days; bounds kappa trend side 0.20 L20 / 0.40 L120); only flag a one-bar reversal (VR(2) 0.956, z -3.23, fading by third) that fails a cost gate (+0.02% gross vs 0.15-0.20% fees); **trend-timing closed on the dev set** (`docs/research/FINDINGS3_PREM2_BTCH4.md`); next: Decision N7 (next research question); before that: 2026-11-27 **Decision N5: PREM2, a PREM1-style premise test on BTC H4, first.** Data ready: Binance BTCUSDT 4h,
2017-08-17 .. 2026-10-31, 20,160 bars, checksums verified (`docs/research/Data_BTCUSDT_H4_Binance.md`); branch `prem2-btc-h4`;
next: PREM2 pre-registration decisions (fresh chat); before that: **PREM1 read 1: no directional predictability at 2-60 days** on the 3 D1 FX dev pairs (variance ratios,
random-sign null; bounds phi >= 0.05, kappa >= 0.30, trend side 0.20); write-up `docs/research/FINDINGS2_C1S3_DIAG1_PREM1.md`;
next: Decision N5 (BTC/USD H4 vs stopping D1-FX price-timing); before that: **C1S3 read 1: 0 survivors** (five C1S1 readings pooled over AUD/USD + EUR/JPY, bar +0.034): the D1-FX
C1-only line closes; **DIAG1 read 1: Strategy 2's slot-set loss at zero cost is not distinguishable from path noise**
(pooled -0.0105, z -0.87; NULL1's "x0" included rollover, NULL1 Amendment 2); before that: **FINDINGS1** (`docs/research/FINDINGS1_C1_Timing_D1FX.md`): no C1 timing edge found on the D1 FX dev pairs. **C1S2 read 1: MAF fails on AUD/USD and EUR/JPY = STOP** ("passes on EUR/USD only"); C1S1 read 1: 1 of 6 C1s (MAF) shortlisted on EUR/USD; NULL1 read 1: both PERF STOPs are ordinary random-timing draws; confirmation set untouched; next: Decision N3 (next research question); before that: 2026-11-25 **PERF2 read 1: Strategy 2 v0 on EUR/USD = STOP** (x2: mean -0.048 signal-R, t -1.18; project-wide strategy variants tested: 2); before that: **PERF1 read 1: Strategy 1 v0 on EUR/USD = STOP** (x2: mean -0.030 signal-R, t -0.87; 1 strategy variant tested); before that: Phase 1 step 4: Light-C NNFX template built; **S4 engine equivalence PASS** (60/60 + 4/4 controls) and **P5 costs PASS** (run 3) and **P6 sizing PASS**; merged `1e8c189`; **R1 EUR/USD real data PASS** (merged `d487fc7`); **Phase 1 step 5 PASS** (10 real trades + 1 refused signal, rules and prices checked); next: Strategy 2 variant 0 on EUR/USD)
**Replaces:** `FX_Roadmap_v2026.08.10.md` (v4.4), `Week14_Review_Plan.md`,
`Week5-14_Indicator_Plan.md`, all Week 14 handoffs, `ROADMAP_UPDATE_PROTOCOL.md`.
Those stay in git history as the record; this file is the current state.

Compiled from: project knowledge docs, the README, the Week 14 Session 1 handoffs
(parts 1–4), and summaries of 25 project chats (Nov 2025 – Sep 2026).
Items not re-verified against the repo this sitting are marked *(unverified)*.

---

## 1. What exists

### 1.1 Indicator library (Light-C, `indicators/ehlers/`)

~32 files. "Validated" was applied with different methods in different weeks, so
it does **not** mean the same thing across the library (Week 13/14 finding).

| Group | Indicators | Week 14 review status |
|---|---|---|
| Smoothers | SuperSmoother 2-pole | **Implementation verified** (H1 run 2 PASS, f59f6e4) **and source fidelity verified** (SS2F run 1 PASS, 763601e, 2026-11-12): Zorro output matches Ehlers' TASC V.42:04 formula (√2 and π exact per D1) within gain 5.7e-7 / lag 5.4e-6 bars, which is the Zorro `PI` gap (D3); tolerances 3e-5 / 1e-3; 4 negative controls detected; 8 variants. Not tested: start-up seeding (article: output = Price for the first 3 bars; excluded by warmup) |
| Smoothers | SuperSmoother 3-pole | **Corrected and verified 2026-11-16.** The previous file was a hybrid matching neither cited source (real pole a1 instead of a1², 2-pole input average); it had been listed as "Validated". Kept as `SuperSmoother3Pole_Hybrid_Superseded.c`. Corrected to *Cybernetic Analysis* (2004) Fig. 13.11 with √3 (D1 Amendment 1: the printed 1.738 is a typo, the book's Table 13.4 uses 1.732). SS3F run 1 PASS (`09c05ad`): 28/28, 6 controls detected, IMP replay ≤ 3.4e-14, Zorro vs book = `PI` gap (gain 9.0e-7, lag 7.7e-6); 10 variants. Passband overshoot to gain 1.0046 (P = 10) |
| Smoothers | UltimateSmootherE | **Corrected and verified 2026-11-18.** Source: Ehlers, "The Ultimate Smoother", TASC V.42:04 (2024): US = input − HP, with the V.42:04 $HighPass (a third HP, not HP-A of `HighPassFilter.c`). Two deviations corrected (`ad8eae5`): D-1 folded literal `1.414 * PI` (gotchas 9d.8) → `us_k*PI`, `us_k = sqrt(2.0)` (D1 rule 1); D-2 global `Bar < 4` (comment said 4 bars; source seeds 3) → per-instance counter `us_n` = EasyLanguage CurrentBar (gotchas 9d.9). Spec `USE_ArticleFidelity.toml` (`ca4454b` + Amendments 1–2). **Run 1 PASS** (`41c8d76`): 64/64 (flat, 5 gains, alt gain, 5 phases, ramp lag, 3 start-ups) × P = 10/14/20/30; 6 controls (incl. NCS = 4-bar seed, detected by start-up only, 834×; NCX = x − HP-A); IMP ≤ 8.0e-15; Zorro vs article = `PI` gap (gain 6.5e-7, phase 7.6e-7 rad). (b) DC gain 1, Nyquist gain 0, ramp lag 0; but passband gain up to ~1.27 (T ≈ 1.3P) and phase at T = P ≈ −0.62 rad: the article's "zero lag" holds at DC only |
| Superseded | `UltimateSmoother_W5_Superseded.c` — does not implement its cited article | Reviewed, retired |
| High-pass family | HighPassFilter | **Corrected and verified 2026-11-17.** Source: HP-A, TASC V.32:1 (2014), same lines in V.33:09 / V.36:03 (Ehlers published three different HPs; HARNESS_DESIGN D4 note). Two deviations corrected (`d22ef57`): `0.707` → √2/2 (D1 rule 1) and price-level seed → zero seed (GAP-1.26). Spec `HP_ArticleFidelity.toml` (`2069d86` + Amendments 1–2). **Run 1 FAIL** (`a361e4b`, one control-model row: Zorro literal fold, gotchas 9d.8) → **run 2 PASS** (`512781c`): 56/56 (flat, gain, **phase**, ramp residual, start-up), 8 controls, IMP ≤ 6.7e-15 on the real variants; Zorro vs article = `PI` gap (gain 4.0e-7, phase 8.1e-7 rad). Leads price: 1.81 bars at T = 20, P = 48 (INFO) |
| High-pass family | RoofingFilter | **Verified 2026-11-17.** Source: TASC V.32:1 Roofing sidebar (HP-A(48) → SuperSmoother(10) on `(HP + HP[1])/2`, both histories start at 0). Code already matched; header corrected (GAP-1.31) and locals prefixed (`b249142`). Spec `RFF_ArticleFidelity.toml` (`b6b5c5d` + Amendments 1–2). **Run 1 PASS** (`d1395d3`): 64/64 (flat, 5 gains, Nyquist gain via a new alternating input, 5 phases, ramp residual, 3 start-ups) × (48,10), (30,10), (125,10), (48,20); 7 controls; IMP ≤ 3.5e-12; Zorro vs article = `PI` gap (gain 5.6e-7, phase 1.6e-6 rad). Start-up equals the source's zero start (HP's first output is 0). Gain at T = 20: 0.8900165 (§5 corrected) |
| High-pass family | Decycler | Not reviewed. (c) Probably not the same filter as UltimateSmootherE: same construction (price − HP) but the *Decyclers* article (V.33:09) uses HP-A, while UltimateSmootherE uses the V.42:04 HP; unchecked until Decycler.c is read |
| Baselines | MAMA / FAMA | **Corrected and verified 2026-11-21.** Source: Ehlers, "MESA Adaptive Moving Averages", TASC V.19:9 (2001), pp. 30-35, sidebar Fig. 1 "TradeStation code for MAMA and FAMA" (the article cites *Rocket Science for Traders*, not in `C:/books`; *Cybernetic Analysis* does not contain it). Review `docs/harness/MAMA_FRAMA_SOURCE_REVIEW.md` (`b7bdd69`, appendix C-1..C-3 / S1..S5 `7713f5b`): MA-1 start-up price seeds and a 5-call pass-through (source: every var starts at 0, computed from CurrentBar > 5) -> zero start; MA-2 Period / Phase held on a zero denominator (was 20 / 0); MA-3 `static int barCount` shared by every call -> per-instance counter; MA-4 float32 literals -> built from integers; MA-5 `PI` fallback never applies (record); MA-6 SmoothPeriod unused as the source (record); MA-7 `MAMACore(Price, FastLimit, SlowLimit, &fama, &period, &alpha, &phase)` exports, `MAMA()` wrapper; MA-8 header (unsourced claims removed); MA-9 phase-wrap / Re-sign discontinuities (conditioning classification). **S1: exact pi** built at run time (`4 * atan(1)`), the one D3 exception, because the `PI` gap on the checked sines (Phase 7.26e-5 degrees) is not a negligible floor here. Tooling and specs `7713f5b` (D7: bars inputs, equivariance, hull, conditioning classifier); corrected `MAMA.c` + `MAMA_Superseded.c` (control NCS / NCS2, explicit series lengths) + callers + Amendment 1 `d0c9a23`; prediction `8c1e648`. Spec `MAMA_ArticleFidelity.toml` + Amendment 2. **Run 1 PASS** (`MAMA_ArticleFidelity_20261121.csv`): 66/66 real checks (MA05 = (.5, .05) the slot, MA03 = (.3, .1)), 7/7 controls detected (71 FAIL rows: NCB 1, NCH 18, NCF 4, NC32 15, NCP 17, NCS 8, NCS2 8), IMP 11/11 (<= 1.124e-10) + must_fail, floor 8/8; 9 variants. Zorro vs the source model <= 8.2e-14 start-up included: no `PI` gap (S1 confirmed in a run). Read twice, agreed with the prediction (ulp-level differences only, Amendment 2 A2.2). (b) From a zero start MAMA / FAMA are unusable for ~500 bars; alpha is bimodal (FastLimit or SlowLimit) on short cycles; Period tracks T = 10-40 within ~0.5%; the output is ill-conditioned on flat, ramp and T < 6 (s5: 1.05e-3 per input ulp, a phase wrap flips 180 degrees), so those inputs are INFO only |
| Baselines | FRAMA | **Corrected and verified 2026-11-21.** Source: Ehlers, "Fractal Adaptive Moving Averages", TASC V.23:10 (2005), pp. 81-82, "FRAMA EasyLanguage code" sidebar. Review `docs/harness/MAMA_FRAMA_SOURCE_REVIEW.md` (`b7bdd69`): FR-1 parameter was half window T, source `N` is the full window (default 16); callers now pass N = 32 (the configuration the slot was chosen on); FR-2 inputs fixed inside the function -> `FRAMA(vars Price, vars High, vars Low, int N)`; FR-3 `static frama_prev` / `frama_init` shared by every call (up to 3.3e-2, permanent) -> per-instance series; FR-4 start-up: seed on first call, EMA from the second -> the source's `Filt = Price` while CurrentBar < N + 1; FR-5 guard on N3 only -> Dimen held when any of N1, N2, N3 is 0; FR-6 float32 literals 4.6 / .01 -> integers; FR-7 `FRAMACore(Price, High, Low, N, &dim, &alpha)` exports, `FRAMA()` wrapper; FR-8 header. Tooling / specs `7713f5b`; corrected `FRAMA.c` + `FRAMA_Superseded.c` (control NCS / NCS2) + callers + Amendment 1 `d0c9a23`; prediction `8c1e648`. Spec `FRAMA_ArticleFidelity.toml` + Amendment 2. **Run 1 PASS** (`FRAMA_ArticleFidelity_20261121.csv`): 98/98 real checks (FR16 = source default, FR32 = slot), 6/6 controls detected (129 FAIL rows: NCE 24, NCN 35, NC32 17, NCT 23, NCS 15, NCS2 15; NC32 the thinnest required margin, 76.3 x), IMP 10/10 (<= 1.934e-12) + must_fail, floor 10/10; 8 variants. Zorro vs the source model <= 2.2e-15; both known answers exact (point ramp out = x; band-ramp lag (1 - alpha) / alpha = 34.05274880 / 17.27287889). Read twice, agreed with the prediction (ulp-level differences on FR32 only, Amendment 2 A2.2). (b) The .01 alpha floor never binds (D <= 2, alpha >= exp(-4.6) = 0.0100518); D < 1 is reachable with close-only (point) bars; start-up memory up to ~2750 bars; the old shared statics gave wrong output by up to 3.3e-2; the library's old window was 32 = the source's N = 32 |
| Baselines | Laguerre Filter, DSMA | Not reviewed; Week 9 (Laguerre / DSMA) not reproducible from repo |
| Oscillators | Reflex | **Corrected and verified 2026-11-18.** Source: Ehlers, "Reflex: A New Zero-Lag Indicator", TASC V.38:02 (2020). Review `docs/harness/REFLEX_SOURCE_REVIEW.md` (`05be788`): R-1 file-static MS shared by every call (silent wrong output with two instances or an asset loop) → per-instance series; R-2 int `Length/2` → real `.5*Length`, SuperSmoother computed in-file; R-3 float32 weights → built from integers; R-4 start-up undefined in the source (INFO); R-5 header. New `ReflexCore(Price, Length, &sum, &ms)` exports the linear stage; `Reflex()` wrapper unchanged for callers (`5840f20`). Old file kept as `Reflex_Superseded.c` (control NCS/NCT). Spec `RFX_ArticleFidelity.toml` (`960ae09` + Amendment 1). **Run 1 PASS** (`ad487b7`): 84/84 (Sum: flat, 5 gains, alt gain, 5 phases, ramp residual; Reflex: 5 trace, bound, 2 invariance) × L = 14/20/21/30; 8 controls (incl. the real superseded file, 76 FAIL rows); IMP ≤ 2.8e-12; Zorro vs article = `PI` gap (trace 1.57e-6). Read twice, agreed on every row. (b) **Not zero-lag at its own design period:** Sum has phase 0 at T = L but the SuperSmoother(L/2) adds −0.62 rad (≈ 2 bars at L = 20). (b) On flat/ramp input Reflex is rounding noise / rounding noise (|r| up to 2.86 in the article model): never read it there. \|Reflex\| ≤ 5 exactly |
| Oscillators | MESA Stochastic | **Corrected and verified 2026-11-19.** Source: TASC V.32:1 (2014) sidebar. Review `docs/harness/MESASTOCHASTIC_SOURCE_REVIEW.md` (`3f0de96`): M-1 window `StochPeriod + 1` → `StochPeriod`; M-2 scale 0–100 → 0–1 (exports before `0332395` are ×100); M-6 fallback 50 → 0.5; M-9 `MESAStochasticCore` exports Roof and raw Stoc; M-8 header; M-4 HP seeding fixed upstream (GAP-1.26); M-5 final seed kept (start-up INFO). Old file kept as `MESAStochastic_Superseded.c` (control NCS). Spec `MESA_ArticleFidelity.toml` (`0fd34ee` + Amendment 1 `4843ee2` + Amendment 2). **Run 1 PASS** (`17a8604`): 84/84 real checks, 5/5 controls detected (29 FAIL rows), IMP ≤ 8.9e-16, floor 20/20; Zorro vs article = `PI` gap (trace 3.9e-6). Read twice, agreed with the pre-run prediction (`57b1abf`). (b) A window-length error (21 vs 20 bars) is invisible on sines with T ≤ L (≤ 7.6e-14) and shows only at T > L (6.2e-2 / 8.1e-2 at T = 40 / 100). (b) The final output is not bounded to [0, 1] (−0.0295 to 1.0295 at T = 100); only the raw Stoc is exactly bounded, so the source's .2 / .8 thresholds act on a signal that can exceed [0, 1] |
| Oscillators | Laguerre RSI | **Corrected and verified 2026-11-19.** Source: Ehlers, *Cybernetic Analysis for Stocks and Futures* (Wiley 2004), ch. 14, Fig. 14.8, p. 221 (Fig. 14.9 EFS agrees). Review `docs/harness/LAGUERRERSI_SOURCE_REVIEW.md` (`6382607`, on main): L-1 zero start as the source (was: price seed, first bar skipped, 0.5 returned); L-2 per-instance hold when CU + CD = 0, initial 0 (was a static starting at 0.5); L-3 no statics (the old `lr_init` / `lr_prevRSI` were shared by every call); L-4 gamma 0.7 / 0.8 are not float32-exact (build from integers); L-5 `LaguerreRSICore(Close, gamma, &l0, &l3, &den)` exports the stages, `LaguerreRSI()` wrapper unchanged for callers; L-6 header; L-7 record only (input Close matches; `Laguerre.c` findings logged for its own review, §4). Old file kept as `LaguerreRSI_Superseded.c` (control NCS / NCT). Spec `LRSI_ArticleFidelity.toml` (`824a3cc` + Amendment 1 `b85cfd9` + Amendment 2); tooling `c2fcd44`; corrected .c + test `a8955d1`. **Run 1 PASS** (`15ae118`): 129/129 real checks (3 gammas x 43), 4/4 controls detected (60 FAIL rows: NCG 32, NC25 22, NCP 5, NCS 1), IMP 9/9 (<= 8.539e-13) + must_fail, floor 21/21; Zorro vs the source model about 5e-16 (no `PI` gap: no trig, no literal). Read twice, agreed with the pre-run prediction (`63d1c21`). (b) The output is exactly bounded to [0, 1] on every row; a rising ramp gives exactly 1 and a falling ramp exactly 0 (ramp_exact, diff 0). (b) Pinning at 0 or 1 grows with the cycle length and depends on gamma (spec O_PIN: G05 0 / 0 / 0.5 / 0.7 / 0.88 at T = 5 / 10 / 20 / 40 / 100): in a trend it says THAT price trends, not how strongly. (b) Outputs before `a8955d1` differ from the corrected file only in the first ~60 / 120 / 196 bars (gamma 0.5 / 0.7 / 0.8); after that they are identical |
| Oscillators | Fisher Transform | **Corrected and verified 2026-11-20.** Source: Ehlers, TASC V.20:11 (2002) Fig. 5 p. 41 (source A; the book's Fig. 1.7 is the INFO variant NCB: EMA 1/2, clamp .9999, log gain 1/4). Review `docs/harness/FISHER_SOURCE_REVIEW.md` (`bdc83da`): F-1 file statics `ft_Value1` / `ft_Fish` and global `ft_Trigger` shared by every call (now per-instance `series`, trigger as an out-parameter); F-2 input fixed inside the function (now `Price` is a parameter); F-3 float32 literals .33 / .67 / .99 / .999 (built from integers); F-4 zero-range guard is ours, kept and labelled; F-5 start-up not defined by the source (INFO only); F-6 EFS window includes the bar's real High / Low (record only); F-7 exports `FisherCore(Price, Len, &raw, &v1, &rng, &trig)`, `FisherTransform(Price, Len)` a wrapper; F-8 header text corrected (date, unsourced +-2.5 claim, 'second EMA'); F-9 INITRUN resets of statics never run in generated scripts (gone with F-1). Tooling `c1c222e`; spec `FSH_ArticleFidelity.toml` (`258b24a` + Amendment 1 `cb93b65` + Amendment 2); corrected .c + `FisherTransform_Superseded.c` (controls NCS / NCT) + callers + test `800c797`; prediction `6e79c16`. **Run 1 PASS** (`a6debe0`, `FSH_ArticleFidelity_20261120.csv`; merged to main `a9e2ea4`): 56/56 real checks (FR10, FR20), 7/7 controls detected (66 FAIL rows: NCW 10, NCC 8, NCK 7, NCL 9, NC32 16, NCS 8, NCT 8), IMP 10/10 (<= 5.748e-12) + 2/2 must_fail, floor 10/10, 0 gated rows; 10 variants. Zorro vs the source model <= 8.9e-16 on every stage, start-up included (no `PI` gap). Read twice; agreed with the prediction except two differences, both one prediction-side omission (the back-check's IMP and must_fail loops covered the base inputs only), see Amendment 2. (b) Saturation: at T = 100 about 2/3 of bars are clamped and Fish reaches +-7.6; +-2.5 is routine at T >= 20 with Len 10, so the header's +-2.5 'statistically meaningful' claim is not a threshold. (b) A window-length error is invisible at T <= L (NCL detected at T = 20 / 40 / 100 only). (b) |Fish| <= ln(1999) is reached on a trend (exactly, in float64). (b) The shared statics corrupted a second instance by up to 2.7; the old float32 literals moved Fish by up to 1.29e-5 |
| Oscillators | CyberCycle, Elegant Oscillator, Inverse Fisher, COG, RSIH, Laguerre Osc | Not reviewed |
| Zero-lag / noise | InstantTrendline, DominantCycle, Recursive Median, RMO, Alpha-Beta, Correlation Cycle | Not reviewed |
| Failed | ELI | Documented FAIL |
| Volatility | ATR(14), MT4 definition (`indicators/nnfx/ATR.c`, `ATRMT4Core` / `ATRMT4`; not Ehlers, new folder) | **Verified 2026-11-22.** Source: MetaQuotes `ATR.mq4`, installed copy (sha256 `134da529…` / `c5c680c4…`, year-only difference), NNFX "ATR 14, default settings" (NNFX_Sources A §2.1, B §1.4; the MT4 identification is (c), review §2): TR = max(H, C[1]) - min(L, C[1]); ATR = simple Length-bar mean of TR as a running sum; 0 on the instance's rows 0..Length-1, row Length = mean TR[1..Length]. Zorro's `ATR()` is Wilder's form (manual) and is NOT this; `ATRS()` is. Review `docs/harness/ATR_SOURCE_REVIEW.md` (`e11270a`, AT-1..AT-7); tooling `2957476`; spec `ATR_MT4Fidelity.toml` (`bd62493`) + Amendment 1 (`5c5d700`, pre-run probe `PROBE_SeriesExprLen` PASS: `series(0, Length + 2)` compiles and allocates per call) + Amendments 2-3. **Run 1 PASS** (`5250bfb`): 90/90 real checks (AT14 the template, AT20), 7/7 controls detected (142 FAIL rows: NCW 21, NC0 21, NCWi 11, NCR 26, NCZ 15, NCS 24, NCS2 24), IMP 9/9 (<= 2.694e-15) + must_fail, floor 6/6; 9 variants. Zorro vs the source model <= 5.0e-16, start-up included; known answers exact. Read twice, AGREE on every item (prediction `348838b`; one prediction-side error disclosed and fixed before it was committed). **Real-data cross-check vs Zorro `ATRS(14)`, EUR/USD D1 2009-2023: PASS**, max relative 1.724e-14 over 3633 bars (pre-registered <= 1e-9; Amendment 3). (b) A 14- vs 15-bar window differs by 2-8% of the ATR level; Wilder vs this up to 2-4% on band sines (0 when TR is constant); the first Length bars are 0: a strategy's LookBack must cover Length + 1 bars (c) |
| Volatility | NATR, Ultimate Channel/Bands, VolatilityRegime | Not reviewed. **Deferred 2026-11-21, off the first template's critical path:** no channel / band stop in NNFX_Sources; NATR here is `100 * UltimateSmootherE(TR, 20) / Close` (`UltimateChannelBands.c` out-parameter), not ATR(14); possible volume / volatility slot candidates later (ATR review §1) |

### 1.2 Previous slot decisions — made on indicator-level evidence only

No strategy has ever been backtested. These were chosen by lag, signal count and
correlation, not by trading results.

**Decision 2026-10-20: all slots unlocked.** These are starting candidates — the first
indicators through the new test harness — not settled answers.

| Slot | Strategy 1 | Strategy 2 | Basis |
|---|---|---|---|
| Baseline | FAMA (MAMA's second output, (.5, .05)) — verified 2026-11-21 | FRAMA (N = 32; source default 16) — verified 2026-11-21 | Crossover counts, 10y EUR/USD D1 |
| C1 | Fisher (10) — verified 2026-11-20 (source A; saturates on long cycles) | MESA Stochastic (20,48,10) — verified 2026-11-19 (0–1 scale; source lines .2 / .8) | Indicator metrics |
| C2 | Reflex — flagged; verified 2026-11-18 (not zero-lag at T = L, §1.1) | Laguerre RSI (gamma 0.5) — verified 2026-11-19 (0–1 scale; source lines .2 / .8) | C-3b (backtest) never run |
| Stops / vol | ATR(14), MT4 definition (stop 1.5 x ATR) — verified 2026-11-22 (run 1 PASS + ATRS cross-check) | same | NNFX_Sources (A §4, B §2); decided 2026-11-21 (was Ultimate Channel, NATR from Week 13: deferred) |
| Exit | None: opposite C1 signal [V12] (template decision T1, variant 0) | same | Decided 2026-11-22 (`docs/template/NNFX_TEMPLATE_DECISIONS.md`) |

Both strategies' C1 indicators are now verified (Fisher 2026-11-20, MESA Stochastic 2026-11-19). Strategy 1's C2 (Reflex) was verified 2026-11-18, so Strategy 1's entry pair is fully verified too, as Strategy 2's (MESA Stochastic + Laguerre RSI). The baselines are verified too (FAMA and FRAMA, 2026-11-21), so **every slot indicator of both strategies except the exit (none defined) is now verified (ATR(14) for the stops verified 2026-11-22)**.

### 1.3 Infrastructure

- Repo: `eyalperel/fx-trading-systems` (public), local
  `C:/Users/eyalp/Documents/fx-trading-systems/`
- Zorro 3.11 (file version 3.1.1.2, (b) H1 session 2026-11-05), Git Bash, VS Code, Python/Jupyter (`python`, not `python3`)
- Data: EUR/USD, AUD/USD, EUR/JPY M1 (Zorro free packages, `C:/Zorro/History`); **BTC/USD H4 = Binance spot BTCUSDT 4h**
  2017-08 .. 2026-10 (`data/crypto/binance_btcusdt_4h/`, git-ignored; manifest + checks `docs/research/Data_BTCUSDT_H4_Binance.md`,
  2026-11-27). The August Kaggle BTC file and the Darwinex D1 files are superseded
  **BTCUSDT 5m** 2017-08 .. 2026-10 for VOL1 (`data/crypto/binance_btcusdt_5m/`, 966,793 bars, 33 gaps, 241 off-grid bars
  2018-02-09/10; `docs/research/Data_BTCUSDT_5m_Binance.md`, 2026-11-30)
- `docs/ZORRO_LIGHTC_GOTCHAS.md` — platform reference, keep
- `analysis/null_tests/` — seeded surrogate harness (bootstrap, fGn, IAAFT, stoch-vol)
- Sources: 102 Ehlers TASC articles; *Cybernetic Analysis* (2004); 24 PDFs in project

### 1.4 Does not exist yet

- Any strategy that passed a performance read (Strategy 1 v0 on EUR/USD: STOP, PERF1 2026-11-24; Strategy 2 v0 on EUR/USD: STOP, PERF2 2026-11-25); a defined exit indicator
- Walk-forward, Monte Carlo, or strategy-level surrogate test
- Historical (time-varying) swap / spread model (asset-list costs only, T7). **2026-12-03:** rate series located, not
  downloaded (OECD 3-month interbank, monthly, 8 currencies; `docs/research/N10_CarryDataCheck.md`); downloaded and used by
  CARRY1 (`data/rates/oecd_ir3tib/`), a rate-differential swap model (markup 0.8556%/yr), not a broker swap history
- Confirmation-set pass condition

---

## 2. Validation discipline — carried forward unchanged

1. **Dev / confirmation split.** Dev: EUR/USD D1, BTC/USD H4, EUR/JPY D1, AUD/USD D1.
   Confirmation: other majors and crosses, XAU, XAG, WTI (minors excluded). Selection
   on dev only; confirmation set untouched until a system is frozen.
2. **Pre-registration.** Criteria written and committed before the test runs.
   Amendments dated and appended, never in place.
3. **Count every variant tested** and report it with the result. *(new, Oct 2026)*
4. **A guard never seen to fire is not a guard.** Test with deliberately broken input.
5. **Test the measuring tool on a known answer first** (EMA lag = 1.50 bars).
6. **Same parameters across assets.** Per-asset retuning = overfitting.
7. **Judge an indicator by what it does**, not by what its article claims.
8. **Combinations decide.** Indicator metrics screen; backtests select (C-3b).
9. **Failures stay documented.**

---

## 3. Research results (bounded)

- **Cycle premise null test.** 64 tests, EUR/USD D1 + BTC/USD H4, one
  parameterisation, 10–48 bar band: no null rejected, min p = 0.070. Positive
  control: cycles >~4–5% of return variance would have been detected. Bounded
  result, not a general finding.
- **Slutsky–Yule.** ~20-bar zero-crossing period appears in EUR/USD, BTC and pure
  Brownian motion alike. A filter's output rhythm belongs to filter × input.
- **Volatility persists, direction doesn't.** H(returns) ≈ 0.50 on both assets;
  H(|returns|) = 0.658 (EUR/USD D1), 0.766 (BTC/USD H4).
  **Note 2026-11-28:** the PREM1 / PREM2 stochvol calibrations measured DFA(|r|) again: EUR/USD 0.821, AUD/USD 0.851,
  EUR/JPY 0.730, BTC H4 0.845 (other data files and DFA runs; PREM1 / PREM2 criteria records). (b) All six > 0.5: volatility
  persists on all 4 dev markets. (b) The two sets disagree on the same market (EUR/USD 0.658 vs 0.821): not one measurement;
  FINDINGS3's "0.66-0.85" spans both.
- **Strategy 1 v0 on EUR/USD D1 (PERF1, 2026-11-24): STOP.** 2007-2026, 325 signals, mean -0.030 signal-R at spread x2
  (t -0.87): no evidence of an edge; roughly flat before costs (c). One feed, one asset, one variant.
- **Strategy 2 v0 on EUR/USD D1 (PERF2, 2026-11-25): STOP.** Same bars, 282 signals, mean -0.048 signal-R at spread x2
  (t -1.18), total -13.5 R, -16.0 R without the best year (2008): no evidence of an edge; about -0.02 R per signal before
  costs (c). (c) Two different indicator sets in the same template both read roughly flat before costs on EUR/USD D1.
  Project-wide strategy variants tested: 2.
- **NULL1 (2026-11-25): random-timing null of the template.** C1 states circularly shifted (1,000 offsets), spread x2 +
  rollover: null medians -0.025 (Strategy 1 slots) / -0.046 (Strategy 2 slots) signal-R; PERF1 at the 42.7th, PERF2 at the
  47.5th percentile: both STOPs are ordinary draws from random C1 timing. Detection limit of one read: about +0.013 to
  +0.032 R per signal. Strategy 2 slots lose about -0.028 R per signal without spread (not investigated). **Corrected 2026-11-26 (NULL1
  Amendment 2): NULL1's x0 rows include rollover**; true zero cost is measured by DIAG1.
- **C1S1 (2026-11-25): C1-only screen, 6 readings, EUR/USD.** Best-of-six null bar +0.074: 1 pass, MAF (MAMA vs FAMA; 205
  signals, mean +0.101, t +1.48, 98.6th percentile); FSH, MSS, RFX, ROF, LRS fail.
- **C1S2 (2026-11-26): MAF unchanged on AUD/USD and EUR/JPY: STOP.** Means -0.064 / -0.064 (25th / 34th percentile of own
  nulls), negative even at zero cost. Recorded "passes on EUR/USD only". (c) The EUR/USD pass is best read as a best-of-six
  selection effect. Summary of all five studies: `docs/research/FINDINGS1_C1_Timing_D1FX.md`.
- **C1S3 (2026-11-26/27): FSH, MSS, RFX, ROF, LRS C1-only, pooled AUD/USD + EUR/JPY: 0 survivors.** Pooled best-of-5 bar
  +0.034; pooled means -0.046 .. -0.003, every one inside its own null's 5-95% (Q1-Q5 met). Recorded "no verified-library C1
  reading (6) beats random timing on the three D1 FX dev pairs" (O-a): the D1-FX C1-only line closes.
- **DIAG1 (2026-11-27): Strategy 2 slot set, random C1, true zero cost, 5 arms x 3 pairs, calendar-year jackknife.** Pooled
  A0 -0.0105 (z -0.87), EUR/JPY positive; no component (baseline, bridge-too-far, C2) meets z <= -2; random C1 alone -0.0015
  (z -0.33). NULL1's EUR/USD -0.028 = about -0.008 rollover + -0.021 one-path noise. Not distinguishable from path noise (R1-R5 met).
- **PREM1 (2026-11-27): directional predictability at q = 2-60 days, EUR/USD + AUD/USD + EUR/JPY D1.** Overlapping
  variance ratios, pooled, two-sided max|z| over 6 horizons vs a random-sign null (keeps every |r| in order): M 1.33 vs bar
  2.41 (stochvol 1.52 vs 2.46): **no horizon flagged**; pooled VR - 1 negative at every q (-0.009 .. -0.074, none significant).
  Detection bounds (planted, 90%): AR(1) phi 0.05; 20-day momentum kappa 0.30 (trend side 0.20, VR(20) about 1.23). (c) No
  strong trend memory for a trend C1 to time; a weaker premium is not excluded. Summary: `docs/research/FINDINGS2_C1S3_DIAG1_PREM1.md`.
- **PREM2 (2026-11-27/28): directional predictability at q = 2-360 H4 bars, Binance BTCUSDT 4h 2017-08..2026-10.** Single-series
  variance ratios, random-sign null, two-sided max|z| over 9 horizons, flag needs the sign in >= 2 of 3 thirds: M 3.23 vs bar
  2.59: **one flag, q = 2, reversal** (VR 0.956, rho_1 -0.044; thirds z -2.58 / -1.93 / -0.56, fading); no trend horizon
  (VR 1.17 / 1.28 at q = 240 / 360, 85th / 90th pct). Bounds: phi 0.08; kappa L20 0.30 (trend side 0.20); L120 0.80 (trend
  side 0.40; Amendment 1). Cost gate (decision N6): +0.023% gross per bar vs Binance spot 0.10% per fill: fail; mean reversion
  (B) closed. (c) No trend premise on any of the 4 dev markets above the bounds. Summary: `docs/research/FINDINGS3_PREM2_BTCH4.md`.
- **PREM3 (2026-11-28/30): directional memory inside volatility regimes, 4 dev markets, q = 2-40 days.** Regime = trailing
  20-day RMS vs its trailing 1-year median; A-1 variance ratio per regime; FX pooled and BTC families, bar 97.5th pct of
  max|z| over 10: FX M 1.35 vs 3.09, BTC M 2.92 vs 3.25: **no flag -> S** (decision 8). Bounds (planted in one regime): FX
  AR(1) 0.12 H / 0.08 L, momentum trend side 0.40, both signs 0.80; BTC AR(1) H 0.20, L > 0.30, momentum trend side 0.60 / 0.80,
  reversal side > 1.20 (blind). Cancellation check FAIL (FX; BTC not demonstrable): uninformative about opposite-sign regime
  effects (Amendment 3). (c) BTC H reversal / L trend at the 95.5th pct, stochvol row flags L: untested hypothesis, new data
  only. Summary: `docs/research/FINDINGS4_PREM3_VolRegime.md`.
- **VOL1 (pre-registered 2026-11-30, `dc6daf1`; controls PASS 2026-12-02; **read 1 2026-12-02: G1 PASS, G2 FAIL -> frozen H; C1 2026-12-02: PASS, H confirmed**): next-day realized variance forecasting, 4 dev markets.** Target
  5-minute RV (FX 17:00 New York days, BTC UTC days); models B1 trailing-22 mean, B2 EWMA 0.94, H log-HAR, T boosted trees on
  HAR's inputs (pooled, per-market level; expanding window, 1,000 training days, yearly refit; inner 20% split, 6 settings);
  QLIKE; G1 (H vs better benchmark) then G2 (T vs H), one-sided 5%, circular block bootstrap (Politis-White, floor 22), >= 3 of
  4 markets; controls first (null / power / ladder Delta 0.10-0.40). Confirmation: GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD
  with each year's dev-only fit (F-b), >= 4 of 5, one run. Predictions V1-V12 (G1 pass 85%, G2 pass 15%).
  **Data layer 2026-12-01 (run 2 PASS, `02ac18b`):** days built 5,551 / 6,331 / 4,149 / 3,363 (EUR/USD, AUD/USD, EUR/JPY,
  BTC), dropped by 9.5: 4 / 6 / 3 / 1. Amendment 1 (`f67addc`): Q1-b first return only from a price <= 96 h old (convention);
  Q2-c / Q3-s weekend-dated records left out before holiday folding; Q3-a intervals (S, S + 5 min]; 9.6 prices ask per the
  manual, not verified; Q4-a folded day = n x 288 intervals. Guard G0-a: a counted day with RV = 0 stops the build (did not
  fire). (b) Every folded day was dropped by 9.5 (7 of 7); AUD/USD / EUR/JPY print exactly at Sunday 17:00 (575 / 312 records,
  left out). Record `analysis/vol1/VOL1_data_run1_prediction.md` (run 1 FAIL: guard fired on the r1_data defect below).
  **Models 2026-12-01 (step 2, unit tests only; `475fcf1` .. `42bfefb`):** B1, B2, H, T in `tools/vol1.py`, expanding window
  with yearly refit, F-b path; no forecast on real data. Amendment 2 (`28fc387`): A2.1 a HAR row needs 22 earlier available
  days; T-1a inner validation cut by whole target dates; T-2a a market with no inner-training rows is left out of validation
  scoring (expected: BTC at the 2018 / 2019 refits); T-3a early-stopping QLIKE uses each round's validation-residual variance;
  T-4a that variance centred, n - 1, no bias term; T-5a seed 20261130, 1 thread, ties to the earliest round / first setting.
  (b) xgboost's `evals_result` keeps ~6 digits: the stopping curve is recorded at full precision instead (`12ea500`).
  **Loss, rule, bootstrap 2026-12-01 (step 3, unit tests only; `ed265e9` .. `8a86a3c`):** Amendment 3 (`26c4fb5`): A3.1 one
  row set per market (k >= 1,000), a missing / non-positive F stops the run; A3.2 better benchmark by the equal-weight mean
  over markets (tie -> B1); A3.3 resample over the union of forecast dates; A3.4 a draw with a market lacking dates counts
  against A (predicted 0); A3.5 L = max(22, ceil(PW)) per comparison; A3.6 own numpy draws, fresh default_rng(20261130) per
  comparison, p without +1. Amendment 4 (`d54f3fd`): mean F / RV = mean F / mean RV, pooled equal weight (scores V11).
  Amendment 5 (`649297c`): % improvement = 100 D / Bbar (scores V10). Amendment 6 (`f3d67f4`): arch 8.0.0 names the
  circular length column `circular`, not `b_cb` (the docs' descriptive name, taken by A3.5 without checking).
  **Read 1 (2026-12-02, `9ec5796`):** pooled mean QLIKE B1 0.253, B2 0.234 (better benchmark), H 0.194, T 0.200. G1 H vs B2
  -17.2% (per market -18.9 / -15.3 / -22.7 / -11.7% AUD/USD, BTC, EUR/JPY, EUR/USD), p < 1e-4, L 42, 4 of 4: PASS. G2 T vs H
  +3.2% (T better on BTC only, AUD/USD +27%), p 0.81, L 111, 1 of 4: FAIL. Mean F / RV H 0.95 (BTC 0.88). Recomputed
  independently (2.2e-15). Frozen system H (Amendment 13, `d636862`). **C1 (2026-12-02): PASS**: frozen H vs B2 on the 5
  USD majors -16.2% (-20.4 / -18.4 / -14.6 / -12.2 / -13.9% GBP/USD, USD/JPY, USD/CHF, USD/CAD, NZD/USD), p < 1e-4, L 27,
  5 of 5. (c) A volatility forecast, not a trading result.
  Summary: `docs/research/FINDINGS5_VOL1.md`.
- **CARRY1 (pre-registered 2026-12-03, `a5c0479` + Amendments 1-10; read 2026-12-03): G1 FAIL.** Per-pair FX carry
  (sign of OECD 3-month interbank differential, month m-2), sized 10%/yr / sqrt(252 F_H), cap 4, on VOL1 forecast days;
  costs spread x2 on daily turnover + markup 0.8556%/yr (Zorro manual units). Controls (1,600 paths): null 0/200, bound
  Sharpe 0.6 (94.5%), G2 null 0/200, G2 power 0%. Real: D +0.30 bp/day, p 0.331, AH x2 Sharpe AUD/USD +0.21, EUR/JPY +0.10,
  EUR/USD -0.07 (gross +0.33 / +0.30 / +0.10); EWMA sizing beat H sizing after costs on 2 of 3 (H |dw| ~6x). (c) Excludes a
  premium of Sharpe >= 0.6 on these pairs, not a small one; costs take 0.13-0.20 Sharpe. Summary: `docs/research/FINDINGS6_CARRY1.md`.
- **Ehlers' 2015 "pink noise"** measurement is brown noise (f⁻²).

---

## 4. Known defects — open

| Ref | Defect | Impact |
|---|---|---|
| GAP-1.35 | `data/fx/` CSVs are pre-radians-fix output; one run diverges to NaN | Week 6 notebook figures describe a filter not in the library. Decycler and BTC files unchecked |
| GAP-1.33/34 | `Test_RoofingFilter.c` has no pass criterion; returns before filters run | Test cannot fail; transient in export rows 1–72. Likely pattern across all test scripts *(unverified)* |
| GAP-1.26 | HP seeding — first output starts far from steady state | **Fixed in HighPassFilter.c 2026-11-17** (`d22ef57`, zero seed as the source). RoofingFilter re-verified 2026-11-17 (RFF run 1 PASS). MESAStochastic re-verified 2026-11-19 (MST run 1 PASS). Not yet re-verified: Decycler, RMO |
| — | MESA Stochastic exports made before `0332395` (e.g. `Test_MESAStochastic.c`, `Test_C2_LaguerreRSI.c`, `Test_LagSine.c`, `Test_RecursiveMedian.c` outputs, any notebook reading them) are on 0–100 and used the 21-bar window. `Test_C2_LaguerreRSI.c` / `Test_LagSine.c` outputs also predate the LaguerreRSI fix (`a8955d1`: price seed, shared statics) | Not comparable with the verified indicators |
| — | `Laguerre.c` (baseline filter, Fig. 14.5): file statics `lag_L0..L3` / `lag_init` shared by every call (R-1 class), reads `priceHigh` / `priceLow` itself | Not reviewed |
| — | Week 9 validation not reproducible (no tracked file reads its CSVs) | FRAMA: superseded by the 2026-11-21 verification (§1.1). Laguerre, DSMA status unsupported |
| — | `CyberCycle.c` statics may lack `cc_` prefix | Unconfirmed after four sittings |
| — | Decycler vs UltimateSmootherE — possibly the same filter | (c) 2026-11-18: probably different HPs (V.33:09 HP-A vs V.42:04 HP); USE run 1 control NCX (= x − HP-A(20)) differs from UltimateSmootherE(20) by gain 0.22. Confirm when Decycler is reviewed |
| — | `SuperSmoother2Pole.c` "First bar" comments are misleading: `Init` is `is(INITRUN)`, not the first bar (b, `include/variables.h:182`; gotchas 9d.5) | Comment only; output unaffected (H1 run 2) |
| — | Generated scripts' EXITRUN `printf` + marker file never fire (gotchas 9d.4; no marker from any run, re-confirmed SS2F run 1) | Dead code presented as a check; run cards must not rely on it. Remove or replace with a check written before `quit()` |
| — | Harness ramp-lag check assumes DC gain 1: a DC-gain error reads as lag ((x − y)/s = (1 − G)·x/s + G·τ; NC-B 35 bars) | **Resolved 2026-11-16:** HARNESS_DESIGN D4 (`032d766`): sine phase + ramp residual; ramp lag only at DC gain 1; `m_flat` generalised |
| — | Literal products folded at compile time to an unpredictable float32 (gotchas 9d.8, probe `ba54022`) | UltimateSmootherE.c fixed 2026-11-18 (`ad8eae5`). Remaining in DominantCycle.c:24–25/46–47, InstantTrendline.c:63; each spec replaces them |
| — | `L_FLOAT32` exemption is not written to the results header (lint output only) | Run records should carry every pre-registered exception; small tooling task |
| — | `.gitignore` line 13 `Results/` (meant for Zorro's folder) also matches every lowercase `results/` folder, because git runs with `core.ignorecase = true` (b, found 2026-11-24): template checker outputs (S4, P5, P6, R1a-d) were never committed; harness results were force-added | Records cited by the criteria docs existed only on disk. Force-added 2026-11-24 (PERF1 report + template results). **Resolved 2026-11-27** (branch `housekeeping-gitignore-config`): `/History/`, `/Log/`, `/Results/` anchored to the repo root; lowercase `results/` files no longer ignored (checked with `core.ignorecase = true`; no ignored file became visible) |
| — | Intermittent test errors (`test_cli` MemoryError in Claude Code's shell, ×2; once 4/144 ERRORs in Git Bash, cause not captured) | CLAUDE.md §8 now requires tracebacks + rerun; watch |
| — | `docs/indicators/SuperSmoother_Notes.md`: SS3 sections dated before 2026-11-16 describe the superseded hybrid (Key Finding 2, coefficients, SS3 table rows, SS3 Period column) | Flagged by a notice in the file; not re-measured for the corrected SS3 |
| — | `r1_data.ny_local` offset table started 2003-01-01: earlier stamps took index -1 = the last offset (EST, Nov 2027), so AUD/USD 2002 EDT records were dated one hour off (b, VOL1 data run 1) | **Resolved 2026-12-01** (`9898c08`): table from 1999, `ny_local` raises outside it. (c) Tools that read AUD/USD bars before 2003 had the shift; their traded / checked spans start 2007: not re-run |
| — | The `PI` macro is 3.14159 in Zorro 3.11 (b, `Include/trading.h:25`); used library-wide | Tiny: ~1e-6 bars of lag, ~1e-8 in filter output (gotchas 9d.2). **Decided 2026-11-06 (HARNESS_DESIGN D3): keep `PI`**; each spec records the gap in its tolerance floor |

**Inference:** given that every test script reviewed so far could not fail, the
practical status of the unreviewed library is "implemented, not verified". The
Phase 1 test harness should establish verification automatically rather than
continuing the manual review.

---

## 5. Carried forward from retired docs

Kept here because the source docs leave project knowledge (they remain in the repo).

**Known answers for the indicator harness** (computed from coefficients; matched by
simulation):

| Filter | Input | Expected | Source |
|---|---|---|---|
| SuperSmoother2Pole(20) | Flat line | Output = input (DC gain 1) | Session 2026-10-20 |
| SuperSmoother2Pole(20) | Unit sine, period 5 / 20 / 100 | Amplitude 0.0577 / 0.7042 / 0.9990 | Session 2026-10-20 |
| SuperSmoother2Pole(20) | Ramp | Lag 4.0387 bars | Session 2026-10-20 |
| RoofingFilter(48, 10) | Unit sine, period 20 / alternating (period 2) | Gain 0.8900165495219391 (phase −0.05338683922280379 rad) / ~6e-18 | RFF spec `[known_answer_T20]`, 2026-11-17. **Corrected:** the earlier 0.890038 (Week 14 Handoff 4 §8) was computed from the old code (0.707 HP), not the article; it differs by 2.1e-5. A period-2 sine cannot be built (sin(πn) = 0), hence the alternating input |
| EMA (lag reference) | Ramp | Lag 1.50 bars | README, measuring-tool check |

**D-14.1 — test data design.** Correctness tests use synthetic inputs. Real-data
checks use three small committed EUR/USD D1 slices, each named by the event it
covers, never stitched together: a splice creates an artificial bend the filter
treats as signal.

**Strategy-level validation (from roadmap v4.4, Phase 2.5).**
- Walk-forward over a 3×3 grid of training/testing window lengths; stability across
  the grid is the signal, not any single window's result.
- Surrogate test on a strategy's Sharpe: run it on ~1,000 surrogate price series
  (`analysis/null_tests/`), locate the real Sharpe in that distribution, with a
  positive control (injected known edge) so a null result has a detection bound.
- Confirmation-set pass condition is written and committed before the first
  confirmation run.

**Recurring error to avoid: one number in place of a trade-off.** Seen 5+ times in
Week 14 (SNR, "more attenuation = better", mean absolute difference as lag, mid-band
attenuation as quality). Harness and backtest reports show the trade-off as a table,
not a single score.

**Debugging method (found GAP-1.35).** Predict a value from first principles, check
it against the actual file; on a miss, find which coefficient version reproduces the
file's first rows exactly.

---

## 6. Phase 0 — complete

- [x] Step 1: project instructions rewritten (two modes, validation gate)
- [x] Step 2: this document committed as `docs/PROJECT_STATE.md` (`e151871`)
- [x] Step 3: superseded docs removed from project knowledge (21 docs; all remain in
  the repo, verified 2026-10-20). Repo reorganisation deferred to the README rewrite.
- [x] Step 4: `docs/sources/NNFX_Sources.md` — VP rules + Stonehill tests from 143 videos
  (transcripts fetched by `tools/fetch_transcripts.sh`, kept outside the repo). Numbers are
  configurable defaults; risk 0.3%–2%; dead-market mode optional, off. Stonehill numeric
  results are on their blog — fetch only for shortlisted indicators.

## 7. Phase 1 — build pipeline (decided 2026-11-03)

**Platform decision:** free Zorro, **batch scripts, one click per batch**. Move to Zorro S
(€35/month, cancel anytime) only if clicking becomes the bottleneck.
- Reason: Zorro's command-line automation (`-run`, `-train`, `-h`, `-quiet`, `-a`, `-d`, `-i`)
  is **Zorro S only** (Zorro manual, "Automatization with the command line"). Free Zorro can
  only *select* a script from the command line; [Test] must be clicked.
- Workflow: Claude Code (VS Code extension) writes a batch script that loops internally over
  indicators / assets / parameter sets and writes all results to file → user clicks [Test]
  once → Claude Code reads results and writes the next batch.
- Considered and not chosen now: Python research platform with own backtest engine (free, fully
  automatic, but leaves Zorro's built-in WFO/MC/cost model). Revisit if Light-C keeps causing
  silent bugs.
- Roles: claude.ai project chat = planning, decisions, research, review.
  Claude Code in VS Code = building and testing.

**Phase 1 steps**
1. [x] Check Claude Code in VS Code works in the repo (`git status`). Done.
2. [x] Write `CLAUDE.md` (rules Claude Code reads: validation gate, gotchas, paths, batch
   workflow). Done, `176fe70`.
3. [ ] **In progress.** Indicator harness as a batch script: known-answer checks (flat line,
   waves, ramp — §5) for SuperSmoother first, then the rest of the library, PASS/FAIL to one
   results file. H1 SuperSmoother2Pole: **run 2 PASS** (28/28 checks, NC1 + NC2 fail as
   required, 6 variants; `analysis/harness/results/H1_SuperSmoother2Pole_20261105_run2.csv`,
   `f59f6e4`). **Run 1 FAIL** (7 input guards: harness input precision — float32 literals and
   the `PI` macro) is kept in the record
   (`H1_SuperSmoother2Pole_20261105.csv`, `fd40b37`). Criteria:
   `docs/preregistration/H1_SuperSmoother2Pole_Criteria.md` (+ Amendment 1). Findings:
   gotchas §9d. Reusable harness design: `docs/harness/HARNESS_DESIGN.md`; its open points
   **D1–D3 decided 2026-11-06** (§6 there): exact √2/π under a literal-constant rule;
   per-quantity tolerances inside a floor×10 / ceiling÷10 window; keep Zorro `PI`.
   **Reusable harness built and accepted 2026-11-07** (`417da02`, branch `harness-step2`):
   reference model, checker, generator + TOML spec format, 27/27 self-tests; tool acceptance run
   reproduced H1 byte-identically (HARNESS_DESIGN §7). Run tests: `bash analysis/harness/run_tests.sh`.
   **SS2 source fidelity: run 1 PASS, 2026-11-12** (`763601e`, branch `harness-ss2f`). Spec
   `analysis/harness/specs/SS2_ArticleFidelity.toml` (`eaba250` + Amendment 1 `b941c06` + Amendment 2
   `02a6fca`); gain tol 3e-5, lag 1e-3. 28/28 real checks; NC-A, NC-B, NC1, NC2 detected on their required
   kinds; OX: 37/37 raw columns identical to H1 run 2 raw; 8 variants. Tooling 40/40 tests (checker CLI:
   `python analysis/harness/checker.py <spec.toml> <raw.csv>`). Raw sha256 `39c9ce95…a89e` (copy kept
   locally, `*_raw_run*.csv` is gitignored).
   **SS3 source fidelity + implementation: run 1 PASS, 2026-11-16** (`09c05ad`, branch `harness-ss3f`). Source
   *Cybernetic Analysis* Fig. 13.11; D1 Amendment 1 (rule 4, `9789fb5`): printed `1.738` → √3, justified by the
   book's own Table 13.4. The existing `SuperSmoother3Pole.c` was a hybrid matching neither cited source; corrected
   (`172fb4e`), hybrid kept as `SuperSmoother3Pole_Hybrid_Superseded.c` and used as negative control NCH. Spec
   `analysis/harness/specs/SS3_ArticleFidelity.toml` (`867f952` + Amendment 1 `a1dbce5`); gain tol 3e-5, lag 1e-3.
   New in this spec: IMP replay check (implementation question answered in the same run, no H1-style run needed)
   and floor guard (pass item 7). 28/28; NCA, NCB, NCL, NCH, NC1, NC2 detected on required kinds; IMP ≤ 3.4e-14;
   10 variants. Tooling 65/65 tests. Raw sha256 `eacb27cc…88f5` (local copy).
   **Order C decided 2026-11-16:** verify the indicators on the shortlisted slot path first (§1.2): MESAStochastic (C1) →
   RoofingFilter → HighPassFilter; UltimateChannelBands (stops) → UltimateSmootherE; Reflex (C2) → SuperSmoother2Pole
   (verified). Decycler deferred (used only by `Test_Decycler.c`). Steps 4–5 may be built in parallel; **no backtest
   result is read until every slot indicator in it has passed.**
   **HighPassFilter: run 2 PASS 2026-11-17** (`512781c`, branch `harness-hpf`; details §1.1 and HARNESS_DESIGN §7). New in
   this spec: D4 checks (phase, ramp residual, start-up), IMP own-model replay for every control, D5 amendment corrections.
   Workflow from now on: every run is read twice (planning-chat back-check + prediction, then checker; HARNESS_DESIGN §4).
   Tooling 198/198 tests. Raw sha256 `40dec81a…4898` (runs 1 and 2 byte-identical).
   **RoofingFilter: run 1 PASS 2026-11-17** (`d1395d3`, branch `harness-rff`; details §1.1 and HARNESS_DESIGN §7). New in
   this spec: two-parameter variants, include lists, alternating (Nyquist) input, phase gate binding (alt phase SKIP), cascade
   reference models. Read twice: planning-chat back-check agreed on every verdict row. Tooling 286/286. Raw sha256
   `edb3400f…c810`.
   **UltimateSmootherE: run 1 PASS 2026-11-18** (`41c8d76`, branch `harness-use`; details §1.1 and HARNESS_DESIGN §7). New in
   this spec: start-up seed mode `pass<n>` (the source's first-n-bars = Price rule), complement model `one_minus`, variant role `info`
   (NCL, article as printed, reported never PASS/FAIL), per-instance CurrentBar counter in the corrected .c (gotchas 9d.9). Read twice:
   planning-chat back-check agreed on every verdict and FAIL count. Tooling 361/361. Raw sha256 `b47897d9…4745c74`.
   **Decided 2026-11-18: oscillator family first (option B), Reflex before MESAStochastic.** Reason: C1/C2 are the entry signals
   (the template cannot trade without C1), their dependencies were already verified, and Reflex.c carried a live shared-state bug.
   UltimateChannelBands deferred: it reads High/Low itself (`series(priceHigh())`), so it needs a High/Low/Close signature change
   before the harness can test true range; (c) possibly off the first template's critical path if NNFX_Sources gives ATR stops
   (to check from the source, not memory).
   **Reflex: run 1 PASS 2026-11-18** (`ad487b7`, branch `harness-rfx`; details §1.1). New: HARNESS_DESIGN **D6** (oscillator check
   set: export the linear stage, trace replay with a model-MS gate, exact bound, invariance, multi-instance control, start-up INFO;
   `5087c39`); tooling `853dc20` (multi-output calls, trace/bound/invariance, shared-state replay) + `62b4e97` (out-parameters via
   local scalars, `&Y[k]` never compiled). Planning-chat prediction committed before the checker (`901b3a0`); the checker agreed on
   every verdict and all 76 control FAIL rows. Tooling 460/460. Raw sha256 `f1ab5494…1d75` (local copy).
   **MESAStochastic: run 1 PASS 2026-11-19** (branch `harness-mesa`; details §1.1). Review `3f0de96`, tooling `85b7431`, spec `0fd34ee`,
   corrected .c + superseded control + test `0332395`, Amendment 1 + script `4843ee2`, prediction `57b1abf`, results `17a8604`. New in
   this spec: three-output calls (out, Roof, raw Stoc), two-sided bound on the raw Stoc (the final output has no exact bound), gate
   on the model's HH − LL range, trace tolerance 5e-5 chosen by D2 rule 3 (the 3e-5 default failed the window). Resumed after an
   interrupted session (stash backup). Read twice: the checker agreed with the pre-run prediction on verdict, counts and compared
   values. Tooling 555/555. Raw sha256 `0c53641a…efddefda` (local copy).
   **LaguerreRSI: run 1 PASS 2026-11-19** (branch `harness-lrsi`; details §1.1). Review `6382607`, tooling `c2fcd44`, spec `824a3cc`,
   corrected .c + superseded control + test `a8955d1`, Amendment 1 + script `b85cfd9`, prediction `63d1c21`, results `15ae118`. New in this
   spec: real-valued call parameters built from integers, four columns per call (l0 / l3 / den / out) with linear checks on two outputs,
   the falling ramp, the kinds ramp_exact and startup (the source defines the start-up), the gate on the model's CU + CD, per-variant
   `skip_inputs` and the no-static pre-run lint (the shared-static control needs its seeded call on a checked input). Read twice: the
   checker agreed with the prediction on verdict, counts and every FAIL row; the prediction's ~1e-12 trace / start-up maxima came from
   its model being fed the exported %.15f x (corrected in Amendment 2). Tooling 657/657 (Claude Code shell). Raw sha256 `97125fec…2e3d`
   (local copy). Strategy 2's entry pair (MESA C1 + Laguerre RSI C2) is now fully verified.
   **Fisher Transform: run 1 PASS 2026-11-20** (branch `harness-fisher`; details §1.1). Review `bdc83da`, tooling `c1c222e`, spec `258b24a`, corrected .c + superseded control + callers + test `800c797`, Amendment 1 + script `cb93b65`, prediction `6e79c16`, results + Amendment 2 `a6debe0`; merged to main `a9e2ea4` (pushed). New in this spec: no linear stage (the normalisation divides by the range), three exported stages (raw, v1, out) each with an exact bound, a second gate on the clamp distance, kinds trigger and flat_zero, series_len 21, the shared statics are the IIR state so NCT is a real control. Read twice: the checker agreed with the prediction on verdict, counts and every FAIL row; two differences, both explained in Amendment 2 by one prediction-side omission (the back-check's IMP and must_fail loops left out the offset / scale inputs: FR20 IMP 5.262e-12, not 1.474e-12; FR10 must_fail 1.3044958329186862 at of100, not 1.304495832918544 at s100). Raw sha256 `8b8b61a0…9857a` (local copy). Both strategies' C1 indicators are now verified (Fisher, MESA Stochastic); Strategy 1's C2 (Reflex) was verified 2026-11-18, so Strategy 1's entry pair (Fisher C1 + Reflex C2) is fully verified too, as Strategy 2's.
   **MAMA / FAMA and FRAMA: run 1 PASS 2026-11-21** (branch `harness-mama-frama`; details §1.1). Review `b7bdd69`, tooling + specs `7713f5b`, corrected .c + superseded controls + callers + Amendment 1 `d0c9a23`, prediction `8c1e648`, results + Amendment 2 `3f7832f`; merged to main `ddcf11d` (pushed). New in these specs: the D7 family (adaptation variables exported next to the outputs, trace from row 1 with no warm-up cut, equivariance out(kx + c) = k out(x) + c, the hull bound, a conditioning classifier that sets which inputs are INFO), bars inputs for FRAMA (point bars and band bars x +- h), exact pi under D3 (MAMA, S1), explicit `series()` lengths for length-less series under `LookBack = 0` (gotchas 9d.10, open). MAMA: 66/66, 7/7 controls (71 FAIL rows), IMP 11/11 (<= 1.124e-10), floor 8/8, 9 variants. FRAMA: 98/98, 6/6 controls (129 FAIL rows), IMP 10/10 (<= 1.934e-12), floor 10/10, 8 variants. Read twice: the checker agreed with the prediction on verdict, counts, detections and IMP values; only ulp-level trace-maximum differences (<= 4e-15 absolute, MAMA phase / fama, FRAMA FR32 out / alpha), explained in each Amendment 2 A2.2. Raw sha256 MAMA `7c86c370…471e`, FRAMA `12c0e3bf…1d27` (local copies).
   **Stops re-scoped to ATR(14), 2026-11-21** (planning chat, user: as recommended). `NNFX_Sources.md` gives ATR-based stops (1.5 x ATR(14), A §4 / B §2.1) and five more
   ATR rules (TP1, trailing activation and distance, sizing, 1 x ATR baseline distance); no channel / band stop. UltimateChannelBands and NATR are deferred, off the
   critical path (NATR as coded = 100 x UltimateSmootherE(TR, 20) / Close, not ATR(14)). The averaging behind "ATR 14, default settings" was settled from MetaQuotes'
   installed `ATR.mq4` (simple 14-bar mean of TR, defined start-up), not from memory; Zorro's `ATR()` is Wilder's form, `ATRS()` the MT4 SMA. Review
   `docs/harness/ATR_SOURCE_REVIEW.md` + `ATR_REVIEW_MODEL.py` (AT-1..AT-7). (b) Spec-relevant: band bars with h above every per-bar move make TR constant and
   blind the averaging (s100: SMA = Wilder exactly); a 14- vs 15-bar window differs by 2-8% of the ATR level at every tested period.
   **ATR(14): run 1 PASS 2026-11-22** (branch `harness-atr`; details §1.1, HARNESS_DESIGN "D7 applied to ATR"). Review `e11270a`, tooling `2957476`, spec `bd62493`,
   ATR.c + probe + cross-check scripts + Amendment 1 `5c5d700`, prediction `348838b`, results + Amendment 2 `5250bfb`, cross-check record Amendment 3. New in this spec:
   D7 on a price-scale output (column role `scale`, `window_hull`, `known_value`, `range_bound`), a planted shared-state control (no superseded file), a pre-run
   probe for a condition only Zorro can answer, and a pre-registered real-data cross-check against a platform built-in (`ATRS(14)`: PASS, 1.7e-14 relative).
   Read twice: AGREE on every item. Tooling 950/950 (Git Bash). Raw sha256 `4f22e7c1…a441`, cross-check `8db8141c…16f4` (local copies).
   **Every slot indicator of both strategies is now verified except the exit, which has never been defined.**
   **Next: Phase 1 step 4, the generic NNFX template.** Open decisions before building (to take from the sources, not memory): (a) the exit slot (NNFX_Sources
   A §2.6: with no exit indicator, use an opposite C1 signal [V12]); the volume / volatility slot (none chosen; NATR and VolatilityRegime are unreviewed
   candidates, §1.1); the source gaps that affect coding (one-candle rule, fill model, TP1 touch vs close: NNFX_Sources "Open gaps" and A §10 / B §11).
4. [ ] **In progress.** Generic NNFX template with swappable slots and configurable defaults from `NNFX_Sources.md`.
   **Decisions T1-T11 taken 2026-11-22** (planning chat, one at a time): `docs/template/NNFX_TEMPLATE_DECISIONS.md` (`e1c0cb8`);
   plain-language summary `docs/template/NNFX_Template_Rules_Plain.md` + printable PDF (`0fad653`). Variant 0: exit slot NONE (opposite
   C1 [V12]); volume ALWAYS_YES (+ ALWAYS_NO guard stub); next-open fill; stop / TP1 intrabar, same-bar stop first; strict same-candle
   agreement; costs from the asset list at spread x1 and x2; 2% in two 1% halves, results in R; continuation with C2; catch-up with no
   day limit; T11 no magic numbers (one-at-a-time pre-registered sensitivity, every level counted). Open: NNFX Podcast Ep 39
   (one-candle rule) not among the 336 fetched videos, to fetch (T6); Strategy 2's C1 / C2 are both midline crosses, against V20 (T3).
   **Stages done 2026-11-22** (branch `template-decisions`, last commit `7018d5d`, not yet merged):
   - S0 Zorro 3.11 trade mechanics from the bundled manual (`C:/Zorro/zorro.chm`, unpacked to `C:/Zorro/manual_311/`; the older
     `zorro_help` copy is 2.70): `docs/template/ZORRO_TRADE_MECHANICS.md`; decisions M-D1 (bars close 17:00 New York: BarZone EST,
     BarOffset 1020), M-D2 (Slippage 0, 5 s as sensitivity), M-D3 (breakeven due with the close beyond entry: runner exits at the
     next open), M-D4 (project asset list `config/assets/AssetsNNFX_FX.csv` = AssetsForex.csv, account EUR, 100,000 start).
   - S1 `strategies/template/NNFX_Config.h` (every number named, source-labelled, integer-built) + `tools/lint_literals.py` (23 tests;
     planted label / decimal guards fire).
   - S2 `analysis/template/reference_engine.py` (independent Python implementation of T1-T11): 31 hand-calculated scenario tests incl.
     short mirror and config agreement; mutation check 7/7 real bugs caught, 2 equivalent mutants (`analysis/template/README.md`).
   - S3 probe `strategies/tests/TPL_Probe.c` + `tools/make_scenarios.py` (synthetic scenarios as `.t6` intraday paths + states CSV +
     expected trades): **run 6 PASS, all predictions** after 5 recorded runs and 5 amendments (`docs/template/TPL_Probe_Prediction.md`).
     Confirmed: next-open fill (Fill 3), entry-bar exits need TICKS (**T5 amendment: `nx_TicksOn = 1`**; the engine keeps T5.2, scenario
     A3HF documents the TICKS-order difference), stop / TP at the level, breakeven via `TradeStopLimit`, 17:00 NY bars across DST.
     Gotchas 9d.11-9d.15 (float trade fields in `strf`, TICKS, synthetic history naming, partial first bar, end-of-history close).
   **S3 template + S4 equivalence, 2026-11-23** (branch `template-decisions`; commits `356315a`, `b3f31f9`):
   - Decisions in this sitting (planning chat, one at a time): layout + event-order mapping (architecture A:
     Zorro executes, `nx_bar()` decides at each close, a statement-by-statement port of the engine's step 3);
     **M-D5** `Hedge = 2` (Zorro never closes a trade itself, so a missing exit shows); scenario set d (30 long
     + 30 short mirrors, new reversal scenario R1); planted-bug controls inside the same click; **M-D6**
     `StartWeek = 71700` (Sunday 17:00 New York).
   - Code: `strategies/template/NNFX_Slots.h` (slot states per closed bar, SCRIPTED source, volume / exit modes),
     `NNFX_Template.h` (per-asset arrays, no statics; halves matched by `TradeInt` tags because `TradeID` is 0
     while pending; exit reasons from Zorro's trade flags); config codes and switches in `NNFX_Config.h`
     (lint clean); `strategies/tests/TPL_Equivalence.c` (64 assets, compile-only switch);
     `tools/make_scenarios.py` (D/E/R1 scenarios, mirrors with explicit intraday order, padding guard,
     common last day, generated include); `tools/compare_equivalence.py` + 18 tests (each planted defect seen
     to flip the verdict). Engine tests 32/32 (R1 catches a bug no earlier test caught).
   - Criteria `docs/preregistration/TPL_Equivalence_Criteria.md` (committed before run 1; Amendment 1 before run 2).
     **Run 1 FAIL** (setup): Zorro's week starts Sunday 23:00 in the BarZone (gotchas 9d.16) and bars follow the
     first asset (9d.17). **Run 2 PASS, all predictions met:** 60/60 real scenarios, 4 DOC (A3HF / A3HFM TICKS
     order), 40 entry-only, 4/4 controls detected, largest fill difference 1.4e-8 (tolerance 1e-5).
     Confirmed (b): close-sent exits fill at the next open (Fill 3); a stop set beyond the price fills at the
     next tick (= the M-D3 exit price); real EUR/USD 2024 opens Sunday 17:01-17:09 New York.
   **P5 costs, 2026-11-23** (commits `4c10fec`, `8f5d947`, `4156cf6`): `strategies/tests/TPL_Costs.c` (8 scenarios x
   costs off / on, one click), `tools/check_costs.py` + 8 tests; template HALF rows carry profit / rollover /
   commission / spread / units, `nx_costs_apply()` applies the T7 multiplier from a stored base. Criteria
   `docs/preregistration/TPL_Costs_P5_Criteria.md` (+ Amendments 1-2). Run 1 FAIL (Q1 guard: synthetic names not
   Forex, costs per contract; `PROBE_AssetType`: only real pair names are Forex, gotchas 9d.18), run 2 FAIL (criteria
   tolerance), **run 3 PASS** (byte-identical to run 2). Found (b): every half pays one spread against its recorded
   fill; a long TP1 triggers at about bid = level (M-D7, accepted); short levels from the ask entry; rollover per bar
   day (17:00 New York), weekend days included, after 12 h (gotchas 9d.19). Cost assets: real pair names with a
   `syn` history suffix (`History = "*syn.t6"`), so no real run can load them.
   **P6 sizing, 2026-11-23** (commits `1cc7f3e`, `f315f77`, `2b22994`): decisions M-D8 (template computes lots:
   floor(Equity x 1% / (1.5 x ATR pips x PIPCost)) per half; refuse below 1 lot, risk above 1%, margin above Equity;
   `Capital` 100,000; fixed asset-list PIPCost = 2025-07-28 rates, per-bar conversion later; MarginCost from
   leverage 20 at entry). `nx_size()`, SIZE / ACCT log rows; probe `strategies/tests/TPL_Sizing.c` (15 synthetic
   assets, `History = "*sz.t6"`), `tools/check_sizing.py` + 8 tests; criteria `docs/preregistration/TPL_Sizing_Criteria.md`.
   **Run 1 PASS**: hand-calculated lots 66 / 77 / 11474, all 3 guards fired, mutant detected; Equity at a decision
   holds every asset's state at this bar's close (timing TA). Open (b): `MarginTotal` fits neither MarginCost model
   (<= 0.2% off). Regressions after P6: TPL_Equivalence run 4 and TPL_Costs run 4 byte-identical to run 3.
   Housekeeping: S4 run 3 regression after P5 PASS; gotchas §1.3 prefixes `tpc_`, `pat_`, `tsz_`, `nxz_`; 9d.19
   reworded to M-D7; P5 run-1 files moved to `History/_to_delete/`.
   **R1 EUR/USD real data, 2026-11-23/24** (branch `eurusd-r1`; decisions R-D1..R-D7 in NNFX_TEMPLATE_DECISIONS; criteria
   `docs/preregistration/TPL_R1_Criteria.md` + Amendments 1-2): mechanics only, no performance read (R-D1). Strategy 1 variant 0
   (`NNFX_Strategy1.h`: FAMA (.5, .05), Fisher 10, Reflex 20, ATR 14), EUR/USD M1 2005-2026, trades 2007-04-01..2026-05-29,
   TR_FRC on. Python side `tools/r1_data.py` (17:00 NY bars, dedup of repeated M1 records, holiday folding), `r1_replay.py`
   (engine + M1 layer), `check_r1.py` + 21 tests. **R1a run 1 FAIL** (bar rule, holidays, INITRUN series state, Error 047),
   **R1a run 2 PASS** under Amendment 2 (Error 047 "no 2004 history" accepted only with every bar matched): 650/650 halves equal
   the independent replay, indicators equal the models (<= 5.6e-16), sizing / Equity / profit exact. **R1b run 1 PASS** (cost
   identity and whole-day rollover on 650 halves). Regressions: S4 run 5, P6 run 2 byte-identical; P5 run 5 PASS with 2 long-TP
   fills moved 7e-7 (Zorro rounded fills to 0.1 pip before TR_FRC). Gotchas 9d.20-9d.23.
   **Step 5, 2026-11-24** (`docs/preregistration/STEP5_HandChecked_Trades.md`): 10 R1a trades (one per exit combination,
   both same-bar days; seed 20261124) + one bridge-too-far refusal, every rule checked, decisive highs / lows confirmed against
   exchangerates.org.uk / poundsterlinglive.com within 0.4 pip: **PASS**. Pullback entries never occurred (S4 covers them).
   Observation: several outcomes hang on < 4-pip margins: test sensitivity to a second EUR/USD data feed later.
   **PERF1, 2026-11-24** (branch `perf1-strategy1`; criteria `docs/preregistration/PERF1_Strategy1_EURUSD_Criteria.md` `8c28490`
   + Amendments 1-3): first performance read of Strategy 1 variant 0 on EUR/USD, decided before looking (what is reported, data,
   verdict rule at spread x2, one-feed note). `tools/perf_report.py` (51 tests: hand-calculated items, planted target-risk
   defect, four verdict guards). Logging-only template change (REFUSED rows, INFO Tp1Atr; `d49c581`); regressions S4 run 6,
   P5 run 6, P6 run 3 PASS (P6: 3 REFUSED rows = 3 ERROR rows); **R1d** (x1) PASS with K7 650/650 HALF rows = R1b;
   **R1c** (x2) PASS. **Read 1: STOP** (b): 325 signals, mean signal-R -0.030 at x2 (t -0.87), total -9.87 R, -12.87 R without
   the best year (2007); x1 mean -0.024. (c) No evidence of an edge; roughly flat before costs (approximate). Report
   `analysis/template/r1/results/PERF1_read1_report.md`. Disclosures: step-5 trades, 3 R1b rows + row counts, Zorro's summary
   seen after R1d (A3.1). **Strategy variants tested: 1.** Strategy 1 is not tuned on EUR/USD (P-3).
   **PERF2, 2026-11-24/25** (branch `perf2-strategy2`; criteria `docs/preregistration/PERF2_Strategy2_EURUSD_Criteria.md`
   `6eade39` + Amendments 1-6). **T3 amendment 1** (decided 2026-11-24, option B): Strategy 2 C1 = MESA Stochastic vs SMA(10) of
   its own output, two-lines cross [V18, V20]; C2 Laguerre RSI 0.5 midline unchanged; bridge-too-far on (V34). SMA computed by
   our own code, Zorro `SMA()` as cross-check X1 (decision 2a); mechanics gate = R1 pattern (decision 2b). Built:
   `NNFX_Strategy2.h` + config, `TPL_R2_EURUSD.c`, `tools/r2_replay.py`, `tools/check_r2.py` (+ IND column-count guard),
   engine records bridge-too-far refusals, `perf_report.py --read perf2`. **R2a run 1 FAIL** (IND format miscount, holiday
   market fills: gotchas 9d.24 corrected, 9d.25; `r1_replay.open_fill` skips holiday-dated records, R1a run 2 re-checked
   PASS), run 2 checks PASS with a stray IND column, **run 3 PASS** (gate run); **R2b (x1) PASS**, **R2c (x2) PASS**: 564
   halves = the independent replay, 158 bridge-too-far refusals equal, X1 exact. **Read 1: STOP** (b): 282 signals, mean
   -0.048 at x2 (t -1.18), total -13.52 R, -16.01 R without 2008. Report `analysis/template/r2/results/PERF2_read1_report.md`.
   Disclosures: dry-run entry-kind / refusal counts (A2), Zorro's costs-off summary of R2a (A3.1). **Strategy variants
   tested: 2.**
   **Decision N1 (2026-11-25, user: as recommended): C -> B, with D alongside.** C: the template's null distribution first
   (verified Python engine, random C1 states, costs, many runs, positive control: what "no edge" looks like under this money
   management, and what edge a ~300-signal read can detect). B: then VP's slot-by-slot method (C1 alone with the ATR money
   management across dev pairs, then C2 by C-3b of `C2_Selection_Criteria_PreRegistered.md`, then the rest; (a) A §5.1).
   D: EUR/JPY and AUD/USD M1 into Zorro. Options not taken: A (re-run both stopped strategies on other pairs: a search over
   pairs, C2 criteria A1.4). C's pre-registration is decided one point at a time.
   **NULL1, 2026-11-25** (`docs/preregistration/NULL1_TemplateNull_Criteria.md`, decisions C1-C6): Python engine with costs
   (V1 PASS vs Zorro), C1-only mode (`baseline_mode = "off"`, V3 tests), circular-shift null, drift-injection positive
   control, fast vectorised M1 resolver (Amendment 1, proven identical). **Read 1** in §3. Tools `tools/null1.py`,
   `null1_report.py`.
   **C1S1, 2026-11-25** (`C1S1_C1Screen_EURUSD_Criteria.md`, K = 6, rule R-b, max-statistic null): **read 1: 1 survivor, MAF.**
   Tools `tools/c1s1.py`.
   **Step D data, 2026-11-26:** AUD/USD (2002-2026) and EUR/JPY (2010-2026-01-15, quote hole 2017-12-11..2018-01-01) M1 from
   Zorro's free history packages into `C:/Zorro/History`; EUR/USD files unchanged.
   **C1S2, 2026-11-26** (`C1S2_MAF_OtherPairs_Criteria.md`, decisions P1-P4): `TPL_BARS_PAIR.c` (bars + MAMA / FAMA / ATR, no
   trades), `tools/check_bars_pair.py`, `tools/c1s2.py`. VB checks: AUD/USD PASS; EUR/JPY FAIL (Zorro's 3 flat filler bars in
   the quote hole, gotcha 9d.26) -> Amendment 1 (Python takes Zorro's filler bars as logged, `r1_data.insert_fillers`) -> PASS.
   Offsets and null runs committed before the read. **Read 1: MAF STOP** (§3).
   **FINDINGS1, 2026-11-26** (decision N2: A): write-up of PERF1, PERF2, NULL1, C1S1, C1S2
   (`docs/research/FINDINGS1_C1_Timing_D1FX.md`). Counts: full-strategy variants 2; C1-only readings 6 on EUR/USD + MAF on 2
   more pairs.
   **C1S3 + DIAG1, 2026-11-26/27** (decision N3: B + D; branch `c1s3-pooled-c1-screen`; criteria
   `C1S3_FiveC1_Pooled_Criteria.md` (P-a, V-a, O-a, Q1-Q5), `DIAG1_S2Slots_ZeroCost_Criteria.md` (G-a, J-a, R1-R5, Amendments
   1-2)): `TPL_IND_PAIR.c` + `tools/check_ind_pair.py` (VW2 PASS both pairs), `tools/c1s3.py`, `tools/diag1.py`; tools tests
   193. NULL1 Amendment 2 (x0 rows include rollover). Reads in §3.
   **Decision N4 (2026-11-27, user: as recommended): P + W.** **PREM1** (`PREM1_D1FX_Predictability_Criteria.md`: N-a, H-a,
   S-a, PC-a, outcome mapping, U1-U6, Amendment 1 kappa ladder): `tools/prem1.py` + 12 tests (tools 205); read in §3.
   **FINDINGS2** (W): `docs/research/FINDINGS2_C1S3_DIAG1_PREM1.md`.
   **Decision N5 (2026-11-27, user: as recommended):** PREM2 = PREM1's method on BTC H4 before any BTC template build; data
   source B-a (Binance BTCUSDT 4h; quote USDT, not USD (c)). `tools/fetch_binance_klines.sh` (CHECKSUM per month; MISSING and
   BADSUM / repair guards seen to fire); 111 months, 20,160 bars, 9 gaps before 2020-03 (17 bars, longest 32h 2018-02-08).
   **PREM2, 2026-11-27/28** (branch `prem2-btc-h4`; criteria `docs/preregistration/PREM2_BTCH4_Predictability_Criteria.md`
   `1fcbe7c`: G-a gaps kept, H-c q = 2..360 bars, S-2 thirds rule, P-3 AR(1) + momentum L20 / L120, U1-U9, outcome mapping O;
   Amendment 1 L120 ladder +-0.8 / 1.0 / 1.2): `tools/prem2.py` + 20 tests (written outside the planning chat after the criteria
   commit, reviewed before any run; K3 gap lengths added; tools 225); K3 PASS; runs `2265174`, `9253b78`; **read 1** `c0cda8d`
   (§3); decision N6 (A + cost gate; gate fail, B closed); **FINDINGS3** (`docs/research/FINDINGS3_PREM2_BTCH4.md`).
   **Decision N7 (2026-11-28, user: as recommended): V1 + S.** PREM3 = directional memory (PREM1 / PREM2 variance ratios)
   tested separately in high- and low-volatility states on the 4 dev markets, outcome mapping pre-registered; no flag = stop
   price-timing research on this dev set (S). Not chosen: V2 (volatility targeting; (b) the template already sizes by ATR, 1%
   per 1.5 x ATR(14) stop, P6). Reason (c): sizing or a filter can only lift a zero-mean signal if the mean differs by regime;
   PREM1 / PREM2 tested direction over the whole history only, so opposite-sign regime effects could cancel unseen.
   Prediction (c): ~20-25% that any regime x horizon flags; if one does, reversal in high volatility more likely than trend.
   Branch `prem3-vol-regime` from `7231c5e`. **PREM3 pre-registered 2026-11-29** (`docs/preregistration/PREM3_VolRegime_Criteria.md`;
   decisions 1-8 R-a, A-1, H-b, P-b, F-b + 2,000 draws, PC-a, U1-U10, M-a; user: as recommended on each). **Next: build
   `tools/prem3.py` + `tools/tests/test_prem3.py`** (run order 2), reviewed line by line before any run.
   **PREM3 build + runs (2026-11-29/30):** `tools/prem3.py` + 35 tests (tools 260); Amendment 1 (clarifications), K4 PASS
   (U1 2.2e-15), nulls (bars 3.091 / 3.245), stochvol, positive control (BTC run interrupted by a restart, rerun, first 4,962
   rows byte-identical), Amendment 2 (ladder extension, explosive rows, unreached bounds), FX cancellation FAIL, Amendment 3
   (read with limited claims); **read 1 `cb4dd0a`: no flag -> S**; FINDINGS4. **Next: Decision N8** (planning chat, one
   decision at a time): a direction outside price-timing on this dev set. Kept untested, new data only: BTC H reversal /
   L trend (PREM3); BTC reversal after > 3 sd 4h moves (PREM2). Confirmation set untouched; full-strategy variants 2.
   **Decision N8 (2026-11-30, user: as recommended): V**, a volatility forecasting component (not price-timing): options V
   (chosen), N (new dev markets for price-timing), F (forward data for the 2 kept BTC hypotheses), X (carry / cross-sectional,
   clashes with the split), P (portfolio consolidation). Reason (c): volatility is the one property that persists on all 4 dev
   markets; first study designed to reach the confirmation set; a component, not a P&L system. **VOL1 pre-registered**
   (`docs/preregistration/VOL1_RVForecast_Criteria.md`, `dc6daf1`; points 1-12 + D-a, each as recommended; citations sourced,
   2 kept 'secondary'). Availability: xgboost 3.1.3, arch 8.0.0 (Politis-White) present; confirmation majors not on disk, by
   design downloaded only after the freeze (D-a). BTC 5m downloaded and checked (`30ba95b`). **Next: build `tools/vol1.py` +
   tests, data layer first** (9.1-9.8 guards), then models, bootstrap, controls; reviewed before any run.
   **VOL1 step 1, data layer (2026-11-30/12-01):** Amendment 1 `f67addc` (Q1-b, Q2-c, Q3-a + Q3-s, 9.6 record, Q4-a; user: as
   recommended on each); `tools/vol1.py` data layer + 20 tests, guard G0-a, predictions (`d3143bf`); data run 1 FAIL (AUD/USD:
   "interval outside its segment" = `r1_data` offset table from 2003, fixed `9898c08` + 5 tests; 2 Windows-only `test_prem3`
   errors fixed test-side `9a8f68b`; tools 285 OK); **data run 2 PASS** (`02ac18b`, outputs committed). **Next: step 2, models**
   (B1, B2, H, T, yearly refit, back-transform, F-b path behind the freeze hash; QLIKE / EWMA-by-hand / leakage U-checks).
   **VOL1 step 2, models (2026-12-01): PASS on unit tests.** Commits 2.1 `475fcf1` (RV series, 9.5 skip, HAR inputs), 2.2
   `316b004` (B1, B2), 2.3 `feb24b9` (H pooled OLS), 2.4 `be20aa7` (expanding window, leakage seen to fire), Amendment 2
   `28fc387` (T-1a .. T-5a + A2.1; user: as recommended on each), 2.5 `0c9860b` (QLIKE, tuning pieces), 2.6 `12ea500` (T
   xgboost; first run 2 errors: the curve-vs-reprediction guard caught xgboost's rounded `evals_result`, fixed before
   commit), 2.7 `42bfefb` (F-b + freeze-hash guard, seen to fire; guard tests fail with the guard disabled). Tools 327 OK.
   V1 (U-checks pass first time, 80%): **met, with a note**: every §11 U-check passed on its first run except T's leakage
   test, which errored on the precision bug above, not on leakage. Decided: no model run on real data before steps 3-4
   (the first real run is the decisive one). Step 3: done (below).
   **VOL1 step 3, loss / rule / bootstrap (2026-12-01): PASS on unit tests.** Readings §8-§10 leave open decided one at a
   time and committed before the code (user: as recommended on each): Amendment 3 `26c4fb5` (A3.1-A3.6), Amendment 4
   `d54f3fd` (A4.1, found while writing 3.1: V11 scoring), Amendment 5 `649297c` (A5.1, V10 scoring). Commits 3.1 `ed265e9`
   (`align`, `mean_ratio`; 5 tests), 3.2 `8d18737` (`mean_qlike`, `better_benchmark`, `compare`, `decide`; 3 tests), 3.3
   `8a86a3c` (`pooled_diff`, `block_length`, `cbb_indices`, `boot_stats`, `bootstrap_p`, `gates`; 11 tests). Guards seen to
   fire (each disabled in turn, its test fails): A3.1 missing F and mismatched rows, floor 22, A3.4 empty-draw count, last-
   block length. First 3.3 suite run: 2 arch tests failed (`KeyError: 'b_cb'`; prediction 346 OK at 85%: **missed**); arch
   8.0.0 returns columns `stationary`, `circular`: Amendment 6 `f3d67f4` (A6.1, label only, rule unchanged), then 346 OK.
   Tools 346 OK. No model run on real data. Step 4: done (below).
   **VOL1 step 4, controls (2026-12-01/02): PASS.** Readings §11 leaves open decided before the code (user: as recommended):
   Amendment 7 `aaa2f26` (A7.1-A7.9: real calendars with dropped rows simulated then removed, 288 normal returns per day,
   log-HAR inputs from simulated available RV, independent markets, calibration written unread, 1,000 paths with log-HAR
   shared by C-G1-power / C-G2-null, per-path bootstrap seeds, ladder threshold = real training median, pass = §9 rule).
   Found while building, each decided before any real RV was read: Amendment 8 `efe53ab` (A8.1: §11's ladder explodes or
   depends on RV units; shifted kink, slope b_d above c_m, b_d - Delta at or below); Amendment 9 `03df99e` (A9.1: constant
   variance is not a null for G1, H wins 20 / 20 toy paths by estimation precision; EWMA truth, B2 = planted variance).
   Simulator `fdb4326`; timing (D) one path 68 s, T 98% of it; Decision 8: local, parallel workers, resumable with per-path
   hashes; runner + calibration `5382267`; calibration `3928660`. Run: C-G1-null 0 / 200 (V2 2-6% missed low, as A9.1
   expected), C-G1-power 200 / 200 (V3 met), C-G2-null 0 / 200 (V4 met), ladder 0% / 0% / 31.5% at Delta 0.10 / 0.20 / 0.40;
   Amendment 10 `091a7b2` (A10.1: one rung 0.80, then stop) -> 99.5%, **detection bound Delta 0.80** (V5: "0.40 or
   unreached" bucket; modal 0.20 missed). Two attempts stopped on Windows memory (15 and 8 workers), resumed with hash
   checks. (c) G1 works as designed; G2 has low power: a real-data G2 fail means only that no threshold effect smaller
   than about 0.80 could be seen. Calibration values published in the record (in-sample slopes sum 0.926). Record:
   `analysis/vol1/VOL1_controls_run_prediction.md`. Control draws 1,200. Stage C: done (below) (read the 2 secondary sources,
   real-run predictions + run record, the one real run: G1, then G2 if G1 passes).
   **VOL1 Stage C, the real read (2026-12-02): G1 PASS, G2 FAIL -> frozen H.** Amendment 11 `a1ce942` (the 2 'secondary'
   sources read: RiskMetrics 0.94 p. 97, chosen by RMSE on squared returns; Patton 2011 Prop. 1 / eq. 24, QLIKE = b = -2; (b)
   QLIKE's two forms give identical D, p and verdicts, only A5.1's % depends on the form); Amendment 12 `23bcf3f` (A12.1 T fitted
   only if G1 passes; A12.2 guards: CSV hashes, prediction record committed, no second run). Code `tools/vol1_real.py` + 10
   tests `17b2734` (every guard and the A12.1 order seen to fail its test when disabled); tools 386 OK. Predictions
   `f9b755d` (V7-V11 restated; added ones labelled made after the calibration values were seen). **Run 1** (64 s): G1 H vs B2
   -17.2%, p < 1e-4, 4 of 4; G2 T vs H +3.2%, p 0.81, 1 of 4; results + scoring `9ec5796`. Scoring: V8, V9, V11 met; V7
   met for G1 (L 42) / missed for G2 (L 111); V10 "within +-2%" missed; added 11 of 14 met (missed: G1 range -15 .. -3%,
   L at the floor, B1 within 5% of B2). FINDINGS5 `docs/research/FINDINGS5_VOL1.md`.
   **Decided 2026-12-02 (user: as recommended): Stage D before N9.** **VOL1 Stage D, confirmation (2026-12-02): C1 PASS.**
   Amendment 13 `d636862` = the freeze (A13.1 H = run 1's 22 yearly fits read from the JSON, sha256 checked; A13.2
   FREEZE_HASH written by `5c00993`; A13.3 data; A13.4 >= 4 agreeing markets, 4 of 4 if one major is short; A13.5 one run).
   Item 18: `tools/zip_list_remote.py` read the 4 free packages' file lists by HTTP Range (5 of 5 majors; NZD/USD only in
   Forex-28, 2023-2024 missing; USD/CHF / USD/CAD 2020 duplicated in Forex-28). Amendment 14 `9719e03` (one export per
   market; NZD/USD gap rules unchanged; range extraction, 115 files, manifest `c2c98c9`). Data attempt 1 stopped on the
   repeat-record guard (USD/JPY: 2 repeats differ); 6 conflicts of ~111,000 over the 5 majors; Amendment 15 `d2951e8`
   (keep the first; the build must show every day's RV bitwise identical with the other record; code `dc34114`); attempt
   2 complete (6,331 days per main major, NZD/USD 3,630; `8ed9166`). C1 code `a288034` (+7 tests, every guard and the
   A13.4 rule seen to fail when disabled); predictions `85f463b`; **run: H vs B2 -16.2%, p < 1e-4, L 27, 5 of 5: PASS**;
   V12 and 11 of 11 added predictions met; recomputed independently (2.2e-15). Tools 409 OK. Confirmation runs 1 (USD
   majors; crosses, XAU, XAG, WTI untouched). Merged to `main` (`4429b60`).
   **Decision N9 (2026-12-02, user: as recommended): (a) package VOL1 as the portfolio piece; the next premise is a
   separate decision (N10).** Options not taken now: (b) re-open NNFX price-timing with H as the sizing / stop input
   (c: H only reshapes the risk of an edge that exists; none found); (c) a premium-bearing strategy using H, FX carry with
   volatility scaling the leading N10 candidate, gated by a data check (historical swap / rate series, §1.4); (d) a new
   dev set for price-timing. Packaging: `docs/research/VOL1_SUMMARY.md`, figures (`analysis/vol1/make_figures.py`, from
   the committed CSVs, checked against the run JSONs), README status + Research section; `.gitattributes` keeps
   `analysis/vol1/results/**` byte-exact (b: the Windows checkout of `main` had rewritten them with CRLF, so their sha256
   no longer matched the records). **Next: decision N10.**
   **Decision N10 (2026-12-03, user: as recommended): A1, per-pair FX carry, volatility-scaled by H**, gated by a data
   check. Not taken: A2 cross-sectional carry (3 FX dev pairs = 4 currencies; would need a time split, against §2.1), B
   volatility-managed exposure to another asset (fallback), C new dev set for price-timing, D stop. **Data check: PASS**
   (criterion and 80% prediction written before looking; met): OECD 3-month interbank, monthly, on FRED for all 8
   currencies (JPY from 2002-04); BIS daily policy rates exist but break inside the span (JP no-policy periods, EA MRO vs
   deposit rate, CH 2019). Record `docs/research/N10_CarryDataCheck.md`; constraints carried from
   `Swap_Cost_Modelling_Open.md` (carry vs trend confound, an unwind inside the window, NNFX framework change).
   **R-a (user: as recommended):** OECD 3-month interbank monthly = signal and accrual; BIS daily = cross-check.
   **CARRY1 pre-registered 2026-12-03** (`docs/preregistration/CARRY1_FXCarry_Criteria.md`; decisions 1-8 R-a, Q-a,
   S-a + L-2, V1-a + V2 + V3, K1-a + K2-a, G-b + paired Sharpe G2, controls + P-a, C-a; user: as recommended on each).
   **CARRY1 build and read (2026-12-03, branch `carry1-prereg`):** Amendments 1-10 (O5 rollover units from the Zorro 3.11
   manual, MARKUP 0.8556%/yr; O1/O2 returns; O3/O4/O7 download, gaps, accrual; download attempt 1 interrupted, all-or-nothing
   fetch; EUR/USD + GBP/USD windows end 2026-01, US 2020-04 carried forward; A6 mechanics; A7 controls; A8 gate readings; A9 run
   order; A10 controls results, X-a, step-5 guards). Rates committed `4005974` (8 OECD series, manifest). `tools/carry1.py` steps
   1-5 + 48 tests (every guard and mutation checked; three surviving mutations found and fixed by new tests). Rates report
   `867e809` (P2, P17 met); controls `3ad0e56`; **real read `3f7edc0`: G1 FAIL** (§3). Scoring in
   `analysis/carry1/CARRY1_real_run_prediction.md`. Tools 457 OK. Counts: dev real runs 1, control paths 1,600, full-strategy
   variants 5 (2 + CARRY1's 3 arms). Confirmation: USD majors unread for returns; crosses, XAU, XAG, WTI untouched.
   **Decision N11 (2026-12-03, user: as recommended): (a) consolidate**: merge `carry1-prereg`, one-page
   `docs/research/CARRY1_SUMMARY.md` + 2 figures (`analysis/carry1/make_figures.py`, checked against the run files), README
   status + Research section. Not taken now: (b) diversified carry over 8 currencies (needs a time split; spends the crosses),
   (c) a rebalancing band (needs data other than the spent dev pairs), (d) end research. Merged to `main` (`ba7b2b0`).
   (b) The Windows checkout of `main` rewrote CARRY1's LF files with CRLF; the rate-file hash guard fired (2 test errors);
   `.gitattributes` now keeps `data/rates/**`, `analysis/carry1/**`, `tools/carry1.py` byte-exact (`e4a5d62`); after
   re-checkout `tools/check_carry1_hashes.sh` OK on all 11 hashed files; tools 457 OK.
   **Decision N12 (2026-12-03, user: as recommended): (d) close the research phase.** README rewritten to the current
   record (instrument split with its use so far, the indicator / NNFX phase in one table, VOL1, CARRY1, reproduction).
   Open for any later study, each needing its own pre-registration: diversified carry over 8 currencies (time split; would
   spend the crosses), carry with a rebalancing band, the untested BTC hypotheses (PREM2 / PREM3, new data only).
   **Was the next step:** Decision N7, the next research question (planning chat, one decision at a time). Options in FINDINGS3: volatility
   (the one property that persists on every dev market) or stopping price-timing research on this dev set. Untested idea kept:
   reversal after > 3 sd 4h BTC moves (post-read subgroup, new data only). Not to be done: building a BTC trend template
   (mapping O), tuning anything on PREM2 numbers.
   **Done (was the handoff, 2026-11-27):** PREM2 pre-registration on branch `prem2-btc-h4`, one decision at a time, reusing
   `tools/prem1.py` (VR estimator, random-sign null, planted controls). Open points to decide: bar alignment and the treatment
   of returns across the 9 gaps; horizons in H4 bars (PREM1 used 2-60 days; H4 = 6 bars a day, 7 days a week); one series (no
   pooling) so S-a becomes a single-series max|z|; seeds; predictions; what a result leads to (BTC template build vs stop). **Earlier:** Decision N3, the next research question, one decision at a time. Open options (FINDINGS1): the five other C1
   readings on AUD/USD + EUR/JPY with a pooled max-statistic null; another slot or market (exits / trailing, baseline as a
   filter, BTC/USD H4); why the Strategy 2 slot set loses R without spread (rollover in: NULL1 Amendment 2). Not to be done: tuning MAF or any stopped strategy, or
   choosing variants from subgroups.
   **Earlier next (before N1, done):** decide the next step after two STOPs, one decision at a time (planning chat). Not to be done: tuning either
   strategy on EUR/USD or choosing variants from the PERF1 / PERF2 subgroups. Phase 2 items (T11 sensitivity, other dev pairs,
   walk-forward, surrogates, second data feed) apply only to a system that passes a read. Small open items: stale comment
   `NNFX_Config.h:156` "(Strategy 2: 0)" (value 1 is right; **fixed 2026-11-27**, comment only); PERF1 header start date
   "2007-02-01" vs the 2007-04-01 its runs used (noted in PERF2).
   **Open:** `MarginTotal` mechanism (P6 run 1 observation).  dev-set history: `C:/Zorro/History` holds EUR/USD (2005-2026), AUD/USD (2002-2026), EUR/JPY (2010-2026-01-15) M1; BTC: Binance 4h zips (above). Old download leftovers and `History/_to_delete/` removed 2026-11-27. `.gitignore` `Results/` matching `results/`: fixed 2026-11-27 (anchored). NNFX Podcast
   Ep 39 (one-candle rule) to fetch.
5. Backtest engine checks on hand-calculated trades (stop, 1×ATR half exit, breakeven,
   trailing after 2×ATR) before any strategy result is trusted.

---

## Appendix — chat inventory (for archiving)

Done 2026-10-20. Chats are renamed rather than archived (claude.ai has no archive).
A `[ARCHIVED]` chat is history; where it conflicts with this document, this document wins.

| Prefix | Chats |
|---|---|
| `[REF]` | Ehlers price decomposition premise (null-test design); Claim Audit (CV and interview gaps) |
| `[ARCHIVED]` | Roadmap review; Unified FX/crypto roadmap; Integrating FX and crypto plans; Weeks 5, 6, 7 (MAMA), 8, 9, 10, 12, 13 (NATR/Channels/RSIH/Laguerre) |
| Deleted | Weeks 1, 2, 3-4, 4 Day 3-6, 7 part b, 13 Volatility & Bands; Cross-asset validation spec; rehaul_10_08_2026; Week 14 Session 1 parts 1–5 |
