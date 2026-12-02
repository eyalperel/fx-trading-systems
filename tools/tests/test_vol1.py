"""Tests for tools/vol1.py, data layer (VOL1 criteria 9.1-9.8 + Amendment 1, f67addc). Synthetic inputs only."""
import datetime as dt
import math
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r1_data as D  # noqa: E402
import vol1 as V  # noqa: E402

DAY = V.DAY_S
L = math.log


def btc(points):
    """BTC interval table from (interval end E in s, price) pairs: kline open = E - 300 s, in ms."""
    E = np.array([e for e, _ in points], dtype=np.int64)
    return V.btc_intervals((E - V.STEP) * 1000, [p for _, p in points])


def by_day(rows):
    return {r["day"]: r for r in rows}


def m1(records):
    """r1_data REC_DT records from (y, m, d, hh, mm, ss, price) in New York local time, oldest first."""
    a = np.zeros(len(records), dtype=D.REC_DT)
    for i, (y, mo, d, hh, mi, ss, p) in enumerate(records):
        a["t"][i] = D.dt_to_ole(dt.datetime(y, mo, d, hh, mi, ss, tzinfo=D.NY).astimezone(D.UTC))
        a["h"][i] = a["l"][i] = a["o"][i] = a["c"][i] = p
    return a


def ole(y, m, d):
    return (dt.date(y, m, d) - dt.date(1899, 12, 30)).days


# ---- U-check: RV of a hand path (9.3, 9.4, A1.1) -----------------------------------------------------------------------
class HandPath(unittest.TestCase):
    def test_two_days(self):
        # day 0: prices 100, 101, 99 at 00:05, 00:10, 00:15; first day, so no first return:
        #   RV0 = ln(101/100)^2 + ln(99/101)^2 = 0.009950331^2 + (-0.020000667)^2 = 9.90091e-5 + 4.00027e-4 = 4.99036e-4
        # day 1: price 100 at 00:05; reference 99 stamped 00:15 of day 0, age 23.75 h <= 96 h:
        #   RV1 = ln(100/99)^2 = 0.010050336^2 = 1.01009e-4
        rows = by_day(V.daily_rv(btc([(300, 100.0), (600, 101.0), (900, 99.0), (DAY + 300, 100.0)])))
        self.assertAlmostEqual(rows[0]["rv"], 4.99036e-4, delta=1e-9)
        self.assertAlmostEqual(rows[0]["rv"], L(101 / 100) ** 2 + L(99 / 101) ** 2, delta=1e-15)
        self.assertEqual(rows[0]["ref"], "first_day")
        self.assertAlmostEqual(rows[1]["rv"], 1.01009e-4, delta=1e-9)
        self.assertEqual(rows[1]["ref"], "ok")
        self.assertEqual(rows[1]["ref_age_h"], 23.75)

    def test_carry_forward_is_zero_return(self):
        # an empty interval between two prices adds nothing: RV over 00:05, (empty 00:10), 00:15 = ln(102/100)^2
        rows = V.daily_rv(btc([(300, 100.0), (900, 102.0)]))
        self.assertAlmostEqual(rows[0]["rv"], L(102 / 100) ** 2, delta=1e-15)

    def test_midnight_interval_closes_previous_day(self):
        # A1.3: E = 24:00 closes interval 288 of day 0, not interval 1 of day 1
        rows = V.daily_rv(btc([(300, 1.0), (DAY, 2.0)]))
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["rv"], L(2.0) ** 2, delta=1e-15)


# ---- 9.5: the 50% rule at 49.7% / 50.3% (9.8) ---------------------------------------------------------------------------
class Coverage(unittest.TestCase):
    def day_with(self, n):
        return V.daily_rv(btc([(V.STEP * (k + 1), 100.0 + k) for k in range(n)]))[0]

    def test_143_of_288_dropped(self):                 # 49.65%
        r = self.day_with(143)
        self.assertEqual((r["priced"], r["n_int"], r["counts"]), (143, 288, False))

    def test_144_of_288_counts(self):                  # exactly 50%: ">= 50%"
        self.assertTrue(self.day_with(144)["counts"])

    def test_145_of_288_counts(self):                  # 50.35%
        self.assertTrue(self.day_with(145)["counts"])

    def test_counted_day_with_zero_rv_raises(self):    # guard G0-a: 144 intervals, one constant price
        with self.assertRaises(ValueError):
            V.daily_rv(btc([(V.STEP * (k + 1), 100.0) for k in range(144)]))
        V.daily_rv(btc([(V.STEP * (k + 1), 100.0) for k in range(143)]))          # not counted: no raise


# ---- 9.8 guards seen to fire ---------------------------------------------------------------------------------------------
class Guards(unittest.TestCase):
    def test_duplicated_kline_raises(self):
        with self.assertRaises(ValueError):
            V.btc_intervals([0, 300000, 300000], [1.0, 2.0, 3.0])

    def test_two_klines_in_one_interval_raise(self):    # off-grid kline floored onto a taken interval
        with self.assertRaises(ValueError):
            V.btc_intervals([0, 100000], [1.0, 2.0])

    def test_duplicated_fx_record_raises(self):
        a = m1([(2021, 3, 2, 10, 0, 0, 1.0), (2021, 3, 2, 10, 1, 0, 1.1)])
        with self.assertRaises(ValueError):
            V.fx_intervals(np.concatenate([a, a[1:]]))

    def test_stamp_lengths(self):
        self.assertEqual(V.norm_open_ms("1514764800000"), 1514764800000)          # 13 digits, ms
        self.assertEqual(V.norm_open_ms("1735689600000000"), 1735689600000)       # 16 digits, us / 1,000
        for bad in ("151476480000", "15147648000000", "1735689600000000000"):
            with self.assertRaises(ValueError):
                V.norm_open_ms(bad)

    def test_23h_segment_raises(self):                   # Sunday 2021-03-14 holds the DST change: 23 h
        with self.assertRaises(ValueError):
            V.segment_start(ole(2021, 3, 14))
        self.assertEqual(V.segment_start(ole(2021, 3, 15)) + DAY, V.ny17(ole(2021, 3, 15)))

    def test_missing_day_listed_and_reference_spans_it(self):
        rows = by_day(V.daily_rv(iv := btc([(DAY - V.STEP * 2, 1.0), (DAY, 2.0), (3 * DAY + 300, 4.0)])))
        miss, _ = V.missing_days(iv)
        self.assertEqual(miss, [1, 2])                               # days 1 and 2 hold no price
        self.assertEqual((rows[3]["ref"], rows[3]["ref_age_h"]), ("ok", 48.0))   # reference = 24:00 of day 0
        self.assertTrue(rows[3]["gap_across"])
        self.assertAlmostEqual(rows[3]["rv"], L(4.0 / 2.0) ** 2, delta=1e-15)

    def test_gap_across_boundary_flagged(self):
        # day 0's last interval (23:55-24:00] empty; day 1 starts from the price of (23:50-23:55], age 300 s
        rows = by_day(V.daily_rv(btc([(DAY - V.STEP, 1.0), (DAY + 300, 2.0), (DAY + 600, 3.0), (2 * DAY, 3.0),
                                      (2 * DAY + 300, 3.5)])))
        self.assertTrue(rows[1]["gap_across"])
        self.assertAlmostEqual(rows[1]["ref_age_h"], 300 / 3600, delta=1e-15)
        self.assertFalse(rows[2]["gap_across"])


# ---- A1.1: the 96 h rule -------------------------------------------------------------------------------------------------
class Reference(unittest.TestCase):
    def test_96h_inclusive_and_beyond(self):
        ok = by_day(V.daily_rv(btc([(4 * DAY - 96 * 3600, 1.0), (4 * DAY + 300, 2.0)])))
        self.assertEqual((ok[4]["ref"], ok[4]["ref_age_h"]), ("ok", 96.0))          # exactly 96 h: included
        self.assertAlmostEqual(ok[4]["rv"], L(2.0) ** 2, delta=1e-15)
        st = by_day(V.daily_rv(btc([(4 * DAY - 96 * 3600 - 300, 1.0), (4 * DAY + 300, 2.0), (4 * DAY + 600, 3.0)])))
        self.assertEqual(st[4]["ref"], "stale")                                      # 96 h + 5 min: no first return
        self.assertAlmostEqual(st[4]["rv"], L(3.0 / 2.0) ** 2, delta=1e-15)


# ---- A1.2, A1.3, A1.6 on synthetic FX weeks -----------------------------------------------------------------------------
class FXWeekend(unittest.TestCase):
    def test_christmas_saturday_2021(self):
        # 25 Dec 2021 is a Saturday: the Friday 18:00 record is dated Saturday (holiday) by classify and must be left out
        # BEFORE folding (A1.2), not folded into Monday. Monday starts from Friday's 17:00:00 close (48 h, A1.1).
        rep = {}
        a = m1([(2021, 12, 23, 17, 5, 0, 1.0), (2021, 12, 24, 17, 0, 0, 1.125),    # Friday's day; 17:00:00 closes it
                (2021, 12, 24, 18, 0, 0, 5.0),                                       # (ii) Friday after 17:00
                (2021, 12, 25, 12, 0, 0, 6.0),                                       # (i) weekend gap
                (2021, 12, 26, 17, 0, 0, 7.0),                                       # (iii) Sunday 17:00:00
                (2021, 12, 26, 17, 3, 0, 1.25), (2021, 12, 27, 17, 0, 0, 1.5)])      # Monday's day
        iv = V.fx_intervals(a, rep)
        rows = by_day(V.daily_rv(iv))
        mon = rows[ole(2021, 12, 27)]
        self.assertEqual((rep["left_out_gap"], rep["left_out_fri_after_17"], rep["left_out_other"]), (1, 1, 1))
        self.assertEqual(sorted(rows), [ole(2021, 12, 24), ole(2021, 12, 27)])
        self.assertEqual((mon["n_seg"], mon["ref"], mon["ref_age_h"]), (1, "ok", 48.0))
        self.assertAlmostEqual(mon["rv"], L(1.25 / 1.125) ** 2 + L(1.5 / 1.25) ** 2, delta=1e-15)  # exact in float32
        self.assertFalse(mon["gap_across"])                                          # previous weekday Friday closed

    def test_christmas_friday_2020_folds_into_monday(self):
        # 25 Dec 2020 is a Friday: its day (Thu 17:00 .. Fri 17:00) folds into Monday 28 Dec (A1.6): n_seg 2, n_int 576;
        # RV from Thursday's 17:00:00 close (age 0) through Friday, across the weekend, to Monday's close.
        a = m1([(2020, 12, 24, 17, 0, 0, 1.0), (2020, 12, 25, 10, 0, 0, 1.125),
                (2020, 12, 27, 17, 10, 0, 1.25), (2020, 12, 28, 17, 0, 0, 1.5)])
        rows = by_day(V.daily_rv(V.fx_intervals(a)))
        mon = rows[ole(2020, 12, 28)]
        self.assertEqual((mon["n_seg"], mon["n_int"], mon["priced"], mon["ref_age_h"]), (2, 576, 3, 0.0))
        self.assertAlmostEqual(mon["rv"], L(1.125) ** 2 + L(1.25 / 1.125) ** 2 + L(1.5 / 1.25) ** 2, delta=1e-15)
        self.assertNotIn(ole(2020, 12, 25), rows)

    def test_interval_edge_same(self):
        # A1.3: 10:05:00 closes (10:00, 10:05]; 10:05:01 would be next, but M1 stamps are whole minutes: 10:06 is next
        a = m1([(2021, 3, 2, 10, 1, 0, 1.0), (2021, 3, 2, 10, 5, 0, 1.1), (2021, 3, 2, 10, 6, 0, 1.2)])
        iv = V.fx_intervals(a)
        self.assertEqual(len(iv["E"]), 2)
        self.assertAlmostEqual(iv["p"][0], 1.1, delta=1e-6)                         # last record of the interval

    def test_missing_weekday_listed_holiday_apart(self):
        a = m1([(2020, 12, 23, 12, 0, 0, 1.0), (2020, 12, 28, 12, 0, 0, 1.1)])     # Thu 24 and Fri 25 empty
        miss, hol = V.missing_days(V.fx_intervals(a))
        self.assertEqual((miss, hol), ([ole(2020, 12, 24)], [ole(2020, 12, 25)]))


class FVal(unittest.TestCase):
    def test_summary(self):
        a = m1([(2021, 3, 2, 10, 0, 0, 1.0), (2021, 3, 2, 10, 1, 0, 1.0), (2021, 3, 2, 10, 2, 0, 1.0)])
        a["val"][:] = [0.0, 2.0, 4.0]
        self.assertEqual(V.fval_summary(a), {2021: dict(records=3, share_nonzero=2 / 3, median_nonzero=3.0)})


# ==== MODELS (step 2) =====================================================================================================
# ---- 9.5: dropped days are neither targets nor inputs; HAR averages use the last available days --------------------------
class Available(unittest.TestCase):
    # 30 calendar days i = 0..29 (ymd 20200101 + i); days 10 and 26 dropped (counts = 0) with a sentinel RV = 1.0 (ln = 0),
    # far above the counted values 1e-5 * (i + 1); day 17 dropped with RV = 0 (allowed: G0-a guards counted days only).
    # Available days (27): 0-9, 11-16, 18-25, 27-29 -> positions k: day 24 is k = 22 (first row), day 27 is k = 24.
    DROP = {10: 1.0, 17: 0.0, 26: 1.0}

    def series(self):
        ymd = np.arange(20200101, 20200131, dtype=np.int64)
        rv = np.array([self.DROP.get(i, 1e-5 * (i + 1)) for i in range(30)])
        counts = np.array([i not in self.DROP for i in range(30)])
        return ymd, counts, rv

    def test_csv_round_trip(self):                       # load_rv reads the data layer's own format (write_rows)
        import tempfile
        ymd, counts, rv = self.series()
        rows = [dict(ymd=int(d), n_seg=1, n_int=288, priced=288 if c else 10, counts=bool(c), rv=float(r), ref="ok",
                     ref_age_h=0.0, gap_across=False) for d, c, r in zip(ymd, counts, rv)]
        with tempfile.TemporaryDirectory() as tmp:
            V.write_rows(rows, os.path.join(tmp, "x.csv"))
            got = V.load_rv(os.path.join(tmp, "x.csv"))
        for a, b in zip(got, (ymd, counts, rv)):
            np.testing.assert_array_equal(a, b)              # repr(rv) in the CSV: exact round trip

    def test_dropped_days_never_targets_or_inputs(self):
        ymd, counts, rv = self.series()
        y, r = V.available(ymd, counts, rv)
        self.assertEqual(len(r), 27)
        self.assertNotIn(1.0, r)
        self.assertNotIn(0.0, r)
        h = V.har_rows(y, r)
        dropped = ymd[~counts]
        self.assertFalse(np.isin(h["t1"], dropped).any())   # no target is a dropped day
        self.assertFalse(np.isin(h["t"], dropped).any())    # no information date is a dropped day
        self.assertTrue(np.all(h["y"] < -5) and np.all(h["x"] < -5))   # sentinel ln 1.0 = 0 nowhere in x or y
        # rows k = 22..26 = target days 24, 25, 27, 28, 29 (26 is not a target); first row: target day 24, info day 23
        np.testing.assert_array_equal(h["t1"], [20200125, 20200126, 20200128, 20200129, 20200130])
        self.assertEqual(int(h["t"][0]), 20200124)
        # row 2: target day 27, the first day after dropped day 26
        i = 2
        self.assertEqual(int(h["t"][i]), 20200126)                         # information date = day 25, not 26
        # RV_d = day 25's RV = 26e-5 (the last available day, not the calendar day before)
        self.assertAlmostEqual(math.exp(h["x"][i, 0]), 26e-5, delta=1e-17)
        # RV_w = mean of days 25, 24, 23, 22, 21 = 1e-5 * (26+25+24+23+22) / 5 = 1e-5 * 120 / 5 = 24e-5
        self.assertAlmostEqual(math.exp(h["x"][i, 1]), 24e-5, delta=1e-17)
        # RV_m = mean of the 22 available days before day 27 = days 2-9, 11-16, 18-25 (10 and 17 skipped):
        #   values (i+1): 3..10 sum 52; 12..17 sum 87; 19..26 sum 180; total 319 -> 319e-5 / 22
        self.assertAlmostEqual(math.exp(h["x"][i, 2]), 319e-5 / 22, delta=1e-17)
        self.assertAlmostEqual(h["y"][i], math.log(28e-5), delta=1e-12)    # target = day 27's own RV

    def test_hand_rows_match_definition(self):           # every row, against a plain loop over the available series
        ymd, counts, rv = self.series()
        y, r = V.available(ymd, counts, rv)
        h = V.har_rows(y, r)
        for i, k in enumerate(h["k"]):
            want = [r[k - 1], sum(r[k - 5:k]) / 5, sum(r[k - 22:k]) / 22]
            np.testing.assert_allclose(np.exp(h["x"][i]), want, rtol=1e-13)
            self.assertEqual(h["t1"][i], y[k])

    def test_guards_fire(self):
        ymd, counts, rv = self.series()
        bad = rv.copy()
        bad[3] = 0.0                                         # a COUNTED day with RV = 0
        with self.assertRaises(ValueError):
            V.available(ymd, counts, bad)
        bad[3] = float("nan")
        with self.assertRaises(ValueError):
            V.available(ymd, counts, bad)
        swapped = ymd.copy()
        swapped[[4, 5]] = swapped[[5, 4]]                    # dates out of order
        with self.assertRaises(ValueError):
            V.available(swapped, counts, rv)
        with self.assertRaises(ValueError):
            V.har_rows(ymd[:22], rv[:22] + 1e-5)             # 22 days: no row possible


# ---- B1, B2 (§4); U-check "EWMA recursion by hand" (§11) ------------------------------------------------------------------
class Benchmarks(unittest.TestCase):
    def test_ewma_by_hand(self):
        # rv = 4, 2, 1, 3. Seed F0 = RV0 = 4.
        #   F1 = 0.94*4 + 0.06*4 = 3.76 + 0.24 = 4
        #   F2 = 0.94*4 + 0.06*2 = 3.76 + 0.12 = 3.88
        #   F3 = 0.94*3.88 + 0.06*1 = 3.6472 + 0.06 = 3.7072
        np.testing.assert_allclose(V.b2_forecast([4.0, 2.0, 1.0, 3.0]), [4.0, 4.0, 3.88, 3.7072], rtol=1e-15)

    def test_ewma_steps_over_dropped_days(self):
        # same 4 counted values with a dropped sentinel day between 2 and 1: identical forecasts on the available days
        y, r = V.available([1, 2, 3, 4, 5], [True, True, False, True, True], [4.0, 2.0, 1e6, 1.0, 3.0])
        np.testing.assert_allclose(V.b2_forecast(r), [4.0, 4.0, 3.88, 3.7072], rtol=1e-15)

    def test_trailing_mean_by_hand(self):
        rv = np.arange(1.0, 26.0)                            # 1..25
        f = V.b1_forecast(rv)
        self.assertTrue(np.all(np.isnan(f[:22])))
        # k = 22: mean(1..22) = 253 / 22 = 11.5; k = 24: mean(3..24) = (300 - 3) / 22 = 13.5
        self.assertAlmostEqual(f[22], 11.5, delta=1e-13)
        self.assertAlmostEqual(f[24], 13.5, delta=1e-13)
        h = V.har_rows(np.arange(25), rv)                    # B1 = exp(x_m) of the HAR row with the same target
        np.testing.assert_allclose(f[h["k"]], np.exp(h["x"][:, 2]), rtol=1e-13)

    def test_no_lookahead(self):                             # F[k] must not change when rv[k:] changes
        rng = np.random.default_rng(1)
        rv = rng.uniform(1.0, 2.0, 60)
        k = 40
        cut = rv.copy()
        cut[k:] = 1e3
        for fn in (V.b1_forecast, V.b2_forecast):
            np.testing.assert_array_equal(fn(rv)[:k + 1], fn(cut)[:k + 1])


# ---- H: pooled log-HAR OLS (§6) ----------------------------------------------------------------------------------------------
def sim_log_har(a, b, sigma, n, rng, burn=500):
    """Planted log-HAR path: ln RV(k) = a + b . ln(RV_d, RV_w, RV_m)(k) + N(0, sigma^2), inputs from the 22 days before k
    (the same definitions as har_rows). Starts at the stationary log level a / (1 - sum b)."""
    lv = np.full(n + burn, a / (1.0 - sum(b)))
    rv = np.exp(lv)
    e = rng.normal(0.0, sigma, n + burn)
    for k in range(22, n + burn):
        xk = np.log([rv[k - 1], rv[k - 5:k].mean(), rv[k - 22:k].mean()])
        rv[k] = math.exp(a + float(np.dot(b, xk)) + e[k])
    return rv[burn:]


class HarOLS(unittest.TestCase):
    def test_hand_case_s2_divisor_and_back_transform(self):
        # 1 market, 6 rows, design columns orthogonal by construction:
        #   1 = (1,1,1,1,1,1); x_d = (1,-1,0,0,0,0); x_w = (0,0,1,-1,0,0); x_m = (0,0,0,0,1,-1)
        # residual e = (1,1,-1,-1,0,0) is orthogonal to all four columns (each sum of e over the +/- pairs is 0, sum e = 0),
        # so OLS returns the planted a = -1, b = (0.5, 0.3, 0.2) exactly, RSS = 1+1+1+1 = 4, n - p = 6 - 4 = 2, s2 = 2.
        x = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=float)
        e = np.array([1, 1, -1, -1, 0, 0], dtype=float)
        y = -1.0 + x @ [0.5, 0.3, 0.2] + e
        f = V.har_fit(x, y, ["M"] * 6)
        self.assertAlmostEqual(f["a"]["M"], -1.0, delta=1e-12)
        np.testing.assert_allclose(f["b"], [0.5, 0.3, 0.2], atol=1e-12)
        self.assertEqual((f["n"], f["p"]), (6, 4))
        self.assertAlmostEqual(f["s2"], 2.0, delta=1e-12)
        # forecast at x = 0: exp(-1 + 0 + 2/2) = exp(0) = 1; at x_d = 2: exp(-1 + 1.0 + 1) = e
        np.testing.assert_allclose(V.har_forecast(f, [[0, 0, 0], [2, 0, 0]], ["M", "M"]), [1.0, math.e], rtol=1e-12)

    def test_recovers_planted_coefficients(self):
        # U-check (§11): 2 markets, 4,000 days each, planted intercepts -9.0 / -7.5, shared b = (0.40, 0.35, 0.15),
        # sigma = 0.5. Tolerance 4 standard errors per coefficient (two-sided normal tail 6e-5 each); s2 within 4 se of
        # sigma^2 with se(s2) ~ sigma^2 sqrt(2 / n).
        rng = np.random.default_rng(20261201)
        b = np.array([0.40, 0.35, 0.15])
        xs, ys, ms = [], [], []
        for m, a in (("A", -9.0), ("B", -7.5)):
            rv = sim_log_har(a, b, 0.5, 4000, rng)
            h = V.har_rows(np.arange(len(rv)), rv)
            xs.append(h["x"])
            ys.append(h["y"])
            ms += [m] * len(h["y"])
        f = V.har_fit(np.vstack(xs), np.concatenate(ys), ms)
        self.assertEqual(f["p"], 5)
        for i in range(3):
            self.assertLess(abs(f["b"][i] - b[i]), 4 * f["se_b"][i], f"b[{i}] = {f['b'][i]:.4f}")
        for m, a in (("A", -9.0), ("B", -7.5)):
            self.assertLess(abs(f["a"][m] - a), 4 * f["se_a"][m], f"a[{m}] = {f['a'][m]:.4f}")
        self.assertLess(abs(f["s2"] - 0.25), 4 * 0.25 * math.sqrt(2 / f["n"]))

    def test_unknown_market_raises(self):
        x = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], dtype=float)
        f = V.har_fit(x, np.arange(6.0), ["M"] * 6)
        with self.assertRaises(ValueError):
            V.har_forecast(f, [[0, 0, 0]], ["N"])

    def test_rank_deficient_raises(self):                    # x_w identical to x_d: slopes not identified
        x = np.column_stack([np.arange(8.0), np.arange(8.0), np.arange(8.0) ** 2])
        with self.assertRaises(ValueError):
            V.har_fit(x, np.arange(8.0), ["M"] * 8)


# ---- §5 expanding window, yearly refit; U-check "refit-date leakage test" (§11) ---------------------------------------------
def ymd_days(start, n):
    """n consecutive calendar dates from start ('YYYY-MM-DD') as ymd ints."""
    d = np.arange(np.datetime64(start, "D"), np.datetime64(start, "D") + np.timedelta64(n, "D"))
    return np.array([int(s.replace("-", "")) for s in d.astype(str)], dtype=np.int64)


class Expanding(unittest.TestCase):
    D_SPIKE_K = 1500                                         # spike planted on market A's available day 1,500

    def series(self, spike=False):
        rng = np.random.default_rng(7)
        b = np.array([0.40, 0.35, 0.15])
        A = sim_log_har(-9.0, b, 0.5, 2000, rng)
        B = sim_log_har(-7.5, b, 0.5, 2000, rng)
        if spike:
            A = A.copy()
            A[self.D_SPIKE_K] *= 1e3
        return {"A": (ymd_days("2010-01-01", 2000), A), "B": (ymd_days("2011-03-01", 2000), B)}

    def forecasts(self, spike=False):
        return V.expanding(self.series(spike), V.fit_H, V.forecast_H)

    def test_rows_and_refit_dates(self):
        R, fits = self.forecasts()
        for m in ("A", "B"):
            km = R["k"][(R["m"] == m) & R["fc"]]
            self.assertEqual(int(km.min()), 1000)                          # forecasts start on available day 1,001
        self.assertTrue(np.all(np.isfinite(R["F"][R["fc"]])) and np.all(np.isnan(R["F"][~R["fc"]])))
        # A 2010-01-01 + 1000 d = 2012-09-27 -> first forecast year 2012; B ends 2011-03-01 + 1999 d = 2016-08-20
        self.assertEqual([f["year"] for f in fits], [2012, 2013, 2014, 2015, 2016])
        for f in fits:
            self.assertLess(f["last_train_t1"], f["year"] * 10000 + 101)   # nothing from the forecast year
            self.assertEqual(f["n_train"], int(np.sum(R["t1"] < f["year"] * 10000 + 101)))
        self.assertEqual(sum(f["n_fc"] for f in fits), int(R["fc"].sum()))  # every forecast row in exactly one year
        self.assertEqual(sorted(fits[0]["fit"]["a"]), ["A", "B"])          # B's rows enter before its own forecasts

    def test_future_spike_changes_no_earlier_forecast(self):
        R0, _ = self.forecasts()
        R1, _ = self.forecasts(spike=True)
        d = int(R0["t1"][(R0["m"] == "A") & (R0["k"] == self.D_SPIKE_K)][0])   # the spike's date (2014-02-09)
        early = R0["fc"] & (R0["t1"] <= d)                 # both markets, target on or before the spike day
        self.assertGreater(int(early.sum()), 500)
        np.testing.assert_array_equal(R0["F"][early], R1["F"][early])
        nxt = (R0["m"] == "A") & (R0["k"] == self.D_SPIKE_K + 1)
        self.assertNotEqual(float(R0["F"][nxt][0]), float(R1["F"][nxt][0]))   # the spike does reach the next day

    def test_leakage_check_fires_on_a_leaky_cutoff(self):
        # planted defect: the fit for year Y also sees year Y's rows -> forecasts before the spike in its year change
        R0, _ = self.forecasts()
        orig = V.train_cutoff
        V.train_cutoff = lambda year: (year + 1) * 10000 + 101
        try:
            R1, _ = self.forecasts(spike=True)
        finally:
            V.train_cutoff = orig
        d = int(R0["t1"][(R0["m"] == "A") & (R0["k"] == self.D_SPIKE_K)][0])
        early = R0["fc"] & (R0["t1"] <= d)
        self.assertFalse(np.array_equal(R0["F"][early], R1["F"][early]))


# ---- step 3.1: aligned forecasts, daily QLIKE (A3.1), mean F / RV (A4.1) -------------------------------------------------
class Align(unittest.TestCase):
    FK = 25                                                  # hand-sized: comparison rows k = 25 .. 29 of 30 days

    def series(self):
        rng = np.random.default_rng(11)
        return {"A": (ymd_days("2020-01-01", 30), rng.uniform(1.0, 3.0, 30)),
                "B": (ymd_days("2020-01-03", 30), rng.uniform(2.0, 5.0, 30))}

    def stub(self, S, mult):
        """A fitted-model table shaped like expanding()'s: F = mult x RV on forecast rows, NaN elsewhere."""
        R = V.pooled_rows(S)
        R["fc"] = R["k"] >= self.FK
        R["F"] = np.where(R["fc"], mult * np.exp(R["y"]), np.nan)
        return R

    def test_rows_benchmarks_and_qlike_by_hand(self):
        S = self.series()
        al = V.align(S, {"H": self.stub(S, 2.0), "T": self.stub(S, 1.0)}, first_k=self.FK)
        self.assertEqual(list(al), ["A", "B"])
        for m, (ymd, rv) in S.items():
            a = al[m]
            np.testing.assert_array_equal(a["k"], [25, 26, 27, 28, 29])
            np.testing.assert_array_equal(a["t1"], ymd[25:])
            np.testing.assert_array_equal(a["rv"], rv[25:])
            self.assertEqual(list(a["F"]), ["B1", "B2", "H", "T"])
            self.assertAlmostEqual(a["F"]["B1"][0], rv[3:25].mean(), places=12)      # RV_m of day 25 = days 3 .. 24
            f = rv[0]
            for j in range(1, 26):                                                  # EWMA by hand up to day 25
                f = 0.94 * f + 0.06 * rv[j - 1]
            self.assertAlmostEqual(a["F"]["B2"][0], f, places=12)
            np.testing.assert_allclose(a["Q"]["H"], 0.5 - math.log(0.5) - 1.0, rtol=1e-12)   # RV/F = 1/2: 0.19315
            np.testing.assert_allclose(a["Q"]["T"], 0.0, atol=1e-12)                        # F = RV
            self.assertTrue(np.all(a["Q"]["B1"] > 0) and np.all(a["Q"]["B2"] > 0))

    def test_guard_fires_on_a_missing_or_nonpositive_forecast(self):
        S = self.series()
        for bad in (np.nan, 0.0, -1.0, np.inf):
            T = self.stub(S, 1.0)
            i = int(np.nonzero((T["m"] == "B") & (T["k"] == 27))[0][0])
            T["F"][i] = bad
            with self.assertRaises(ValueError) as c:
                V.align(S, {"H": self.stub(S, 2.0), "T": T}, first_k=self.FK)
            msg = str(c.exception)
            self.assertIn("B T", msg)
            self.assertIn(str(int(S["B"][0][27])), msg)                             # names the date

    def test_guard_fires_on_mismatched_rows(self):
        S = self.series()
        H = self.stub(S, 2.0)
        H["fc"][(H["m"] == "A") & (H["k"] == 29)] = False                          # a forecast row missing from H
        with self.assertRaises(ValueError):
            V.align(S, {"H": H}, first_k=self.FK)
        H = self.stub(S, 2.0)
        H["t1"] = H["t1"] + 1                                                      # rows on the wrong dates
        with self.assertRaises(ValueError):
            V.align(S, {"H": H}, first_k=self.FK)

    def test_mean_ratio_a41_by_hand(self):
        # A4.1 worked example: RV 1, 3, F 2, 2 -> 1.00 (the daily-ratio mean would be 1.33); market B: F = 2 RV -> 2.00
        al = {"A": dict(rv=np.array([1.0, 3.0]), F={"H": np.array([2.0, 2.0])}),
              "B": dict(rv=np.array([1.0, 2.0, 4.0]), F={"H": np.array([2.0, 4.0, 8.0])})}
        r = V.mean_ratio(al)
        self.assertAlmostEqual(r["per_market"]["H"]["A"], 1.0, places=12)
        self.assertAlmostEqual(r["per_market"]["H"]["B"], 2.0, places=12)
        self.assertAlmostEqual(r["pooled"]["H"], 1.5, places=12)                   # equal weights, not 4 / 3 by days
        self.assertAlmostEqual(r["rv_over_f"]["H"]["A"], 1.0, places=12)           # (1/2 + 3/2) / 2
        self.assertAlmostEqual(r["rv_over_f"]["H"]["B"], 0.5, places=12)

    def test_with_expanding_H(self):
        S = Expanding().series()
        R, _ = V.expanding(S, V.fit_H, V.forecast_H)
        al = V.align(S, {"H": R})
        for m in S:
            self.assertEqual(len(al[m]["k"]), 2000 - 1000)                         # every row from day 1,001
            self.assertTrue(all(np.all(q >= 0) for q in al[m]["Q"].values()))


# ---- step 3.2: §9 decision rule (A3.2, A5.1) ---------------------------------------------------------------------------
def qtab(spec):
    """Hand-made align() output with constant daily QLIKE: {market: (days, {model: value})}."""
    return {m: dict(Q={k: np.full(n, v) for k, v in q.items()}) for m, (n, q) in spec.items()}


class Rule9(unittest.TestCase):
    def test_better_benchmark_equal_weight_a32(self):
        # A3.2 worked example: equal weight -> B1 (0.350 vs 0.365); weighting by days would pick B2 (0.325 vs 0.3175)
        al = qtab({"EURUSD": (3000, {"B1": 0.30, "B2": 0.27}), "BTCUSDT": (1000, {"B1": 0.40, "B2": 0.46})})
        name, pooled = V.better_benchmark(al)
        self.assertEqual(name, "B1")
        self.assertAlmostEqual(pooled["B1"], 0.350, places=12)
        self.assertAlmostEqual(pooled["B2"], 0.365, places=12)
        al = qtab({"A": (5, {"B1": 0.25, "B2": 0.25})})
        self.assertEqual(V.better_benchmark(al)[0], "B1")                         # exact tie -> B1
        al = qtab({"A": (5, {"B1": 0.25, "B2": 0.20})})
        self.assertEqual(V.better_benchmark(al)[0], "B2")

    def test_compare_a51_by_hand(self):
        al = qtab({"m1": (10, {"A": 0.18, "B": 0.20}), "m2": (30, {"A": 0.39, "B": 0.40})})
        c = V.compare(al, "A", "B")
        self.assertAlmostEqual(c["Dbar"]["m1"], -0.02, places=12)
        self.assertAlmostEqual(c["Dbar"]["m2"], -0.01, places=12)
        self.assertAlmostEqual(c["D"], -0.015, places=12)                          # equal weights, not by days
        self.assertAlmostEqual(c["Bbar"], 0.30, places=12)
        self.assertAlmostEqual(c["pct"], -5.0, places=10)                          # not the -6.25 of per-market %

    def test_decide(self):
        d4 = {"a": -1.0, "b": -1.0, "c": -1.0, "d": 1.0}
        self.assertTrue(V.decide(0.049, d4)["passed"])
        self.assertFalse(V.decide(0.05, d4)["passed"])                             # p < 0.05 strict
        self.assertFalse(V.decide(0.001, dict(d4, c=0.0))["passed"])               # Dbar_m < 0 strict: 0 does not agree
        self.assertEqual(V.decide(0.001, dict(d4, c=0.0))["agree"], 2)
        d5 = {"a": -1.0, "b": -1.0, "c": -1.0, "d": 1.0, "e": 1.0}
        self.assertFalse(V.decide(0.001, d5)["passed"])                            # 3 of 5 < 4
        self.assertTrue(V.decide(0.001, dict(d5, e=-1.0))["passed"])               # 4 of 5
        with self.assertRaises(ValueError):
            V.decide(0.001, {"a": -1.0, "b": -1.0, "c": -1.0})                    # 3 markets: no stated rule


# ---- step 3.3: §10 bootstrap (A3.3-A3.6) -------------------------------------------------------------------------------
try:
    import arch  # noqa: F401
    HAVE_ARCH = True
except ImportError:
    HAVE_ARCH = False


def dtab(spec):
    """Hand-made align() output: {market: (t1 ymd array, d array)} -> Q with A = 1 + d, B = 1 (QLIKE_A - QLIKE_B = d;
    B > 0 keeps A5.1's denominator nonzero)."""
    return {m: dict(t1=np.asarray(t, dtype=np.int64), Q={"A": 1.0 + np.asarray(d, dtype=float), "B": np.ones(len(d))})
            for m, (t, d) in spec.items()}


def naive_dstar(al, starts, L):
    """Reference: index every draw with cbb_indices and average each market's d over the drawn dates it has."""
    dates, parts, _ = V.pooled_diff(al, "A", "B")
    idx = V.cbb_indices(starts, len(dates), L)
    return {m: d[idx].sum(axis=1) / has[idx].sum(axis=1) for m, (d, has) in parts.items()}


class Boot(unittest.TestCase):
    def test_worked_example_a36(self):
        np.testing.assert_array_equal(V.cbb_indices(np.array([[8, 2, 5]]), 10, 4)[0], [8, 9, 0, 1, 2, 3, 4, 5, 5, 6])

    def test_pooled_diff_a33(self):
        # A3.3 example: Fri, Sat, Sun, Mon; EUR/USD on Fri and Mon only
        t = [20240105, 20240106, 20240107, 20240108]
        al = dtab({"EURUSD": ([t[0], t[3]], [-0.02, -0.01]), "BTCUSDT": (t, [0.01, -0.03, 0.02, -0.01])})
        dates, parts, pooled = V.pooled_diff(al, "A", "B")
        np.testing.assert_array_equal(dates, t)
        np.testing.assert_allclose(pooled, [-0.005, -0.03, 0.02, -0.01], atol=1e-15)
        np.testing.assert_array_equal(parts["EURUSD"][1], [1, 0, 0, 1])

    def test_window_sums_equal_naive_indexing(self):
        rng = np.random.default_rng(3)
        t = ymd_days("2020-01-01", 53)
        keep = rng.random(53) < 0.7                                      # market B has gaps
        al = dtab({"A": (t, rng.normal(0, 1, 53)), "B": (t[keep], rng.normal(0, 1, keep.sum()))})
        _, parts, _ = V.pooled_diff(al, "A", "B")
        for L in (7, 22, 53):                                          # r = 4, 9, 53 (last block partial / full)
            starts = rng.integers(0, 53, size=(300, int(np.ceil(53 / L))))
            fast, empty = V.boot_stats(parts, starts, L)
            ref = naive_dstar(al, starts, L)
            self.assertFalse(empty.any())
            for m in ("A", "B"):
                np.testing.assert_allclose(fast[m], ref[m], rtol=1e-10, atol=1e-12)

    def test_floor_22_binds_and_rounding(self):
        x = np.zeros(50)
        self.assertEqual(V.block_length(x, pw=lambda _: 3.2), (22, 3.2))       # floor binds
        self.assertEqual(V.block_length(x, pw=lambda _: 22.0)[0], 22)
        self.assertEqual(V.block_length(x, pw=lambda _: 37.2)[0], 38)           # rounded up
        for bad in (np.nan, np.inf):
            with self.assertRaises(ValueError):
                V.block_length(x, pw=lambda _, b=bad: b)
        al = dtab({"A": (ymd_days("2020-01-01", 200), np.ones(200))})
        self.assertEqual(V.bootstrap_p(al, "A", "B", draws=50, pw=lambda _: 3.2)["L"], 22)   # seen inside the run

    def test_planted_large_difference_p_near_0(self):
        rng = np.random.default_rng(5)
        n = 600
        al = dtab({m: (ymd_days("2020-01-01", n), rng.normal(-0.5, 1.0, n)) for m in ("a", "b", "c", "d")})
        r = V.bootstrap_p(al, "A", "B", draws=2000, pw=lambda _: 5.0)
        self.assertLess(r["D"], 0)
        self.assertLess(r["p"], 0.001)
        self.assertEqual(r["empty"], 0)

    def test_zero_mean_difference_p_roughly_uniform(self):
        rng = np.random.default_rng(9)
        ps = []
        for _ in range(300):
            al = dtab({m: (ymd_days("2020-01-01", 220), rng.normal(0.0, 1.0, 220)) for m in ("a", "b")})
            ps.append(V.bootstrap_p(al, "A", "B", draws=400, seed=int(rng.integers(1 << 30)), pw=lambda _: 1.0)["p"])
        ps = np.array(ps)
        self.assertTrue(0.40 < ps.mean() < 0.60, ps.mean())
        self.assertTrue(0.01 <= np.mean(ps < 0.05) <= 0.11, np.mean(ps < 0.05))   # binomial(300, 0.05): ~0.02-0.08

    def test_seed_reproducible(self):
        rng = np.random.default_rng(2)
        al = dtab({m: (ymd_days("2020-01-01", 300), rng.normal(-0.05, 1.0, 300)) for m in ("a", "b")})
        r1 = V.bootstrap_p(al, "A", "B", draws=1000, pw=lambda _: 5.0)
        r2 = V.bootstrap_p(al, "A", "B", draws=1000, pw=lambda _: 5.0)
        self.assertEqual(r1["Dstar"].tobytes(), r2["Dstar"].tobytes())
        self.assertEqual(r1["p"], r2["p"])
        self.assertEqual(r1["seed"], 20261130)
        r3 = V.bootstrap_p(al, "A", "B", draws=1000, seed=1, pw=lambda _: 5.0)
        self.assertNotEqual(r1["Dstar"].tobytes(), r3["Dstar"].tobytes())

    def test_empty_market_draw_counts_against_a34(self):
        # market b has one date (position 29 of 30); hand starts: draw 0 never reaches 29, draw 1 does.
        t = ymd_days("2020-01-01", 30)
        al = dtab({"a": (t, np.full(30, -1.0)), "b": (t[29:], [-1.0])})
        starts = np.array([[0, 2], [0, 8]])                              # L = 22: draw 0 = 0..21, 2..9; draw 1 = 0..21, 8..15
        starts[1, 1] = 22                                                # draw 1 second block = 22..29 (includes 29)
        r = V.bootstrap_p(al, "A", "B", pw=lambda _: 1.0, starts=starts)
        self.assertEqual(r["empty"], 1)
        self.assertEqual(r["p"], 0.5)          # draw 0 empty -> counted; draw 1: D* = -1 = D, D* - D = 0 > D = -1 -> not

    def test_gates_sequence(self):
        t = ymd_days("2020-01-01", 300)
        rng = np.random.default_rng(4)

        def al(h_gain, t_gain):
            out = {}
            for m in ("a", "b", "c", "d"):
                b1 = 1.0 + rng.random(300)
                out[m] = dict(t1=t, Q={"B1": b1, "B2": b1 + 0.1, "H": b1 - h_gain, "T": b1 - h_gain - t_gain})
            return out

        g = V.gates(al(0.0, 0.5), pw=lambda _: 5.0, draws=500)           # H no better than B1 -> G1 fails, G2 not run
        self.assertEqual(g["bench"], "B1")
        self.assertFalse(g["G1"]["passed"])
        self.assertIsNone(g["G2"])
        g = V.gates(al(0.2, 0.0), pw=lambda _: 5.0, draws=500)           # G1 passes; T = H -> G2 runs and fails
        self.assertTrue(g["G1"]["passed"])
        self.assertEqual((g["G1"]["agree"], g["G1"]["need"]), (4, 3))
        self.assertIsNotNone(g["G2"])
        self.assertFalse(g["G2"]["passed"])

    @unittest.skipUnless(HAVE_ARCH, "arch not installed")
    def test_arch_columns_a61(self):
        from arch.bootstrap import optimal_block_length
        x = np.random.default_rng(1).normal(size=500)
        self.assertEqual(list(optimal_block_length(x).columns), ["stationary", "circular"])   # A6.1: exact, in order

    @unittest.skipUnless(HAVE_ARCH, "arch not installed")
    def test_arch_block_length_on_ar1(self):
        rng = np.random.default_rng(6)
        e = rng.normal(size=3000)
        x = np.empty(3000)
        x[0] = e[0]
        for i in range(1, 3000):
            x[i] = 0.9 * x[i - 1] + e[i]
        L, b = V.block_length(x)
        self.assertTrue(np.isfinite(b) and b > 1.0)
        self.assertEqual(L, max(22, int(np.ceil(b))))


# ---- §8 QLIKE (U-check "QLIKE by hand", §11); A2.2-A2.5 tuning pieces ----------------------------------------------------
class Qlike(unittest.TestCase):
    def test_by_hand(self):
        # RV 2, F 1: 2 - ln 2 - 1 = 1 - 0.693147 = 0.306853;  RV 1, F 2: 0.5 - ln 0.5 - 1 = 0.5 + 0.693147 - 1 = 0.193147
        # RV = F: 1 - 0 - 1 = 0
        np.testing.assert_allclose(V.qlike([2.0, 1.0, 3.0], [1.0, 2.0, 3.0]), [0.306853, 0.193147, 0.0], atol=1e-6)
        self.assertEqual(float(V.qlike([3.0], [3.0])[0]), 0.0)
        # under-forecast costs more than over-forecast by the same factor (0.307 vs 0.193): the asymmetry in T-3

    def test_positive_off_target_and_scale_free(self):
        rng = np.random.default_rng(3)
        rv = rng.uniform(1e-6, 1e-3, 200)
        f = rv * rng.uniform(0.2, 5.0, 200)
        f[:20] = rv[:20]                                     # 20 exact forecasts
        q = V.qlike(rv, f)
        np.testing.assert_array_equal(q[:20], 0.0)           # = 0 at F = RV
        self.assertTrue(np.all(q[20:] > 0))                  # > 0 otherwise
        np.testing.assert_allclose(V.qlike(rv * 1e4, f * 1e4), q, rtol=1e-12)   # depends only on RV/F (§8)

    def test_logres_by_hand(self):
        # r = 0.1, -0.1, 0.3: mean 0.1; deviations 0, -0.2, 0.2; var (n - 1) = 0.08 / 2 = 0.04; s2/2 = 0.02
        # z = r - 0.02 = 0.08, -0.12, 0.28;  e^z - z - 1 = 0.0032871, 0.0069204, 0.0431302;  mean = 0.0177792
        q, s2 = V.qlike_logres([0.1, -0.1, 0.3])
        self.assertAlmostEqual(s2, 0.04, delta=1e-15)
        self.assertAlmostEqual(q, 0.0177792, delta=1e-7)

    def test_logres_equals_level_qlike(self):            # A2.4 algebra: the market mean cancels
        rng = np.random.default_rng(4)
        mu = np.where(rng.uniform(size=300) < 0.5, -9.0, -7.0)
        pred = rng.normal(0, 0.3, 300)
        y = pred + rng.normal(0.05, 0.5, 300)                # biased residuals on purpose: A2.5 does not correct them
        q, s2 = V.qlike_logres(y - pred)
        level = V.qlike(np.exp(y + mu), np.exp(pred + mu + s2 / 2)).mean()
        self.assertAlmostEqual(q, float(level), delta=1e-12)


class InnerSplit(unittest.TestCase):
    def test_cut_on_a_date_boundary_18pct(self):
        # n = 11: ceil(8.8) = 9; sorted t1[9] = 3 -> validation = t1 >= 3 = 3 rows (floor(2.2) = 2 from position 9 on,
        # plus position 8, which also has date 3)
        t1 = [1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3]
        np.testing.assert_array_equal(V.inner_split(t1), [False] * 8 + [True] * 3)

    def test_date_never_split_and_order_free(self):
        # 4 dates x 3 markets, n = 12: ceil(9.6) = 10; sorted t1[10] = 4 -> validation = the 3 rows of date 4
        # (floor(2.4) = 2 rows from position 10 on, plus position 9 with the same date). Rows given market-major, as
        # pooled_rows stacks them, not date-sorted.
        t1 = np.array([1, 2, 3, 4] * 3)
        val = V.inner_split(t1)
        np.testing.assert_array_equal(np.sort(t1[val]), [4, 4, 4])
        self.assertFalse(set(t1[val]) & set(t1[~val]))       # no date on both sides

    def test_exact_20pct(self):                              # n = 10, ceil(8) = 8 -> t1[8] = 5 -> 2 rows
        self.assertEqual(int(V.inner_split([1, 1, 2, 2, 3, 3, 4, 4, 5, 5]).sum()), 2)

    def test_too_few_rows_raises(self):
        with self.assertRaises(ValueError):
            V.inner_split([1])

    def test_market_without_inner_rows_left_out(self):       # A2.3: market C appears only in validation
        y = np.array([1.0, 3.0, 10.0, 20.0, 2.0, 30.0, 7.0, 8.0])
        m = np.array(["A", "A", "B", "B", "A", "B", "C", "C"])
        val = np.array([False, False, False, False, True, True, True, True])
        means, scored, left = V.inner_means(y, m, val)
        self.assertEqual(means, {"A": 2.0, "B": 15.0})        # (1 + 3) / 2; (10 + 20) / 2 -- inner rows only
        np.testing.assert_array_equal(scored, [False] * 4 + [True, True, False, False])
        self.assertEqual(left, 2)


# ---- T: A2.6 stopping rule (pure) and the xgboost fit (§7) ------------------------------------------------------------------
class StopRound(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(V.GRID, ((2, 0.03), (2, 0.1), (3, 0.03), (3, 0.1), (4, 0.03), (4, 0.1)))
        self.assertEqual((V.TREE_CAP, V.PATIENCE, V.TREE_SEED), (1000, 50, 20261130))

    def test_tie_goes_to_earliest(self):
        # 3, 2, 2, 5, 5 with patience 2: best 2 at round 2; round 3 ties (not strictly lower); round 4 is 2 rounds past
        self.assertEqual(V.stop_round([3, 2, 2, 5, 5], patience=2), 2)

    def test_later_minimum_after_stop_ignored(self):
        # 3, 2, 4, 4, 4, 1 with patience 3: stop at round 5 (3 rounds without improvement); the 1 at round 6 is not seen
        self.assertEqual(V.stop_round([3, 2, 4, 4, 4, 1], patience=3), 2)

    def test_improvement_on_the_last_patient_round_counts(self):
        # 3, 2, 4, 4, 1 with patience 3: round 5 improves before the stop check -> 5 trees
        self.assertEqual(V.stop_round([3, 2, 4, 4, 1], patience=3), 5)

    def test_cap(self):
        self.assertEqual(V.stop_round([5, 4, 3, 2, 1], patience=50, cap=3), 3)

    def test_all_nan_raises(self):
        with self.assertRaises(ValueError):
            V.stop_round([float("nan")] * 5, patience=2)


try:
    import xgboost  # noqa: F401
    HAVE_XGB = True
except ImportError:
    HAVE_XGB = False


@unittest.skipUnless(HAVE_XGB, "xgboost not installed")
class Trees(unittest.TestCase):
    CAP, PAT = 120, 20                                       # small for test speed; the real values are checked above

    def fit(self, rows):
        return V.fit_T(rows, cap=self.CAP, patience=self.PAT)

    def rows(self, with_c=False):
        rng = np.random.default_rng(11)
        b = np.array([0.40, 0.35, 0.15])
        s = {"A": (ymd_days("2010-01-01", 1500), sim_log_har(-9.0, b, 0.5, 1500, rng)),
             "B": (ymd_days("2010-01-01", 1500), sim_log_har(-7.5, b, 0.5, 1500, rng))}
        if with_c:                                           # C: the last 200 days only -> all its rows in validation
            s["C"] = (ymd_days("2010-01-01", 1500)[-200:], sim_log_har(-8.0, b, 0.5, 200, rng))
        return V.pooled_rows(s)

    def test_byte_reproducible(self):                        # A2.6: two fits, identical forecasts byte for byte
        R = self.rows()
        f1, f2 = self.fit(R), self.fit(R)
        self.assertEqual((f1["depth"], f1["eta"], f1["trees"]), (f2["depth"], f2["eta"], f2["trees"]))
        self.assertEqual(V.forecast_T(f1, R).tobytes(), V.forecast_T(f2, R).tobytes())

    def test_fit_record(self):
        R = self.rows()
        f = self.fit(R)
        self.assertIn((f["depth"], f["eta"]), V.GRID)
        self.assertTrue(1 <= f["trees"] <= self.CAP)
        self.assertEqual(len(f["settings"]), 6)
        self.assertEqual(f["val_qlike"], min(t["val_qlike"] for t in f["settings"]))
        self.assertGreaterEqual(f["val_rows"], int(0.2 * len(R["y"])))
        self.assertEqual((f["left_out"], f["val_scored"]), (0, f["val_rows"]))
        self.assertTrue(0.2 < f["s2"] < 0.35, f["s2"])       # planted sigma^2 = 0.25 plus fit error
        self.assertEqual(sorted(f["means"]), ["A", "B"])
        self.assertTrue(f["xgboost"])
        F = V.forecast_T(f, R)
        self.assertTrue(np.all(np.isfinite(F) & (F > 0)))

    def test_market_without_inner_rows_left_out(self):       # A2.3
        R = self.rows(with_c=True)
        f = self.fit(R)
        nc = int(np.sum(R["m"] == "C"))                      # 200 - 22 = 178 rows, all in validation
        self.assertEqual(nc, 178)
        self.assertEqual(f["left_out"], nc)
        self.assertEqual(f["val_scored"], f["val_rows"] - nc)
        self.assertIn("C", f["means"])                       # C still enters the whole-window refit (§7)

    def test_unknown_market_raises(self):
        R = self.rows()
        f = self.fit(R)
        R2 = dict(R, m=np.full(len(R["m"]), "Z"))
        with self.assertRaises(ValueError):
            V.forecast_T(f, R2)

    def test_leakage_in_expanding(self):                     # §11 leakage test for T: future spike, earlier forecasts fixed
        import functools
        fitT = functools.partial(V.fit_T, cap=60, patience=15)
        ex = Expanding()
        R0, _ = V.expanding(ex.series(), fitT, V.forecast_T)
        R1, _ = V.expanding(ex.series(spike=True), fitT, V.forecast_T)
        d = int(R0["t1"][(R0["m"] == "A") & (R0["k"] == ex.D_SPIKE_K)][0])
        early = R0["fc"] & (R0["t1"] <= d)
        np.testing.assert_array_equal(R0["F"][early], R1["F"][early])
        self.assertTrue(np.all(np.isfinite(R0["F"][R0["fc"]])))


# ---- §12 confirmation path F-b and the freeze-hash guard ----------------------------------------------------------------
class FakeFreeze:
    """Context manager: pretend a given freeze hash (or None = not frozen) is recorded (tests only); always restores the
    recorded value."""
    def __init__(self, h):
        self.h = h

    def __enter__(self):
        self.saved = V.FREEZE_HASH
        V.FREEZE_HASH = self.h

    def __exit__(self, *a):
        V.FREEZE_HASH = self.saved


class Confirmation(unittest.TestCase):
    H = "abc1234"

    def dev(self):
        return V.expanding(Expanding().series(), V.fit_H, V.forecast_H)[1]

    def conf(self, start="2010-01-01", spike=False):
        rv = sim_log_har(-8.0, np.array([0.40, 0.35, 0.15]), 0.5, 2000, np.random.default_rng(21))
        if spike:
            rv = rv.copy()
            rv[1500] *= 1e3
        return {"GBPUSD": (ymd_days(start, 2000), rv)}

    def test_freeze_recorded(self):                           # Amendment 13 (A13.2): the freeze commit, set once
        self.assertEqual(V.FREEZE_HASH, "d636862e0156e5eec71a01e761b547a0f14cdf45")
        self.assertEqual(V.CONFIRMATION, ("GBPUSD", "USDJPY", "USDCHF", "USDCAD", "NZDUSD"))

    def test_guard_fires_without_freeze(self):                # planted call, every major, with or without a hash
        for rec in (None, V.FREEZE_HASH):                     # not frozen; frozen but the caller passes no / a wrong hash
            with FakeFreeze(rec):
                for m in V.CONFIRMATION:
                    for h in (None, self.H):
                        with self.assertRaises(PermissionError):
                            V.build(m, "no/such/dir", "no/such/dir", freeze_hash=h)   # refused before any file
                with self.assertRaises(PermissionError):
                    V.confirm_forecasts(self.dev(), self.conf(), "H", freeze_hash=self.H)

    def test_data_cli_needs_hash(self):                       # A13.2: the data command refuses a major without the hash
        for args in (["--markets", "GBPUSD"], ["--markets", "NZDUSD", "--freeze-hash", self.H]):
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(PermissionError):
                    V.main(["data", "--history", "no/such/dir", "--out", d] + args)

    def test_major_years(self):                               # A13.3 / A14.2: item 18 file lists
        self.assertEqual(list(V.FX_YEARS["GBPUSD"]), list(range(2002, 2027)))
        self.assertEqual(list(V.FX_YEARS["NZDUSD"]), list(range(2010, 2023)) + [2025, 2026])
        self.assertTrue(set(V.CONFIRMATION) <= set(V.FX_YEARS))

    def test_guard_wrong_hash_and_dev_markets(self):
        with FakeFreeze(self.H):
            for h in (None, "abc1235", ""):
                with self.assertRaises(PermissionError):
                    V.check_market("USDJPY", h)
            V.check_market("USDJPY", self.H)                  # the recorded hash passes
        for m in V.MARKETS:
            V.check_market(m)                                 # dev markets never need a hash

    def test_fb_levels_only(self):
        dev = self.dev()
        with FakeFreeze(self.H):
            R, levels = V.confirm_forecasts(dev, self.conf(), "H", freeze_hash=self.H)
        self.assertEqual(int(R["k"][R["fc"]].min()), 1000)
        self.assertEqual([lv["year"] for lv in levels], [2012, 2013, 2014, 2015])
        fit = {f["year"]: f["fit"] for f in dev}
        for lv in levels:
            Y, f = lv["year"], fit[lv["year"]]
            tr = R["t1"] < Y * 10000 + 101
            a = sum(R["y"][i] - float(np.dot(R["x"][i], f["b"])) for i in np.nonzero(tr)[0]) / int(tr.sum())
            self.assertAlmostEqual(lv["level"]["GBPUSD"], a, delta=1e-10)          # own past only
            sel = R["fc"] & (R["t1"] // 10000 == Y)
            want = np.exp(a + R["x"][sel] @ f["b"] + f["s2"] / 2)                    # dev slopes and s2, unchanged
            np.testing.assert_allclose(R["F"][sel], want, rtol=1e-10)
            self.assertEqual(sorted(f["a"]), ["A", "B"])                             # dev fit not modified

    def test_fb_no_lookahead(self):
        dev = self.dev()
        with FakeFreeze(self.H):
            R0, _ = V.confirm_forecasts(dev, self.conf(), "H", freeze_hash=self.H)
            R1, _ = V.confirm_forecasts(dev, self.conf(spike=True), "H", freeze_hash=self.H)
        d = int(R0["t1"][R0["k"] == 1500][0])
        early = R0["fc"] & (R0["t1"] <= d)
        np.testing.assert_array_equal(R0["F"][early], R1["F"][early])

    def test_year_without_dev_fit_raises(self):              # conf data running past the dev fits (2012-2016)
        with FakeFreeze(self.H):
            with self.assertRaises(ValueError):
                V.confirm_forecasts(self.dev(), self.conf(start="2012-01-01"), "H", freeze_hash=self.H)

    @unittest.skipUnless(HAVE_XGB, "xgboost not installed")
    def test_fb_trees_mean_only(self):
        import functools
        dev = V.expanding(Expanding().series(), functools.partial(V.fit_T, cap=40, patience=10), V.forecast_T)[1]
        with FakeFreeze(self.H):
            R, levels = V.confirm_forecasts(dev, self.conf(), "T", freeze_hash=self.H)
        for lv in levels:
            tr = R["t1"] < lv["year"] * 10000 + 101
            self.assertAlmostEqual(lv["level"]["GBPUSD"], float(R["y"][tr].mean()), delta=1e-12)
        self.assertTrue(np.all(np.isfinite(R["F"][R["fc"]])))


# ---- step 4.1: simulator (§11 + Amendment 7, A7.1-A7.4, A7.8) --------------------------------------------------------
SIM_B = np.array([0.40, 0.35, 0.15])           # synthetic slopes (sum 0.90), not the calibration


def sim_par(a=-0.9, s2=0.25, mean_rv=1e-5, c=-11.5, m="EURUSD"):
    return dict(mean_rv={m: mean_rv}, a={m: a}, b=SIM_B.tolist(), s2=s2, c={m: c})


class Sim(unittest.TestCase):
    def test_calendar_reads_only_ymd_counts(self):          # A7.1 / A7.5: the rv column is never parsed
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "VOL1_RV_X.csv")
            with open(p, "w", newline="") as f:
                f.write(",".join(V.COLS) + "\n")
                f.write("20200101,1,288,288,1,NOT_A_NUMBER,ok,48.0,0\n20200102,1,288,100,0,,ok,24.0,0\n")
            ymd, counts = V.read_calendar(p)
        self.assertEqual(ymd.tolist(), [20200101, 20200102])
        self.assertEqual(counts.tolist(), [True, False])

    def test_calendar_guards_fire(self):                      # dates not increasing; counts not 0 / 1
        import tempfile
        for body in ("20200102,1\n20200101,1\n", "20200101,2\n"):
            with tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "c.csv")
                with open(p, "w", newline="") as f:
                    f.write("ymd,counts\n" + body)
                with self.assertRaises(ValueError):
                    V.read_calendar(p)

    def test_null_moments(self):                              # A7.2: E RV = sigma2, var RV = 2 sigma2^2 / 288
        n, s2 = 40_000, 2e-5
        rv = V.simulate_market(np.random.default_rng(1), np.ones(n, bool), s2)
        se_mean = s2 * math.sqrt(2 / 288 / n)
        self.assertLess(abs(rv.mean() - s2), 4 * se_mean)
        self.assertAlmostEqual(rv.var() / (2 * s2 ** 2 / 288), 1.0, delta=0.05)

    def test_null_by_hand(self):                              # RV of a row = sum of its 288 squared returns
        rv = V.simulate_market(np.random.default_rng(7), np.ones(3, bool), 4e-6)
        z = np.random.default_rng(7).standard_normal((3, 288))
        r = z * math.sqrt(4e-6 / 288)                         # returns with variance sigma2 / 288
        np.testing.assert_allclose(rv, (r ** 2).sum(axis=1), rtol=1e-12)

    def test_block_draw_equals_row_order(self):               # A7.7: one (n, 289) block = per row e, then 288 returns
        a = np.random.default_rng(3).standard_normal((5, 289))
        g = np.random.default_rng(3)
        b = np.vstack([np.r_[g.standard_normal(1), g.standard_normal(288)] for _ in range(5)])
        np.testing.assert_array_equal(a, b)

    def test_dropped_rows_simulated_then_removed(self):      # A7.1: a counts = 0 row consumes its draws, then is dropped
        n = 60
        full = V.simulate_market(np.random.default_rng(5), np.ones(n, bool), 1e-5)
        cnt = np.ones(n, bool)
        cnt[[10, 40]] = False
        part = V.simulate_market(np.random.default_rng(5), cnt, 1e-5)
        np.testing.assert_array_equal(part, full)             # constant truth: every row drew its own 288 returns
        ymd = np.arange(20200101, 20200101 + n, dtype=np.int64)
        out = V.simulate_path(np.random.default_rng(5), {"EURUSD": (ymd, cnt)}, sim_par(), "null")["EURUSD"]
        ew = V.simulate_market(np.random.default_rng(5), cnt, 1e-5, ewma=True)
        np.testing.assert_array_equal(out[0], ymd[cnt])
        np.testing.assert_array_equal(out[1], ew[cnt])        # the null arm is the A9.1 EWMA truth, then available()

    def test_ewma_truth_by_hand(self):                        # A9.1: update on available rows only, lambda 0.94
        cnt = np.array([1, 1, 0, 1, 1], bool)
        rv = V.simulate_market(np.random.default_rng(8), cnt, 2e-6, ewma=True)
        z = np.random.default_rng(8).standard_normal((5, 288))
        chi = (z ** 2).sum(axis=1) / 288
        s2, exp = 2e-6, []
        for i in range(5):
            exp.append(s2 * chi[i])
            if cnt[i]:
                s2 = 0.94 * s2 + 0.06 * exp[-1]
        np.testing.assert_allclose(rv, exp, rtol=1e-12)
        self.assertAlmostEqual(rv[2] / chi[2], rv[3] / chi[3], delta=1e-18)   # dropped row 2 did not update sigma2

    def test_b2_is_the_ewma_truth(self):                      # A9.1: B2's forecast = planted sigma2, apart from its seed
        n = 1300
        cnt = np.ones(n, bool)
        cnt[[100, 700]] = False
        rv = V.simulate_market(np.random.default_rng(12), cnt, 5e-6, ewma=True)
        z = np.random.default_rng(12).standard_normal((n, 288))
        sig2 = rv / ((z ** 2).sum(axis=1) / 288)
        f = V.b2_forecast(rv[cnt])
        np.testing.assert_allclose(f[1000:], sig2[cnt][1000:], rtol=1e-9)

    def test_ewma_and_har_exclusive(self):
        with self.assertRaises(ValueError):
            V.simulate_market(np.random.default_rng(0), np.ones(30, bool), 1e-5, dict(a=0, b=SIM_B, s2=0.1), ewma=True)

    def test_start_rows_at_mean(self):                        # A7.3: rows before 22 available rows: sigma2 = mean_rv
        n, mrv = 80, 3e-6
        cnt = np.ones(n, bool)
        cnt[5] = False                                        # one dropped row: the start then spans 23 rows
        rv = V.simulate_market(np.random.default_rng(9), cnt, mrv, dict(a=-1.0, b=SIM_B, s2=0.2))
        z = np.random.default_rng(9).standard_normal((n, 289))
        chi = (z[:, 1:] ** 2).sum(axis=1) / 288
        np.testing.assert_allclose(rv[:23], mrv * chi[:23], rtol=1e-12)
        self.assertFalse(np.allclose(rv[23], mrv * chi[23]))  # the 23rd row has 22 available rows before it

    def test_recursion_by_hand(self):                         # A7.3: one recursion step from the available rows only
        n, mrv, a, s2 = 40, 2e-6, -1.2, 0.3
        cnt = np.ones(n, bool)
        cnt[30] = False
        rv = V.simulate_market(np.random.default_rng(11), cnt, mrv, dict(a=a, b=SIM_B, s2=s2))
        z = np.random.default_rng(11).standard_normal((n, 289))
        av = rv[:31][cnt[:31]]                                # available rows before row 31 (row 30 dropped)
        x = np.log([av[-1], av[-5:].mean(), av[-22:].mean()])
        sig2 = math.exp(a + SIM_B @ x + math.sqrt(s2) * z[31, 0])
        self.assertAlmostEqual(rv[31] / (sig2 * (z[31, 1:] ** 2).sum() / 288), 1.0, delta=1e-12)

    def test_har_recovered_by_ols(self):                      # A7.3: the planted process has the tested model's form
        n, a, s2 = 30_000, -1.1, 0.25
        mrv = math.exp(a / (1 - SIM_B.sum()))
        rv = V.simulate_market(np.random.default_rng(13), np.ones(n, bool), mrv, dict(a=a, b=SIM_B, s2=s2))
        h = V.har_rows(np.arange(n), rv)
        f = V.har_fit(h["x"][500:], h["y"][500:], np.full(n - 22 - 500, "M"))
        for j in range(3):
            self.assertLess(abs(f["b"][j] - SIM_B[j]), 4 * f["se_b"][j])
        self.assertAlmostEqual(f["s2"], s2 + 2 / 288, delta=0.015)  # A7.2 noise adds about 2 / 288 (b)

    def test_stationarity_guard_fires(self):                  # A7.3 + A8.1 guard: b_d + b_w + b_m < 1, every arm
        for d, c in ((0.0, None), (0.4, -11.0)):
            with self.assertRaises(ValueError):
                V.simulate_market(np.random.default_rng(0), np.ones(30, bool), 1e-5,
                                  dict(a=0, b=[0.5, 0.3, 0.2], s2=0.1), delta=d, c=c)
        V.check_stationary([0.45, 0.35, 0.15])               # 0.95 passes
        rv = V.simulate_market(np.random.default_rng(0), np.ones(3000, bool), math.exp(-11.0),
                               dict(a=-11.0 * 0.02, b=[0.45, 0.38, 0.15], s2=0.25), delta=0.4, c=-11.0)
        self.assertTrue(np.all(np.isfinite(np.log(rv))))      # A8.1: sum 0.98, Delta 0.40 stays finite

    def test_ladder_slope_split(self):                        # A8.1: slope b_d above c, b_d - Delta at or below
        n, a, s2, delta = 30_000, -1.1, 0.25, 0.20
        mu = a / (1 - SIM_B.sum())
        rv = V.simulate_market(np.random.default_rng(17), np.ones(n, bool), math.exp(mu), dict(a=a, b=SIM_B, s2=s2),
                               delta=delta, c=mu)
        h = V.har_rows(np.arange(n), rv)
        x, y = h["x"][500:], h["y"][500:]
        low = (x[:, 0] - mu) * (x[:, 0] <= mu)
        X = np.column_stack([np.ones(len(y)), x, low])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        e = y - X @ coef
        se = math.sqrt(e @ e / (len(y) - 5) * np.linalg.inv(X.T @ X)[4, 4])
        self.assertLess(abs(coef[4] + delta), 4 * se)        # planted term = -Delta (x_d - c) below c
        self.assertLess(abs(coef[1] - SIM_B[0]), 4 * math.sqrt(e @ e / (len(y) - 5) * np.linalg.inv(X.T @ X)[1, 1]))
        self.assertLess(coef[4], -4 * se)                     # and distinguishable from 0 on this long path

    def test_ladder_needs_threshold_and_arm(self):
        with self.assertRaises(ValueError):
            V.simulate_market(np.random.default_rng(0), np.ones(30, bool), 1e-5, dict(a=0, b=SIM_B, s2=0.1), delta=0.1)
        cal = {"EURUSD": (np.arange(30, dtype=np.int64), np.ones(30, bool))}
        for arm, d in (("ladder", 0.0), ("har", 0.1), ("bogus", 0.0)):
            with self.assertRaises(ValueError):
                V.simulate_path(np.random.default_rng(0), cal, sim_par(), arm, d)

    def test_markets_sorted_and_independent(self):            # A7.4 / A7.7: markets in sorted order, own draws each
        p = dict(mean_rv={"AUDUSD": 1e-5, "EURUSD": 2e-5}, a={"AUDUSD": -1.0, "EURUSD": -1.2}, b=SIM_B.tolist(), s2=0.2,
                 c={"AUDUSD": -11.0, "EURUSD": -11.0})
        cal = {m: (np.arange(50, dtype=np.int64), np.ones(50, bool)) for m in ("EURUSD", "AUDUSD")}
        out = V.simulate_path(np.random.default_rng(21), cal, p, "har")
        g = np.random.default_rng(21)
        aud = V.simulate_market(g, cal["AUDUSD"][1], 1e-5, dict(a=-1.0, b=SIM_B, s2=0.2))
        eur = V.simulate_market(g, cal["EURUSD"][1], 2e-5, dict(a=-1.2, b=SIM_B, s2=0.2))
        np.testing.assert_array_equal(out["AUDUSD"][1], aud)
        np.testing.assert_array_equal(out["EURUSD"][1], eur)
        out2 = V.simulate_path(np.random.default_rng(21), dict(reversed(list(cal.items()))), p, "har")
        np.testing.assert_array_equal(out2["EURUSD"][1], eur) # dict order does not matter

    def test_reproducible(self):                              # same seed -> byte-identical path
        cal = {"EURUSD": (np.arange(100, dtype=np.int64), np.ones(100, bool))}
        a = V.simulate_path(np.random.default_rng(V.SIM_SEED), cal, sim_par(), "ladder", 0.4)["EURUSD"][1]
        b = V.simulate_path(np.random.default_rng(V.SIM_SEED), cal, sim_par(), "ladder", 0.4)["EURUSD"][1]
        self.assertEqual(a.tobytes(), b.tobytes())


if __name__ == "__main__":
    unittest.main()
