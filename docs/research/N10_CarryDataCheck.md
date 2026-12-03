# N10 — FX carry: data-availability check

**Date:** 2026-12-03. **Decision N10** (user: as recommended): **A1, per-pair FX carry, volatility-scaled by
the frozen VOL1 forecaster H**, gated first by this data check. Options not taken: A2 cross-sectional carry
(needs ~8 currencies; the 3 FX dev pairs cover 4, so it would need a time split instead of §2.1's asset split),
B volatility-managed exposure to another asset (fallback if this check failed), C a new dev set for
price-timing, D stop.

Labels: (a) the source states, (b) measured, (c) inference.

## Question and pass criterion (written before looking)

Per currency, a free, citable short-rate series, daily (monthly at worst), continuous over the dev data span
(2002/2005 .. 2026). Currencies: dev USD, EUR, JPY, AUD; confirmation GBP, CHF, CAD, NZD.

- **Pass:** all 4 dev currencies covered **and** at least 3 confirmation crosses buildable from currencies
  that also pass.
- **Prediction (c), committed before the lookups:** pass, 80%, via BIS policy rates or OECD 3-month interbank
  rates on FRED; monthly-only coverage = pass with a note.

## Result: PASS (monthly), with notes. Prediction met.

Web lookups only (2026-12-03); nothing downloaded.

### OECD 3-month interbank rates, monthly, on FRED (`IR3TIB01<cc>M156N`)

| Ccy | Series | (a) as seen on FRED 2026-12-03 |
|---|---|---|
| USD | IR3TIB01USM156N | 1964-06 .. 2026-10, updated 2026-11-16; no discontinuation note |
| EUR | IR3TIB01EZM156N | euro area (19), 1994-01 .. 2026-01 |
| JPY | IR3TIB01JPM156N | 2002-04 .. 2026-02 (starts after AUD/USD's 2002-01 data start) |
| AUD | IR3TIB01AUM156N | monthly to 2026-05 |
| GBP | IR3TIB01GBM156N | monthly to 2025-11; annual from 1986 |
| CAD | IR3TIB01CAM156N | annual from 1956; quarterly to 2026-Q1 (monthly id inferred from the pattern, not opened) |
| NZD | IR3TIB01NZM156N | monthly series exists (range not opened) |
| CHF | IR3TIB01CHM156N | monthly series exists (range not opened) |

Source citation form (a): OECD, Main Economic Indicators, via FRED, Federal Reserve Bank of St. Louis.

### BIS central bank policy rates, daily (WS_CBPOL; doc `https://www.bis.org/pages/statistics/cbpol-doc.pdf`, updated 2026-06-18)

(a) Daily and monthly series for 40+ economies, all 8 currencies included. Definition breaks inside our span:
- **JP:** no policy rate adopted 2001-03-19 .. 2006-03-08 and 2013-04-04 .. 2016-09-20; -0.1% short rate
  2016-09-21 .. 2024-03-20. What BIS reports on the no-policy-rate days: **not checked** (b).
- **EA:** MRO rate to 2024-09-17, deposit rate after; the doc itself notes money-market rates moved to the
  deposit rate from 2008/2009 (so MRO overstates euro funding over 2009-2024) (a).
- **CH:** midpoint of the SNB target range 2000-01-01 .. 2019-06-12, SNB policy rate after (a).
- US: midpoint of the Fed target; GB: official bank rate from 2006-08-03; AU cash rate target; CA overnight
  target; NZ OCR (a).

### Measured (b)

- Monthly coverage 8 / 8 currencies: dev 4 / 4; every cross among the 8 is buildable -> criterion met.
- Daily coverage only from BIS, with the breaks above.
- Not measured: NZD / CHF / CAD monthly ranges, latest NZD / CHF values, BIS JP values in no-policy periods.

## Notes for the pre-registration (c)

1. **One definition, one source beats a spliced daily series:** OECD 3-month interbank, monthly, as signal and
   accrual; BIS daily only as a cross-check (decision **R-a**, 2026-12-03, user: as recommended).
2. Monthly granularity is likely enough: rate differentials move slowly against daily FX volatility of ~50-70 bp.
3. A trader earns the **broker swap** = rate differential minus a markup; the markup level is a pre-registration
   point (cost model), not a free choice after the read.
4. 3-month interbank is not overnight funding; they diverge in stress (2008). Record, then decide whether it
   matters for the accrual.
5. From `docs/research/Swap_Cost_Modelling_Open.md` (2026-08-13), still binding: (i) carry and trend can point the
   same way for years (EUR/JPY 2020-2024), so a carry result must be read against trend; (ii) carry pays steadily
   then unwinds violently: the test window must contain at least one unwind (2008 is inside the 2005-2026 span);
   (iii) a carry rule departs from NNFX's direction-agnostic design: a framework change, recorded as one.

## Next

Carry pre-registration, one decision at a time (R-a taken). Data download only after the design decisions that
govern it are committed.
