"""Tests for tools/vol1_controls.py: run plan, seeds, resume + hash guard, calibration (A7.5-A7.9, Decision 8).
Synthetic inputs only. Stand-ins: T = H's fit (no xgboost needed), block length = fixed 25 (no arch needed); the
models and the bootstrap themselves are tested in test_vol1.py."""
import json
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import vol1 as V  # noqa: E402
import vol1_controls as C  # noqa: E402


def pw25(pooled):
    return 25.0


CFG = dict(fit_T=V.fit_H, forecast_T=V.forecast_H, pw=pw25, draws=200)


def small():
    cal, par = C.toy_inputs(n_fx=1100, n_btc=1100)
    return cal, par


class Plan(unittest.TestCase):
    def test_order_and_stream(self):                          # A7.7: arms in PLAN order, paths in order, one generator
        cal, par = small()
        got = [(ai, arm, d, j) for ai, arm, d, j, _ in C.simulate_all(cal, par, paths=2)]
        self.assertEqual(got, [(0, "null", 0.0, 0), (0, "null", 0.0, 1), (1, "har", 0.0, 0), (1, "har", 0.0, 1),
                               (2, "ladder", 0.1, 0), (2, "ladder", 0.1, 1), (3, "ladder", 0.2, 0),
                               (3, "ladder", 0.2, 1), (4, "ladder", 0.4, 0), (4, "ladder", 0.4, 1),
                               (5, "ladder", 0.8, 0), (5, "ladder", 0.8, 1)])
        rng = np.random.default_rng(V.SIM_SEED)
        ref = [V.simulate_path(rng, cal, par, arm, d) for arm, d in C.PLAN for _ in range(2)]
        for (_, _, _, _, s), r in zip(C.simulate_all(cal, par, paths=2), ref):
            self.assertEqual(C.series_sha(s), C.series_sha(r))

    def test_counts_match_spec(self):                         # A7.6 + A10.1: 6 arm entries x 200 = 1,200 paths
        self.assertEqual(len(C.PLAN) * C.PATHS, 1200)
        self.assertEqual(C.CTRL_DRAWS, 2000)
        self.assertEqual([d for _, d in C.PLAN[2:]], [0.10, 0.20, 0.40, 0.80])

    def test_extension_keeps_first_1000(self):                # A10.1: the new rung is appended on the same generator
        cal, par = small()
        rng = np.random.default_rng(V.SIM_SEED)
        ref = [C.series_sha(V.simulate_path(rng, cal, par, arm, d)) for arm, d in C.PLAN[:5] for _ in range(1)]
        got = [C.series_sha(s) for *_, s in C.simulate_all(cal, par, paths=1)]
        self.assertEqual(got[:5], ref)
        self.assertEqual(len(got), 6)

    def test_boot_seed(self):                                 # A7.7: [20261130, arm, path, comparison]
        self.assertEqual(C.boot_seed(3, 17, "G2"), [20261130, 3, 17, 2])
        self.assertEqual(C.boot_seed(0, 0, "G1"), [20261130, 0, 0, 1])


class Run(unittest.TestCase):
    def setUp(self):
        self.cal, self.par = small()
        self.d = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.d.name, "r.jsonl")
        self.h = dict(test=True)

    def tearDown(self):
        self.d.cleanup()

    def recs(self):
        with open(self.out) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_run_resume_and_needs(self):
        ran, skipped = C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=2)
        self.assertEqual((ran, skipped), (12, 0))
        recs = self.recs()[1:]
        for r in recs:                                        # A7.6 / A7.9: which comparisons each arm runs
            self.assertEqual("G1" in r, r["arm"] in ("null", "har"))
            self.assertEqual("G2" in r, r["arm"] in ("har", "ladder"))
            for g in ("G1", "G2"):
                if g in r:
                    self.assertEqual(r[g]["seed"], C.boot_seed(r["ai"], r["path"], g))
                    self.assertEqual(r[g]["L"], 25)
        self.assertEqual(C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=2), (0, 12))
        self.assertEqual(C.run(self.cal, self.par, self.h, self.out, 3, CFG, paths=2), (0, 12))   # no pool, no line
        lines = open(self.out).read().splitlines()           # drop one finished path -> only it reruns
        with open(self.out, "w", newline="\n") as f:
            f.write("\n".join(lines[:4] + lines[5:]) + "\n")
        self.assertEqual(C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=2), (1, 11))
        s = C.summary(self.out, paths=2)
        self.assertEqual(set(s["ladder"]), {"0.1", "0.2", "0.4", "0.8"})

    def test_same_result_reproducible(self):                  # same inputs -> identical records
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)
        a = sorted(json.dumps(r, sort_keys=True) for r in self.recs()[1:])
        os.remove(self.out)
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)
        self.assertEqual(a, sorted(json.dumps(r, sort_keys=True) for r in self.recs()[1:]))

    def test_hash_guard_fires(self):                          # a tampered sha must stop a resumed run
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)
        lines = open(self.out).read().splitlines()
        r = json.loads(lines[1])
        r["sha"] = "0" * 64
        lines[1] = json.dumps(r)
        with open(self.out, "w", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        with self.assertRaises(ValueError):
            C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)

    def test_header_guard_fires(self):                        # different run settings must not mix into one file
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)
        with self.assertRaises(ValueError):
            C.run(self.cal, self.par, dict(test=False), self.out, 1, CFG, paths=1)

    def test_duplicate_guard_fires(self):
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=1)
        lines = open(self.out).read().splitlines()
        with open(self.out, "w", newline="\n") as f:
            f.write("\n".join(lines + [lines[1]]) + "\n")
        with self.assertRaises(ValueError):
            C.read_done(self.out)

    def test_exception_stops_run(self):                       # A7.9: no path skipped or replaced
        def bad(rows):
            raise RuntimeError("planted")
        with self.assertRaises(RuntimeError):
            C.run(self.cal, self.par, self.h, self.out, 1, dict(CFG, fit_T=bad), paths=1)

    def test_summary_needs_every_path(self):
        C.run(self.cal, self.par, self.h, self.out, 1, CFG, paths=2)
        with self.assertRaises(ValueError):
            C.summary(self.out, paths=3)


class Summary(unittest.TestCase):
    def test_bounds_and_detection(self):                      # §11 bounds; detection bound = smallest Delta >= 90%
        d = tempfile.TemporaryDirectory()
        out = os.path.join(d.name, "s.jsonl")
        n = 10
        recs = [dict(header={})]
        g = lambda passed: dict(passed=passed, empty=0)       # noqa: E731
        for j in range(n):
            recs.append(dict(ai=0, path=j, sha="x", G1=g(j < 1)))
            recs.append(dict(ai=1, path=j, sha="x", G1=g(j < 9), G2=g(j < 2)))
            recs.append(dict(ai=2, path=j, sha="x", G2=g(j < 5)))
            recs.append(dict(ai=3, path=j, sha="x", G2=g(j < 9)))
            recs.append(dict(ai=4, path=j, sha="x", G2=g(j < 3)))
            recs.append(dict(ai=5, path=j, sha="x", G2=g(True)))
        with open(out, "w") as f:
            f.write("\n".join(json.dumps(r) for r in recs) + "\n")
        s = C.summary(out, paths=n)
        self.assertEqual(s["C_G1_null"]["passes"], 1)
        self.assertAlmostEqual(s["C_G1_power"]["rate"], 0.9)
        self.assertTrue(s["C_G1_power"]["ok"])
        self.assertEqual(s["C_G2_null"]["passes"], 2)
        self.assertEqual(s["ladder"], {"0.1": 0.5, "0.2": 0.9, "0.4": 0.3, "0.8": 1.0})
        self.assertEqual(s["detection_bound"], 0.2)
        d.cleanup()


class Calibrate(unittest.TestCase):
    def write(self, d, m, ymd, counts, rv):
        p = os.path.join(d, f"VOL1_RV_{m}.csv")
        with open(p, "w", newline="") as f:
            f.write(",".join(V.COLS) + "\n")
            for y, c, r in zip(ymd, counts, rv):
                f.write(f"{y},1,288,288,{int(c)},{float(r)!r},ok,24.0,0\n")
        return C.sha_file(p)

    def test_values_and_sha_guard(self):
        rng = np.random.default_rng(4)
        with tempfile.TemporaryDirectory() as d:
            exp = {}
            data = {}
            for i, m in enumerate(("AAA", "BBB")):
                n = 1300
                days = np.datetime64("2001-01-01") + i + np.arange(n)
                ymd = np.array([int(x.replace("-", "")) for x in np.datetime_as_string(days, unit="D")])
                counts = np.ones(n, bool)
                counts[7] = False
                rv = np.exp(-11 + 0.5 * rng.standard_normal(n))
                exp[m] = self.write(d, m, ymd, counts, rv)[:16]
                data[m] = V.available(ymd, counts, rv)
            out = os.path.join(d, "cal.json")
            C.calibrate(res=d, out=out, expect=exp)
            p = json.load(open(out))
            R = V.pooled_rows(data)
            fit = V.har_fit(R["x"], R["y"], R["m"])
            for m in data:
                self.assertAlmostEqual(p["mean_rv"][m], float(np.mean(data[m][1])), delta=1e-18)
                sel = (R["m"] == m) & (R["k"] < V.FIRST_K)
                self.assertEqual(int(sel.sum()), V.FIRST_K - V.W_M)   # HAR rows of the first 1,000 available days
                self.assertAlmostEqual(p["c"][m], float(np.median(R["x"][sel, 0])), delta=1e-12)
            np.testing.assert_allclose(p["b"], fit["b"], rtol=1e-12)
            self.assertAlmostEqual(p["s2"], fit["s2"], delta=1e-12)
            bad = dict(exp, AAA="0" * 16)
            with self.assertRaises(ValueError):
                C.calibrate(res=d, out=out, expect=bad)


if __name__ == "__main__":
    unittest.main()
