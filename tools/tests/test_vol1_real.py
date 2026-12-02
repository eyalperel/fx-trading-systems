"""Tests for tools/vol1_real.py: A12.1 order (T only after a G1 pass), A12.2 guards (each planted and seen to fire),
outputs. Synthetic inputs only (toy calendars + toy parameters of vol1_controls, simulated paths). Stand-ins: T = H's fit
(no xgboost), block length = fixed 25 (no arch); the models and the bootstrap themselves are tested in test_vol1.py."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vol1 as V  # noqa: E402
import vol1_controls as C  # noqa: E402
import vol1_real as R  # noqa: E402


def pw25(pooled):
    return 25.0


def toy_series(arm, seed):
    cal, par = C.toy_inputs(n_fx=1300, n_btc=1300)
    return V.simulate_path(np.random.default_rng(seed), cal, par, arm)


def spy_cfg(calls):
    def fit_T(rows):
        calls.append(len(rows["y"]))
        return V.fit_H(rows)
    return dict(fit_T=fit_T, forecast_T=V.forecast_H, pw=pw25, draws=500)


def quiet(*_):
    pass


class Order(unittest.TestCase):                                   # A12.1
    def test_g1_fail_never_fits_T(self):
        calls = []
        res, al = R.real_run(toy_series("null", 1), spy_cfg(calls), log=quiet)
        self.assertFalse(res["G1"]["passed"])                    # EWMA truth (A9.1): H loses to B2
        self.assertEqual(calls, [])                              # T never fitted
        self.assertIsInstance(res["G2"], str)
        self.assertIsInstance(res["T_fits"], str)
        self.assertEqual(list(next(iter(al.values()))["F"]), ["B1", "B2", "H"])
        self.assertNotIn("T", res["mean_ratio"]["pooled"])

    def test_g1_pass_fits_T_and_matches_gates(self):
        calls = []
        s = toy_series("har", 1)
        res, al = R.real_run(s, spy_cfg(calls), log=quiet)
        self.assertTrue(res["G1"]["passed"])
        self.assertEqual(len(calls), len(res["T_fits"]))         # one T fit per forecast year
        self.assertGreater(len(calls), 0)
        g = V.gates(al, pw=pw25, draws=500)                      # same sequence by the step-3 function, full al
        for k in ("G1", "G2"):
            for f in ("D", "p", "L", "passed", "agree"):
                self.assertEqual(res[k][f], g[k][f], (k, f))
        self.assertEqual(res["bench"], g["bench"])
        self.assertEqual(res["G2"]["D"], 0.0)                    # stand-in T = H

    def test_g1_unchanged_by_T(self):                            # G1 is computed before T exists; T leaves it alone
        s = toy_series("har", 2)
        res, _ = R.real_run(s, spy_cfg([]), log=quiet)
        R_H, _ = V.expanding(s, V.fit_H, V.forecast_H)
        al = V.align(s, {"H": R_H})
        g1 = V.bootstrap_p(al, "H", V.better_benchmark(al)[0], draws=500, pw=pw25)
        self.assertEqual((res["G1"]["p"], res["G1"]["D"]), (g1["p"], g1["D"]))

    def test_dstar_summary_replaces_array(self):
        res, _ = R.real_run(toy_series("null", 2), spy_cfg([]), log=quiet)
        self.assertNotIn("Dstar", res["G1"])
        self.assertEqual(len(res["G1"]["Dstar_q"]), len(R.QUANTILES))


class Outputs(unittest.TestCase):
    def test_csv_and_json(self):
        res, al = R.real_run(toy_series("har", 1), spy_cfg([]), log=quiet)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.csv")
            R.write_forecasts(al, p)
            with open(p, newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), sum(len(a["k"]) for a in al.values()))
            self.assertEqual(list(rows[0])[:3], ["market", "t1", "rv"])
            for m, a in al.items():                              # round-trip exact
                got = np.array([float(r["F_T"]) for r in rows if r["market"] == m])
                self.assertTrue(np.array_equal(got, a["F"]["T"]))
                q = np.array([float(r["Q_H"]) for r in rows if r["market"] == m])
                self.assertTrue(np.array_equal(q, a["Q"]["H"]))
            txt = json.dumps(R._js(res))                         # serialisable (numpy types converted)
            self.assertIn('"G2"', txt)


class Guards(unittest.TestCase):                                  # A12.2: each planted, each seen to fire
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.dir = self.d.name

    def tearDown(self):
        self.d.cleanup()

    def g(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *a],
                              cwd=self.dir, capture_output=True, text=True, check=True)

    def write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", newline="\n") as f:
            f.write(text)
        return p

    def test_guard1_csv_hash(self):
        p = self.write("VOL1_RV_EURUSD.csv", "ymd,counts,rv\n20200101,1,1e-5\n20200102,1,2e-5\n")
        sha = C.sha_file(p)
        s, shas = R.load_dev(self.dir, {"EURUSD": sha[:16]})    # right prefix -> loads
        self.assertEqual(len(s["EURUSD"][0]), 2)
        with self.assertRaisesRegex(ValueError, "guard 1"):     # planted: wrong prefix
            R.load_dev(self.dir, {"EURUSD": "0" * 16})

    def test_guard2_record_committed(self):
        self.g("init", "-q")
        p = self.write("rec.md", "predictions\n")
        with self.assertRaisesRegex(PermissionError, "not tracked"):        # planted: untracked
            R.check_committed(p)
        self.g("add", "rec.md")
        with self.assertRaisesRegex(PermissionError, "not tracked|uncommitted"):   # staged, never committed
            R.check_committed(p)
        self.g("commit", "-q", "-m", "r")
        sha, head = R.check_committed(p)                          # committed -> passes
        self.assertEqual(sha, C.sha_file(p))
        self.assertEqual(len(head), 40)
        self.write("rec.md", "predictions edited\n")
        with self.assertRaisesRegex(PermissionError, "uncommitted"):          # planted: modified after commit
            R.check_committed(p)
        with self.assertRaises(FileNotFoundError):
            R.check_committed(os.path.join(self.dir, "missing.md"))

    def test_guard3_no_second_run(self):
        p = os.path.join(self.dir, "out.json")
        R.check_fresh(p)                                          # absent -> passes
        self.write("out.json", "{}")
        with self.assertRaisesRegex(FileExistsError, "guard 3"):  # planted: output exists
            R.check_fresh(p)

    def test_main_refuses_before_any_read(self):              # guard 3 fires first, before records or CSVs are touched
        old = R.OUT_JSON
        R.OUT_JSON = self.write("exists.json", "{}")
        try:
            with self.assertRaisesRegex(FileExistsError, "guard 3"):
                R.main(["run", "--record", os.path.join(self.dir, "nope.md")])
        finally:
            R.OUT_JSON = old

    def test_real_settings(self):                              # §10 / A3.6 in the real configuration
        cfg = R.real_cfg()
        self.assertEqual(cfg["draws"], 10_000)
        self.assertIsNone(cfg["pw"])
        self.assertIs(cfg["fit_T"], V.fit_T)
        self.assertEqual(V.BOOT_SEED, 20261130)


if __name__ == "__main__":
    unittest.main()
