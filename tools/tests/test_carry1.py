"""Tests for tools/carry1.py, step 1: rates and signal (CARRY1 criteria §2-§3, A3.2, A4.2, A5.2, A5.3).
Synthetic rate files only; each guard has a test that fails when the guard is disabled."""
import hashlib
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import carry1 as C  # noqa: E402


def write_rates(folder, series, manifest=True):
    """series: {cur: [(yyyy-mm, value or '')]}; writes FRED-style CSVs (+ MANIFEST.md with true hashes)."""
    rows = []
    for cur, obs in series.items():
        sid = C.series_id(cur)
        path = os.path.join(folder, sid + ".csv")
        with open(path, "w", newline="\n") as f:
            f.write("observation_date,%s\n" % sid)
            for ym, v in obs:
                f.write("%s-01,%s\n" % (ym, v))
        with open(path, "rb") as f:
            rows.append("| %s | url | %d | a | b | %s |" % (sid, len(obs), hashlib.sha256(f.read()).hexdigest()))
    if manifest:
        with open(os.path.join(folder, "MANIFEST.md"), "w", newline="\n") as f:
            f.write("| Series | URL | Rows | First | Last | sha256 |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


def months(y0, m0, vals):
    out, y, m = [], y0, m0
    for v in vals:
        out.append(("%04d-%02d" % (y, m), v))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


class TestLoad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_known_values(self):
        write_rates(self.d, {"EUR": months(2020, 1, ["1.5", "2.0"]), "USD": months(2020, 1, ["3.0", "2.5"])})
        r, fills = C.load_rates(self.d, ("EUR", "USD"))
        self.assertEqual(r["EUR"][C.mi_of(20200201)], 2.0)
        self.assertEqual(fills, [])

    def test_hash_guard(self):
        write_rates(self.d, {"EUR": months(2020, 1, ["1.5", "2.0"])})
        with open(os.path.join(self.d, C.series_id("EUR") + ".csv"), "a") as f:
            f.write("2020-03-01,9.9\n")                                # file changed after the manifest
        with self.assertRaises(C.RateError):
            C.load_rates(self.d, ("EUR",))

    def test_header_guard(self):
        write_rates(self.d, {"EUR": months(2020, 1, ["1.5"])})
        p = os.path.join(self.d, C.series_id("EUR") + ".csv")
        with open(p) as f:
            txt = f.read().replace(C.series_id("EUR"), "OTHER")
        with open(p, "w", newline="\n") as f:
            f.write(txt)
        with self.assertRaises(C.RateError):
            C.load_rates(self.d, ("EUR",), check_hash=False)

    def test_month_sequence_guard(self):
        write_rates(self.d, {"EUR": [("2020-01", "1"), ("2020-03", "1")]})
        with self.assertRaises(C.RateError):
            C.load_rates(self.d, ("EUR",))

    def test_blank_not_allowed_stops(self):
        write_rates(self.d, {"EUR": months(2020, 1, ["1", "", "1"])})
        with self.assertRaises(C.RateError):
            C.load_rates(self.d, ("EUR",))

    def test_blank_allowed_carried_forward(self):                    # A5.3 G-a on the real month
        write_rates(self.d, {"USD": months(2020, 2, ["1.6", "1.4", "", "0.4"])})
        r, fills = C.load_rates(self.d, ("USD",))
        self.assertEqual(r["USD"][2020 * 12 + 3], 1.4)
        self.assertEqual(fills, [("USD", 2020 * 12 + 3, 2020 * 12 + 2)])

    def test_real_fill_rule_is_only_us_april_2020(self):
        self.assertEqual(C.FILL_ALLOWED, {("USD", 2020 * 12 + 3): 2020 * 12 + 2})


class TestSignal(unittest.TestCase):
    def rates(self):
        # EUR - USD by month 2020-01 .. 2020-06: +1, -1, 0, +2, -3, +0.5
        e = [1.0, 1.0, 2.0, 4.0, 1.0, 2.5]
        u = [0.0, 2.0, 2.0, 2.0, 4.0, 2.0]
        return {"EUR": {2020 * 12 + i: v for i, v in enumerate(e)}, "USD": {2020 * 12 + i: v for i, v in enumerate(u)}}

    def test_lag2_known_answer(self):
        r = self.rates()
        self.assertEqual(C.signal(r, "EURUSD", 2020 * 12 + 2), +1)    # March uses January (+1)
        self.assertEqual(C.signal(r, "EURUSD", 2020 * 12 + 3), -1)    # April uses February (-1)
        self.assertEqual(C.signal(r, "EURUSD", 2020 * 12 + 4), 0)     # May uses March (0): flat, A3.2
        self.assertEqual(C.signal(r, "EURUSD", 2020 * 12 + 5), +1)    # June uses April (+2)

    def test_lookahead_guard(self):
        with self.assertRaises(C.LookAheadError):
            C.signal(self.rates(), "EURUSD", 2020 * 12 + 4, lag=1)

    def test_missing_rate_guard(self):
        with self.assertRaises(C.MissingRate):
            C.signal(self.rates(), "EURUSD", 2020 * 12 + 1)          # needs 2019-12

    def test_coverage_guard_lists_missing(self):
        r = self.rates()
        self.assertEqual(C.check_coverage(r, "EURUSD", 20200315, 20200620), 4)
        with self.assertRaises(C.MissingRate):
            C.check_coverage(r, "EURUSD", 20200215, 20200620)        # February's signal month 2019-12 missing
        with self.assertRaises(C.MissingRate):
            C.check_coverage(r, "EURUSD", 20200315, 20200720)        # July accrual month missing

    def test_sign_flips_known_answer(self):
        # signals Mar..Jun: +1, -1, 0, +1 -> 3 changes, 1 flat month
        self.assertEqual(C.sign_flips(self.rates(), "EURUSD", 20200301, 20200630), (3, 1))

    def test_pair_orientation(self):
        r = {"USD": {0: 2.0}, "JPY": {0: 0.5}}
        self.assertEqual(C.differential(r, "USDJPY", 0), 1.5)          # base minus quote


class TestWindow(unittest.TestCase):
    def test_end_before_applied(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="\n") as f:
            f.write("market,t1\nEURUSD,20081112\nEURUSD,20260130\nEURUSD,20260202\nAUDUSD,20260529\n")
            p = f.name
        try:
            self.assertEqual(C.window("EURUSD", p), (20081112, 20260130))    # A5.2
            self.assertEqual(C.window("AUDUSD", p), (20260529, 20260529))
        finally:
            os.remove(p)


class TestPairReturns(unittest.TestCase):
    """Step 2 (Amendment 6): hand-calculated nets."""
    SP = 0.0001
    MK = 0.8556

    def rates(self, eur):
        # USD 1.0 every month 2019-12 .. 2020-06; EUR given per month index offset from 2019-12
        r = {"USD": {}, "EUR": {}}
        for i in range(7):
            mi = 2019 * 12 + 11 + i
            r["USD"][mi] = 1.0
            r["EUR"][mi] = eur[i] if isinstance(eur, list) else eur
        return r

    def test_known_answer_two_days_three_arms(self):
        r = self.rates(3.0)                                   # d = +2 every month -> long
        days = [(20200305, 1.00), (20200306, 1.01), (20200309, 0.99)]
        fc = {20200306: (0.04 / 252, 0.01 / 252), 20200309: (0.01 / 252, 0.01 / 252)}   # sizes 0.5 / 1.0, then 1.0 / 1.0
        out = C.pair_returns(days, fc, 20200306, 20200309, r, "EURUSD", self.SP, self.MK, 2)
        R1, R2 = 0.01, 0.99 / 1.01 - 1
        exp = {
            "AH": [0.5 * R1 + 0.5 * 2 / 36500 - 0.5 * self.MK / 36500 - 0.5 * 2 * self.SP / 1.00,
                   1.0 * R2 + 1.0 * 2 * 3 / 36500 - 1.0 * self.MK * 3 / 36500 - 0.5 * 2 * self.SP / 1.01],
            "AE": [1.0 * R1 + 2 / 36500 - self.MK / 36500 - 1.0 * 2 * self.SP / 1.00,
                   1.0 * R2 + 2 * 3 / 36500 - self.MK * 3 / 36500 - 0.0],
            "AU": [R1 + 2 / 36500 - self.MK / 36500 - 2 * self.SP / 1.00,
                   R2 + 2 * 3 / 36500 - self.MK * 3 / 36500 - 0.0],
        }
        for a in C.ARMS:
            got = [x[1] for x in out["arms"][a]]
            for g, e in zip(got, exp[a]):
                self.assertAlmostEqual(g, e, places=15)
            self.assertEqual(len(got), 2)
        self.assertEqual(out["counts"]["days"], 2)

    def test_flip_costs_twice_size_once(self):                   # A6.1
        r = self.rates([3.0, 3.0, 0.0, 0.0, 0.0, 0.0, 0.0])   # d: Dec +2, Jan +2, Feb -1 -> Mar long, Apr short
        days = [(20200330, 1.0), (20200331, 1.0), (20200401, 1.0)]
        fc = {20200331: (0.01 / 252, 0.01 / 252), 20200401: (0.01 / 252, 0.01 / 252)}
        out = C.pair_returns(days, fc, 20200331, 20200401, r, "EURUSD", self.SP, 0.0, 1)
        au = out["arms"]["AU"]
        self.assertEqual([x[2] for x in au], [1.0, -1.0])
        self.assertAlmostEqual(au[1][1], -1.0 * (-1) / 36500 - 2 * self.SP, places=15)   # d(Apr) = -1, short earns +1
        self.assertEqual(out["counts"]["flips"], 1)

    def test_short_pays_markup(self):                            # markup on |w|, also when short
        r = self.rates(0.0)                                   # d = -1 every month -> short
        days = [(20200305, 1.0), (20200306, 1.0)]
        fc = {20200306: (0.01 / 252, 0.01 / 252)}
        out = C.pair_returns(days, fc, 20200306, 20200306, r, "EURUSD", 0.0, self.MK, 1)
        au = out["arms"]["AU"][0]
        self.assertEqual(au[2], -1.0)
        self.assertAlmostEqual(au[1], 1 / 36500 - self.MK / 36500, places=15)   # earns +1% carry, pays markup

    def test_cap(self):
        r = self.rates(3.0)
        days = [(20200305, 1.0), (20200306, 1.0)]
        fc = {20200306: (1e-12, 0.01 / 252)}
        out = C.pair_returns(days, fc, 20200306, 20200306, r, "EURUSD", self.SP)
        self.assertEqual(out["arms"]["AH"][0][2], C.CAP)
        self.assertEqual(out["counts"]["capped_AH"], 1)

    def test_hold_day(self):                                     # A6.5
        r = self.rates(3.0)
        days = [(20200305, 1.0), (20200306, 1.0), (20200309, 1.0)]
        fc = {20200306: (0.04 / 252, 0.04 / 252)}
        out = C.pair_returns(days, fc, 20200306, 20200309, r, "EURUSD", self.SP, 0.0, 1)
        ah = out["arms"]["AH"]
        self.assertEqual([x[2] for x in ah], [0.5, 0.5])
        self.assertAlmostEqual(ah[1][1], 0.5 * 2 * 3 / 36500, places=15)          # no spread on a hold day
        self.assertEqual(out["counts"]["hold"], 1)

    def test_guard_forecast_without_close(self):                 # A2.3
        r = self.rates(3.0)
        with self.assertRaises(C.DayError):
            C.pair_returns([(20200305, 1.0), (20200309, 1.0)], {20200306: (1e-4, 1e-4), 20200309: (1e-4, 1e-4)},
                           20200306, 20200309, r, "EURUSD", self.SP)

    def test_guard_order(self):
        with self.assertRaises(C.DayError):
            C.pair_returns([(20200306, 1.0), (20200305, 1.0)], {}, 20200306, 20200306, self.rates(3.0), "EURUSD", self.SP)

    def test_guard_bad_forecast(self):
        with self.assertRaises(C.DayError):
            C.pair_returns([(20200305, 1.0), (20200306, 1.0)], {20200306: (0.0, 1e-4)}, 20200306, 20200306,
                           self.rates(3.0), "EURUSD", self.SP)


if __name__ == "__main__":
    unittest.main()
