"""Tests for VOL1 Amendment 15 (A15.1): conflicting repeated M1 records. r1_data.load_m1 still raises by default; with
conflicts= it lists them; vol1.check_conflicts accepts a conflict only if every day's counts and RV stay bitwise identical
with the other record substituted. Synthetic records only; each planted case is seen to pass or fire."""
import datetime as dt
import os
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r1_data as D  # noqa: E402
import vol1 as V  # noqa: E402


def day_m1(seed=3):
    """One full FX day (Tue 2021-03-02 17:01 .. Wed 17:00 New York), one record per minute, random-walk price."""
    start = dt.datetime(2021, 3, 2, 17, 1, tzinfo=D.NY)
    n = 1440
    rng = np.random.default_rng(seed)
    p = 1.2 * np.exp(np.cumsum(rng.normal(0, 2e-4, n)))
    a = np.zeros(n, dtype=D.REC_DT)
    for i in range(n):
        a["t"][i] = D.dt_to_ole((start + dt.timedelta(minutes=i)).astimezone(D.UTC))
    a["o"] = a["c"] = p
    a["h"], a["l"] = p * 1.0001, p * 0.9999
    return a


def conflict(a, i, **fields):
    c = dict(t=float(a["t"][i]), pos=i, o=float(a["o"][i]), h=float(a["h"][i]), l=float(a["l"][i]), c=float(a["c"][i]))
    c.update(fields)
    return c


def minute_index(a, hh, mm):
    want = D.dt_to_ole(dt.datetime(2021, 3, 2, hh, mm, tzinfo=D.NY).astimezone(D.UTC))
    return int(np.argmin(np.abs(a["t"] - want)))


class CheckConflicts(unittest.TestCase):
    def setUp(self):
        self.a = day_m1()
        self.rows = V.daily_rv(V.fx_intervals(self.a))
        self.assertTrue(any(r["counts"] for r in self.rows))

    def test_none(self):
        self.assertEqual(V.check_conflicts(self.a, [], self.rows), [])

    def test_open_only_passes(self):                           # (b) RV reads closes only
        i = minute_index(self.a, 18, 3)
        out = V.check_conflicts(self.a, [conflict(self.a, i, o=float(self.a["o"][i]) * 1.01)], self.rows)
        self.assertEqual(len(out), 1)

    def test_close_inside_interval_passes(self):               # 18:03 is not the last record of (18:00, 18:05]
        i = minute_index(self.a, 18, 3)
        c = float(self.a["c"][i])
        V.check_conflicts(self.a, [conflict(self.a, i, c=c * 1.00005, h=c * 1.0002)], self.rows)

    def test_close_at_interval_end_fires(self):                # planted: 18:05 closes (18:00, 18:05] -> RV changes
        i = minute_index(self.a, 18, 5)
        c = float(self.a["c"][i])
        with self.assertRaisesRegex(ValueError, "A15.1"):
            V.check_conflicts(self.a, [conflict(self.a, i, c=c * 1.00005, h=c * 1.0002)], self.rows)

    def test_close_clipped_like_load_m1(self):                 # a repeat close outside its own range is clipped first
        i = minute_index(self.a, 18, 5)
        c = float(self.a["c"][i])
        k = conflict(self.a, i, c=c * 1.5, h=c)                # high = the kept close: clips back to it -> no change
        V.check_conflicts(self.a, [k], self.rows)              # passes only because the close is clipped (A15.1)


class LoadM1Conflicts(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        a = day_m1()[:20]
        rep_same = a[[5, 6]].copy()                            # identical repeats (download overlap): dropped silently
        rep_diff = a[[9]].copy()
        rep_diff["o"] += 0.001                                 # a conflicting repeat of minute 9
        rec = np.concatenate([a[:10], rep_same, rep_diff, a[10:]])
        rec[::-1].tofile(os.path.join(self.t.name, "TSTXXX_2021.t6"))   # .t6 files are newest first

    def tearDown(self):
        self.t.cleanup()

    def test_default_still_raises(self):                       # every other tool keeps the strict check
        with self.assertRaisesRegex(ValueError, "repeated records differ"):
            D.load_m1(self.t.name, stem="TSTXXX", years=[2021])

    def test_conflicts_listed(self):
        conf = []
        kept = D.load_m1(self.t.name, stem="TSTXXX", years=[2021], conflicts=conf)
        self.assertEqual(len(kept), 20)
        self.assertEqual(len(conf), 1)                          # identical repeats are not conflicts
        self.assertEqual(kept["t"][conf[0]["pos"]], conf[0]["t"])
        self.assertAlmostEqual(conf[0]["o"] - float(kept["o"][conf[0]["pos"]]), 0.001, delta=1e-6)


if __name__ == "__main__":
    unittest.main()
