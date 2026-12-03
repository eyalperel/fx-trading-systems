"""Tests for tools/carry1.py, step 1: rates and signal (CARRY1 criteria §2-§3, A3.2, A4.2, A5.2, A5.3).
Synthetic rate files only; each guard has a test that fails when the guard is disabled."""
import hashlib
import math
import os
import sys
import tempfile
import unittest

import numpy as np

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


class TestGates(unittest.TestCase):
    """Step 3 (§6): G1 / G2 on VOL1's circular block bootstrap; pw stand-in (arch not needed)."""
    PW = staticmethod(lambda x: 1.0)                          # -> L = floor 22

    def series(self, rng, n=30, shift=(0.001, 0.002, -0.001)):
        d = np.arange(20200101, 20200101 + n)
        return {m: (d, rng.normal(mu, 0.01, n)) for m, mu in zip(("A", "B", "C"), shift)}

    def test_moments_equal_brute_force(self):
        V = C._vol1()
        rng = np.random.default_rng(1)
        x = rng.normal(size=30)
        has = (rng.random(30) > 0.3).astype(np.int64)
        x = x * has
        st = rng.integers(0, 30, size=(50, 2))
        s1, s2, c = C.boot_moments(x, has, st, 22)
        idx = V.cbb_indices(st, 30, 22)
        np.testing.assert_allclose(s1, x[idx].sum(axis=1), atol=1e-12)
        np.testing.assert_allclose(s2, (x * x)[idx].sum(axis=1), atol=1e-12)
        np.testing.assert_array_equal(c, has[idx].sum(axis=1))

    def test_g1_identity_draws(self):
        s = self.series(np.random.default_rng(2))
        ident = np.array([[0, 22]] * 10)                     # each draw = the original sample: D* = D
        r = C.g1(s, pw=self.PW, starts=ident)
        self.assertEqual(r["L"], 22)
        self.assertAlmostEqual(r["D"], np.mean([np.mean(v) for _, v in s.values()]), places=15)
        np.testing.assert_allclose(r["Dstar"], r["D"], atol=1e-15)
        self.assertEqual(r["p"], 0.0 if r["D"] > 0 else 1.0)

    def test_g1_direction(self):                              # a positive premium passes, a negative one fails
        rng = np.random.default_rng(3)
        d = np.arange(400)
        pos = {m: (d, rng.normal(0.004, 0.01, 400)) for m in "ABC"}
        neg = {m: (d, rng.normal(-0.004, 0.01, 400)) for m in "ABC"}
        self.assertTrue(C.g1(pos, draws=500, pw=self.PW)["passed"])
        r = C.g1(neg, draws=500, pw=self.PW)
        self.assertFalse(r["passed"])
        self.assertGreater(r["p"], 0.9)

    def test_g1_agreement_rule(self):
        d = np.arange(30)
        s = {"A": (d, np.full(30, 0.01)), "B": (d, np.full(30, 0.01)), "C": (d, np.full(30, -0.001))}
        r = C.g1(s, pw=self.PW, starts=np.array([[0, 22]] * 5))
        self.assertEqual((r["agree"], r["need"]), (2, 2))
        self.assertTrue(r["passed"])
        s["B"] = (d, np.full(30, -0.001))
        self.assertFalse(C.g1(s, pw=self.PW, starts=np.array([[0, 22]] * 5))["passed"])   # 1 of 3

    def test_g1_empty_draw_counts_against(self):
        d1, d2 = np.arange(0, 25), np.arange(25, 30)
        s = {"A": (d1, np.full(25, 0.01)), "B": (d1, np.full(25, 0.01)), "C": (d2, np.full(5, 0.01))}
        r = C.g1(s, pw=self.PW, starts=np.array([[0, 0], [0, 22]]))   # draw 1 never reaches C's dates
        self.assertEqual(r["empty"], 1)
        self.assertEqual(r["p"], 0.5)

    def test_g2_paired_brute_force(self):
        V = C._vol1()
        rng = np.random.default_rng(4)
        d = np.arange(30)
        a = {m: (d, rng.normal(0.001, 0.01, 30)) for m in "ABC"}
        e = {m: (d, a[m][1] * 1.1 + rng.normal(0, 0.002, 30)) for m in "ABC"}
        st = rng.integers(0, 30, size=(20, 2))
        r = C.g2(a, e, pw=self.PW, starts=st)
        idx = V.cbb_indices(st, 30, 22)
        exp = np.mean([[C.sharpe(a[m][1][i]) - C.sharpe(e[m][1][i]) for m in "ABC"] for i in idx], axis=1)
        np.testing.assert_allclose(r["Dstar"], exp, atol=1e-10)
        self.assertAlmostEqual(r["D"], np.mean([C.sharpe(a[m][1]) - C.sharpe(e[m][1]) for m in "ABC"]), places=12)

    def test_g2_identical_arms_fail(self):
        rng = np.random.default_rng(5)
        a = self.series(rng)
        r = C.g2(a, a, pw=self.PW, starts=np.array([[0, 22]] * 4))
        self.assertEqual(r["D"], 0.0)
        self.assertFalse(r["passed"])

    def test_g2_pairing_guard(self):
        rng = np.random.default_rng(6)
        a = self.series(rng)
        e = {m: (dd + 1, v) for m, (dd, v) in a.items()}
        with self.assertRaises(ValueError):
            C.g2(a, e, pw=self.PW)

    def test_confirmation_agreement(self):
        self.assertEqual(C.AGREE, {3: 2, 5: 3})


class TestControls(unittest.TestCase):
    """Step 4 (§7, Amendment 7) on synthetic inputs."""

    def setup(self, F=0.01 / 252, V=0.0, n=6):
        t = np.array([20200302, 20200303, 20200304, 20200305, 20200306, 20200309][:n])
        rates = {"EUR": {}, "USD": {}}
        for i in range(8):
            mi = 2019 * 12 + 11 + i
            rates["EUR"][mi], rates["USD"][mi] = 3.0, 1.0           # d = +2, long
        dates = [C._date(x) for x in t]
        nn = np.array([1] + [(b - a).days for a, b in zip(dates, dates[1:])], dtype=float)
        inp = dict(t=t, rv=np.full(len(t), V), FH=np.full(len(t), F), FE=np.full(len(t), F), d=np.full(len(t), 2.0),
                   sg=np.ones(len(t)), n=nn, price=1.2, spread=0.0001, first=int(t[0]), last=int(t[-1]))
        return inp, rates

    def test_premium_c_known_answer(self):
        inp, _ = self.setup(F=0.04 / 252)
        V = np.full(6, 0.0001)
        self.assertAlmostEqual(C.premium_c(inp, 0.5, V), 0.5 * math.sqrt(0.0001) / math.sqrt(252), places=15)

    def test_premium_c_varying_sizes(self):                      # A7.3 with two sizes 0.5 and 1.0
        inp, _ = self.setup(n=2)
        inp["FH"] = np.array([0.04 / 252, 0.01 / 252])
        V = np.array([1e-4, 4e-4])
        exp = 0.5 * math.sqrt((0.25 * 1e-4 + 1.0 * 4e-4) / 2) / (math.sqrt(252) * 0.75)
        self.assertAlmostEqual(C.premium_c(inp, 0.5, V), exp, places=15)

    def test_null_drift_cancels_carry(self):                    # A7.2: zero variance -> gross AH = 0 exactly-ish
        inp, rates = self.setup()
        _, gross = C.sim_pair(inp, rates, "EURUSD", np.random.default_rng(0), 0.0, "rv")
        np.testing.assert_allclose(gross, 0.0, atol=1e-15)

    def test_premium_sign_and_size(self):                       # A7.3: gross AH = |w| c per day when V = 0
        inp, rates = self.setup(F=0.04 / 252)
        V = np.full(6, 0.0001)
        c = C.premium_c(inp, 0.6, V)
        inp["rv"] = np.zeros(6)
        inp2 = dict(inp)
        _, gross = C.sim_pair(inp2, rates, "EURUSD", np.random.default_rng(0), 0.6, "rv")
        c0 = C.premium_c(inp2, 0.6, inp2["rv"])               # V = 0 -> c = 0
        self.assertEqual(c0, 0.0)
        self.assertGreater(c, 0)
        inp3 = dict(inp, sg=-np.ones(6), d=np.full(6, -2.0))
        rates3 = {"EUR": {k: 1.0 for k in rates["EUR"]}, "USD": {k: 3.0 for k in rates["USD"]}}
        inp3["rv"] = V
        net, g = C.sim_pair(inp3, rates3, "EURUSD", np.random.default_rng(1), 0.6, "rv")
        self.assertTrue(all(x[2] < 0 for x in net["arms"]["AH"]))   # short when d < 0

    def test_premium_direction_in_mean(self):                   # planted premium raises the AH mean, null leaves it ~0
        inp, rates = self.setup(F=0.0001)
        inp["rv"] = np.full(6, 1e-12)
        _, g0 = C.sim_pair(inp, rates, "EURUSD", np.random.default_rng(2), 0.0, "rv")
        _, g1 = C.sim_pair(inp, rates, "EURUSD", np.random.default_rng(2), 1.0, "rv")
        self.assertGreater(np.mean(g1), np.mean(g0) + 1e-9)

    def test_g2null_uses_ewma_truth(self):
        inp, rates = self.setup()
        inp["rv"] = np.full(6, 1.0)                              # would explode the path if used
        inp["FE"] = np.zeros(6) + 1e-20
        net, _ = C.sim_pair(inp, rates, "EURUSD", np.random.default_rng(3), 0.0, "FE")
        self.assertTrue(all(abs(x[1]) < 1e-3 for x in net["arms"]["AE"]))

    def test_plan_and_pa(self):
        self.assertEqual([c for c, _, _ in C.control_plan()], ["null"] + ["ladder"] * 5)
        self.assertEqual([c for c, _, _ in C.control_plan(0.6)][-2:], ["G2null", "G2real"])
        self.assertEqual(len(C.control_plan(0.8)), 6)                    # P-a: no G2 controls at bound 0.8

    def rows(self, null_pass, ladder, g2null=None, paths=10):
        r = [dict(control="null", S=0.0, path=k, G1=k < null_pass, gross_sharpe_AH={"A": 0.0}) for k in range(paths)]
        for S, npass in zip(C.RUNGS, ladder):
            r += [dict(control="ladder", S=S, path=k, G1=k < npass, gross_sharpe_AH={"A": S}) for k in range(paths)]
        if g2null is not None:
            r += [dict(control="G2null", S=0.4, path=k, G2=k < g2null) for k in range(paths)]
            r += [dict(control="G2real", S=0.4, path=k, G2=k < 2) for k in range(paths)]
        return r

    def test_summarize_bound_and_decision(self):
        s = C.summarize(self.rows(1, [2, 8, 9, 10, 10], g2null=1), paths=10)
        self.assertEqual(s["bound"], 0.4)
        self.assertTrue(s["real_read_allowed"])
        self.assertAlmostEqual(s["P18_mean_gross_sharpe"]["0.6"], 0.6)
        s = C.summarize(self.rows(1, [2, 7, 7, 8, 10], g2null=1), paths=10)
        self.assertEqual(s["bound"], 0.8)
        self.assertFalse(s["real_read_allowed"])                         # P-a: bound >= 0.8
        s = C.summarize(self.rows(2, [9, 10, 10, 10, 10], g2null=1), paths=10)
        self.assertEqual(s["G1_null_rate"], 0.2)
        self.assertFalse(s["real_read_allowed"])                         # null control fails
        s = C.summarize(self.rows(0, [9, 10, 10, 10, 10], g2null=2), paths=10)
        self.assertFalse(s["real_read_allowed"])                         # G2 null fails
        s = C.summarize(self.rows(0, [9, 10, 10, 10, 10]), paths=10)
        self.assertFalse(s["real_read_allowed"])                         # G2 controls not run yet

    def test_seed_rule(self):
        self.assertEqual(C.PATH_SEED, 20261203)
        self.assertEqual(C.CTRL_ID, {"null": 0, "G2null": 6, "G2real": 7})


class TestRealRead(unittest.TestCase):
    """Step 5 (Amendment 10): guards and the pure core, on synthetic prices only."""

    def test_closes_last_price_of_vol1_day(self):
        import datetime as dt
        D = C._vol1().D
        recs = [(2020, 3, 2, 18, 0, 0, 1.0), (2020, 3, 3, 10, 0, 0, 1.25), (2020, 3, 3, 18, 0, 0, 1.5),
                (2020, 3, 4, 12, 0, 0, 1.75)]   # float32-exact (.t6 prices are float32)
        a = np.zeros(len(recs), dtype=D.REC_DT)
        for i, (y, mo, d, hh, mi, ss, px) in enumerate(recs):
            a["t"][i] = D.dt_to_ole(dt.datetime(y, mo, d, hh, mi, ss, tzinfo=D.NY).astimezone(D.UTC))
            a["h"][i] = a["l"][i] = a["o"][i] = a["c"][i] = px
        self.assertEqual(C.closes_from_m1(a), [(20200303, 1.25), (20200304, 1.75)])

    def test_confirmation_pair_refused_before_freeze(self):
        self.assertIsNone(C.FREEZE_HASH)
        with self.assertRaises(PermissionError):
            C.closes("GBPUSD", "nowhere")
        C.check_pair("EURUSD")                                   # dev passes

    def test_check_days_guard(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "VOL1_RV_EURUSD.csv"), "w", newline="\n") as f:
                f.write("ymd,rv\n20200303,1\n20200304,1\n")
            C.check_days("EURUSD", [(20200303, 1.0), (20200304, 1.0)], res=d)
            with self.assertRaises(C.DayError):
                C.check_days("EURUSD", [(20200303, 1.0)], res=d)

    def test_check_sha_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.csv")
            with open(p, "w") as f:
                f.write("a")
            C.check_sha(p, hashlib.sha256(b"a").hexdigest(), "x")
            with self.assertRaises(C.RateError):
                C.check_sha(p, hashlib.sha256(b"b").hexdigest(), "x")

    def test_check_fresh_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "out.json")
            C.check_fresh(p)
            open(p, "w").close()
            with self.assertRaises(FileExistsError):
                C.check_fresh(p)

    def test_check_committed_guard(self):
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: C._git(d, *a)
            g("init", "-q")
            g("config", "user.email", "t@t")
            g("config", "user.name", "t")
            p = os.path.join(d, "rec.md")
            with open(p, "w") as f:
                f.write("x")
            with self.assertRaises(PermissionError):
                C.check_committed(p)                             # untracked
            g("add", "rec.md")
            g("commit", "-q", "-m", "r")
            C.check_committed(p)
            with open(p, "a") as f:
                f.write("y")
            with self.assertRaises(PermissionError):
                C.check_committed(p)                             # modified after commit

    def test_g2_only_if_g1_passes(self):                     # §6: G2 runs only after a G1 pass
        from unittest import mock
        rates, _ = C.load_rates()
        pd = {}
        for pair in C.DEV:
            first, last = C.window(pair)
            ds = sorted(t for t in C.forecasts(pair) if first <= t <= last)
            pd[pair] = [(19990101, 1.0)] + [(t, 1.0) for t in ds]
        fake_g2 = dict(passed=False, p=1.0, Dstar=np.zeros(1))
        for passed in (False, True):
            with mock.patch.object(C, "g1", return_value=dict(passed=passed, p=0.5, Dstar=np.zeros(1))), \
                    mock.patch.object(C, "g2", return_value=fake_g2) as m2:
                r = C.real_read(pd, rates, pw=lambda x: 1.0, draws=10)
            self.assertEqual(m2.called, passed)
            self.assertEqual(r["G2"] is None, not passed)

    def test_real_read_core_on_fake_prices(self):            # real dates, forecasts and rates; synthetic prices
        rates, _ = C.load_rates()
        pd = {}
        for pair in C.DEV:
            first, last = C.window(pair)
            ds = sorted(t for t in C.forecasts(pair) if first <= t <= last)
            px = 1.0
            pd[pair] = [(19990101, px)] + [(t, px * (1 + 1e-5) ** (i + 1)) for i, t in enumerate(ds)]
        r = C.real_read(pd, rates, pw=lambda x: 1.0, draws=50)
        self.assertEqual(sorted(r["pairs"]), sorted(C.DEV))
        self.assertIn("passed", r["G1"])
        for pair in C.DEV:
            c = r["pairs"][pair]
            self.assertEqual(c["counts"]["hold"], 0)
            self.assertLess(c["x2"]["AH"]["mean"], c["x1"]["AH"]["mean"])          # more spread, less net
            self.assertLessEqual(c["x1"]["AH"]["mean"], c["gross"]["AH"]["mean"])


if __name__ == "__main__":
    unittest.main()
