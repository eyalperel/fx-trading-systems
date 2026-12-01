"""Tests for tools/prem3.py (PREM3 K1-K3 and guards; criteria + Amendment 1)."""
import hashlib
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import prem1 as P1  # noqa: E402
import prem3 as P  # noqa: E402


def clustered(n, seed=1):
    """Heavy-tailed returns with volatility clustering (so H / L labels both occur)."""
    rng = np.random.default_rng(seed)
    vol = np.exp(np.cumsum(rng.normal(0, 0.05, n)) * 0.5)
    return 0.01 * vol * rng.standard_t(4, n) + 0.0003


# ---- K2 labels ---------------------------------------------------------------------------------------------------------
class Labels(unittest.TestCase):
    def test_sigma_hand(self):
        s = P.sigma(np.array([1.0, 2.0, 3.0, 4.0]), 2)
        self.assertTrue(np.isnan(s[0]))
        np.testing.assert_allclose(s[1:], np.sqrt([2.5, 6.5, 12.5]), rtol=0, atol=1e-15)

    def test_rolling_median_equals_numpy(self):
        x = np.concatenate([[np.nan] * 3, np.random.default_rng(2).normal(size=60)])
        for w in (4, 5, 8):
            got = P.rolling_median(x, w)
            for i in range(len(x)):
                win = x[max(0, i - w + 1): i + 1]
                want = np.median(win) if i >= w - 1 and not np.isnan(win).any() else np.nan
                if np.isnan(want):
                    self.assertTrue(np.isnan(got[i]), (w, i))
                else:
                    self.assertEqual(got[i], want, (w, i))

    def test_first_label_index(self):                      # A1.3: 270 (D1), 2,308 (H4)
        for fam, first in (("fx", 270), ("btc", 2308)):
            lab = P.labels(clustered(first + 400, 3), fam)
            self.assertEqual(int(np.argmax(lab >= 0)), first, fam)
            self.assertTrue((lab[:first] == -1).all())
            self.assertTrue(set(np.unique(lab[first:])) <= {0, 1})

    def test_no_future_value_enters(self):
        x = clustered(900, 4)
        lab = P.labels(x, "fx")
        y = x.copy()
        y[600:] *= -7.0                                    # change everything after t = 599
        lab2 = P.labels(y, "fx")
        np.testing.assert_array_equal(lab[:600], lab2[:600])
        self.assertFalse(np.array_equal(lab[600:], lab2[600:]))      # the guard can see a change

    def test_threshold_strict(self):
        # constant |x|: sigma equals its median everywhere -> L (not H)
        lab = P.labels(np.tile([0.01, -0.01], 300), "fx")
        self.assertTrue((lab[lab >= 0] == 0).all())

    def test_both_regimes_occur(self):
        lab = P.labels(clustered(3000, 5), "fx")
        h = (lab == 1).sum() / (lab >= 0).sum()
        self.assertTrue(0.2 < h < 0.8, h)


# ---- K1 generator ------------------------------------------------------------------------------------------------------
class Generator(unittest.TestCase):
    def test_sign_surrogate_keeps_labels(self):
        r = clustered(1500, 6)
        lab = P.labels(P.demean(r), "fx")
        rng = np.random.default_rng(7)
        for _ in range(5):
            np.testing.assert_array_equal(P.labels(P1.sign_surrogate(r, rng), "fx"), lab)

    def test_raw_r_labels_can_differ(self):
        # the de-meaning matters: with a large mean, raw-r labels differ from de-meaned labels (why A1 / decision 1 fix e)
        r = clustered(1500, 8) + 0.01
        self.assertFalse(np.array_equal(P.labels(r, "fx"), P.labels(P.demean(r), "fx")))

    def test_coef_by_label(self):
        c = P.coef_by_label(np.array([-1, 1, 0, 1, 1], dtype=np.int8), {1: 0.5})
        np.testing.assert_array_equal(c, [0, 0, 0.5, 0, 0.5])

    def test_planted_term_zero_outside_R(self):
        r = clustered(1200, 9)
        lab = P.labels(P.demean(r), "fx")
        rs = P1.sign_surrogates(r, np.random.default_rng(10), 4)
        c = P.coef_by_label(lab, {1: 0.3})
        for kind in ("ar1", "mom"):
            x = P.plant(kind, rs, c, "fx")
            off = c == 0
            np.testing.assert_array_equal(x[:, off], rs[:, off])
            self.assertGreater(np.abs(x[:, ~off] - rs[:, ~off]).max(), 0)

    def test_rowwise_equals_vectorised(self):
        r = clustered(700, 11)
        lab = P.labels(P.demean(r), "fx")
        rs = P1.sign_surrogates(r, np.random.default_rng(12), 3)
        c = P.coef_by_label(lab, {0: -0.2})
        for kind in ("ar1", "mom"):
            X = P.plant(kind, rs, c, "fx")
            for d in range(3):
                np.testing.assert_allclose(P.plant(kind, rs[d], c, "fx"), X[d], rtol=0, atol=1e-15)

    def test_mom_recursion_hand(self):
        rs = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        c = np.array([0, 0, 0.5, 0, 0.5])
        x = P.plant_mom_regime(rs, c, 2)
        # t=2: 3 + .5*(1+2)/2 = 3.75; t=3: 4; t=4: 5 + .5*(3.75+4)/2 = 6.9375
        np.testing.assert_allclose(x, [1, 2, 3.75, 4, 6.9375], rtol=0, atol=1e-15)


# ---- K3 estimator ------------------------------------------------------------------------------------------------------
class Estimator(unittest.TestCase):
    def setUp(self):
        self.x = np.tile([1.0, 1.0, -1.0, -1.0], 25)       # mean exactly 0
        n = len(self.x)
        self.lab = np.where(np.arange(n) % 2 == 1, 1, 0).astype(np.int8)   # window t even -> lab[t-1] odd -> H

    def test_continuation_reversal_mixed(self):
        v = P.vr_regime(self.x, self.lab, (2,))
        self.assertEqual(v[0, 0], 2.0)                     # H: all continuation windows
        self.assertEqual(v[1, 0], 0.0)                     # L: all reversal windows
        allh = np.ones(len(self.x), dtype=np.int8)
        self.assertAlmostEqual(P.vr_regime(self.x, allh, (2,))[0, 0], 1.0, places=14)   # mixed
        self.assertTrue(np.isnan(P.vr_regime(self.x, allh, (2,))[1, 0]))                 # no L window

    def test_known_answer_U1(self):
        for seed in (13, 14):
            x = clustered(5000, seed)
            for q in (2, 5, 10, 20, 40, 60, 240):
                a, b = P.lm_from_a1(x, q), P1.vr(x, q)
                self.assertLess(abs(a / b - 1), 1e-10, (seed, q))
                self.assertGreater(abs(P.vr_all_windows(x, q) / b - 1), 0, (seed, q))   # the factor is real

    def test_unlabelled_equals_all_labels_one_regime(self):
        x = clustered(800, 15)
        lab = np.ones(len(x), dtype=np.int8)
        for q in (2, 10):
            # windows t >= 1 only (t = 0 has no label at t-1)
            e = P.demean(x)
            c1 = np.concatenate([[0], np.cumsum(e)]); c2 = np.concatenate([[0], np.cumsum(e * e)])
            S, V = (c1[q:] - c1[:-q])[1:], (c2[q:] - c2[:-q])[1:]
            self.assertAlmostEqual(P.vr_regime(x, lab, (q,))[0, 0], (S ** 2).sum() / V.sum(), places=12)

    def test_thirds_partition_by_window_start(self):
        x = clustered(901, 16)
        lab = P.labels(P.demean(x), "fx")
        q = 10
        e = P.demean(x)
        c1 = np.concatenate([[0], np.cumsum(e)]); c2 = np.concatenate([[0], np.cumsum(e * e)])
        S, V = c1[q:] - c1[:-q], c2[q:] - c2[:-q]
        L = P.window_start_labels(lab, len(x), q)
        t = np.arange(len(S))
        parts = P.vr_regime_parts(x, lab, (q,))
        for k, (a, b) in enumerate(P.P2.third_bounds(len(x))):
            m = (L == 1) & (t >= a) & (t < b)              # a window straddling b belongs to its start's third
            self.assertAlmostEqual(parts[0, k + 1, 0], (S[m] ** 2).sum() / V[m].sum(), places=12)

    def test_null_centre_one(self):
        r = clustered(3000, 17)
        lab = P.labels(P.demean(r), "fx")
        rng = np.random.default_rng(18)
        v = np.array([P.vr_regime(P1.sign_surrogate(r, rng), lab, (5, 20)) for _ in range(400)])
        np.testing.assert_allclose(v.mean(axis=0), 1.0, atol=0.03)


# ---- flags and family statistic (decisions 4, 5) -----------------------------------------------------------------------
def table(n_series, D_all, D_thirds, series=None):
    """v (n_series, 2, 4, 5) all 1.0 except cell (R=0, q idx 0): parts all / thirds set; series values optional."""
    v = np.ones((n_series, 2, 4, 5))
    v[:, 0, 0, 0] = 1.0 + (np.array(series) if series is not None else D_all)
    for k, d in enumerate(D_thirds):
        v[:, 0, k + 1, 0] = 1.0 + d
    return v


class Flags(unittest.TestCase):
    m, s, bar = np.zeros((2, 5)), np.ones((2, 5)), 2.5

    def test_btc_all_thirds_agree_flagged(self):
        _, fl, blk = P.flags(table(1, 3.0, (0.1, 0.2, 0.3)), self.m, self.s, self.bar)
        self.assertEqual(fl, [(0, 0)]); self.assertEqual(blk, [])

    def test_btc_one_third_spike_blocked(self):
        _, fl, blk = P.flags(table(1, 3.0, (5.0, -0.1, -0.1)), self.m, self.s, self.bar)
        self.assertEqual(fl, []); self.assertEqual(blk, [(0, 0, "episode")])

    def test_reversal_two_sided(self):
        _, fl, _ = P.flags(table(1, -3.0, (-0.1, -0.2, 0.1)), self.m, self.s, self.bar)
        self.assertEqual(fl, [(0, 0)])

    def test_fx_one_pair_against_blocked(self):
        _, fl, blk = P.flags(table(3, None, (0.1, 0.1, 0.1), series=(9.0, -0.5, -0.5)), self.m, self.s, self.bar)
        self.assertEqual(fl, []); self.assertEqual(blk, [(0, 0, "pair")])

    def test_fx_pairs_and_thirds_agree_flagged(self):
        _, fl, _ = P.flags(table(3, None, (0.1, 0.1, -0.1), series=(3.0, 3.0, 3.0)), self.m, self.s, self.bar)
        self.assertEqual(fl, [(0, 0)])

    def test_fx_both_rules_fail_named(self):
        _, _, blk = P.flags(table(3, None, (5.0, -0.1, -0.1), series=(9.0, -0.5, -0.5)), self.m, self.s, self.bar)
        self.assertEqual(blk, [(0, 0, "pair+episode")])

    def test_want_filters_wrong_sign(self):
        v = table(1, 3.0, (0.1, 0.2, 0.3))
        self.assertEqual(P.flags(v, self.m, self.s, self.bar, want={0: -1})[1], [])
        self.assertEqual(P.flags(v, self.m, self.s, self.bar, want={0: 1})[1], [(0, 0)])

    def test_below_bar_not_flagged(self):
        self.assertEqual(P.flags(table(1, 2.4, (0.1, 0.2, 0.3)), self.m, self.s, self.bar)[1], [])

    def test_null_stats_bar_975(self):
        rng = np.random.default_rng(19)
        Dn = rng.normal(size=(2000, 2, 4, 5))
        m, s, M, bar = P.null_stats(Dn)
        z = (Dn[:, :, 0, :] - m) / s
        np.testing.assert_allclose(M, np.abs(z).reshape(2000, -1).max(axis=1))
        self.assertEqual(bar, float(np.percentile(M, 97.5)))
        self.assertGreater(bar, float(np.percentile(M, 95)))

    def test_family_D_pools_series(self):
        v = np.ones((3, 2, 4, 5)); v[:, 1, 0, 2] = (1.3, 0.7, 1.6)
        self.assertAlmostEqual(P.family_D(v)[1, 0, 2], 0.2)


# ---- bounds, cancellation, guards --------------------------------------------------------------------------------------
class Guards(unittest.TestCase):
    def test_bound_and_cancel_kappa(self):                  # A2.4: max(H trend-side, L reversal-side)
        rates = {("mom", "H", .2): .95, ("mom", "H", -.2): .85, ("mom", "H", .3): .99, ("mom", "H", -.3): .93,
                 ("mom", "L", .2): .92, ("mom", "L", -.2): .80, ("mom", "L", .3): .99, ("mom", "L", -.3): .91}
        self.assertEqual(P.bound(rates, "mom", "H"), .3)
        self.assertEqual(P.bound(rates, "mom", "L"), .3)
        self.assertEqual(P.bound(rates, "mom", "H", signs=(1,)), .2)
        self.assertEqual(P.bound(rates, "mom", "L", signs=(-1,)), .3)
        self.assertEqual(P.cancel_kappa(rates), .3)
        rates[("mom", "L", -.3)] = .89                     # L reversal side unreached -> not demonstrable
        self.assertIsNone(P.cancel_kappa(rates))

    def test_explosive_rows_never_count(self):             # A2.2
        rates = {("mom", "H", .6): .5, ("mom", "H", -.6): .95, ("mom", "H", 1.0): 1.0, ("mom", "H", -1.0): 1.0,
                 ("mom", "L", 1.2): 1.0, ("mom", "L", -1.2): .95, ("ar1", "H", 1.0): .95, ("ar1", "H", -1.0): .95}
        self.assertIsNone(P.bound(rates, "mom", "H"))                     # both-sign only via +1.0: refused
        self.assertIsNone(P.bound(rates, "mom", "H", signs=(1,)))         # trend side: +1.0 does not count
        self.assertEqual(P.bound(rates, "mom", "H", signs=(-1,)), .6)     # reversal side: stable rows count
        self.assertEqual(P.bound(rates, "mom", "L", signs=(-1,)), 1.2)
        self.assertEqual(P.bound(rates, "ar1", "H"), 1.0)                 # rule is momentum-only
        # cancellation kappa >= 1.0 -> not demonstrable
        rates2 = {("mom", "H", .4): .95, ("mom", "L", -1.0): .95, ("mom", "L", -.4): .5}
        self.assertIsNone(P.cancel_kappa(rates2))

    def test_cancel_pass_rule(self):
        self.assertTrue(P.cancel_pass(0.90, 0.20))
        self.assertFalse(P.cancel_pass(0.895, 0.10))
        self.assertFalse(P.cancel_pass(0.95, 0.205))
        self.assertFalse(P.cancel_pass(0.005, 1.0))                       # the FX record (Amendment 3)

    def test_whole_history_huge_bar_not_flagged(self):
        xs = [clustered(600, s) for s in (20, 21, 22)]
        pre = (np.zeros(6), np.ones(6), None, 1e9)
        self.assertFalse(P.whole_history_flagged("fx", xs, pre))
        self.assertTrue(P.whole_history_flagged("fx", [x * 0 + np.tile([1., 1, -1, -1], 150) for x in xs],
                                                (np.zeros(6), np.ones(6) * 1e-3, None, 1.0)))

    def test_sha_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.csv")
            open(p, "w", newline="\n").write("x\n")      # bytes b"x\n" on Windows too (sha below)
            h = hashlib.sha256(b"x\n").hexdigest()
            P.check_sha([p], [h[:16]])
            with self.assertRaises(SystemExit):
                P.check_sha([p], ["0" * 16])
            with self.assertRaises(SystemExit):
                P.check_sha([p], [h[:8]])                  # prefix too short
            with self.assertRaises(SystemExit):
                P.check_sha([p, p], [h[:16]])              # count mismatch

    def test_files_list_needs_every_role(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.csv"); open(p, "w", newline="\n").write("x\n")
            h = hashlib.sha256(b"x\n").hexdigest()[:16]
            fl = os.path.join(d, "files.txt")
            open(fl, "w").write("".join(f"{r} {p} {h}\n" for r in ("fx_null", "fx_sv", "fx_pc", "btc_null")))
            with self.assertRaises(SystemExit):
                P.read_files_list(fl)
            # the six non-cancel roles suffice (cancel files only when demonstrable, A2.4)
            open(fl, "w").write("".join(f"{r} {p} {h}\n" for r in ("fx_null", "fx_sv", "fx_pc", "btc_null", "btc_sv",
                                                                      "btc_pc")))
            self.assertEqual(set(P.read_files_list(fl)), {"fx_null", "fx_sv", "fx_pc", "btc_null", "btc_sv", "btc_pc"})

    def test_bad_family_and_ext_refused(self):
        self.assertEqual(P.main(["null", "eth", "a", "b", "c", "d"]), 2)
        self.assertEqual(P.main(["pc-ext", "eth", "a", "b", "c", "d", "e"]), 2)
        saved = P.LADDER_EXT
        try:
            P.LADDER_EXT = {"btc": saved["btc"]}           # a family with no registered extension is refused
            with self.assertRaises(SystemExit):
                P.main(["pc-ext", "fx", "a", "b", "c", "d", "e"])
        finally:
            P.LADDER_EXT = saved

    def test_constants_match_criteria(self):
        self.assertEqual(P.QS["fx"], (2, 5, 10, 20, 40))
        self.assertEqual(P.QS["btc"], (12, 30, 60, 120, 240))
        self.assertEqual((P.VOL_N["fx"], P.VOL_N["btc"], P.MED_N["fx"], P.MED_N["btc"]), (20, 120, 252, 2190))
        self.assertEqual((P.N_NULL, P.N_PC, P.BAR_PCT), (2000, 200, 97.5))
        self.assertEqual((P.SEED_NULL, P.SEED_SV, P.SEED_PC, P.SEED_PC_EXT, P.SEED_CANCEL),
                         (20261211, 20261212, 20261213, 20261214, 20261215))
        self.assertEqual(P.LADDER, {"ar1": (0.02, 0.03, 0.05, 0.08, 0.12), "mom": (0.10, 0.20, 0.30, 0.40, 0.60)})
        self.assertEqual(P.LADDER_EXT, {"fx": {"mom": (0.80, 1.00)},                           # Amendment 2 A2.1
                                        "btc": {"ar1": (0.16, 0.20, 0.25, 0.30), "mom": (0.80, 1.00, 1.20)}})
        self.assertEqual(P.EXPLOSIVE, 1.0)


if __name__ == "__main__":
    unittest.main()
