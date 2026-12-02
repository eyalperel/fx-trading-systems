"""r1_data New York offset table (fix found by VOL1 data run 1, 2026-12-01): range from 1999, guard outside it."""
import datetime as dt
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r1_data as D  # noqa: E402


def ole_utc(*a):
    return D.dt_to_ole(dt.datetime(*a, tzinfo=D.UTC))


class NYOffsets(unittest.TestCase):
    def test_summer_2002_is_edt(self):
        # 2002-07-01 21:30 UTC = 17:30 EDT (UTC-4): local fraction 17.5 h; with the old table it read 16:30 (UTC-5)
        loc = D.ny_local(np.array([ole_utc(2002, 7, 1, 21, 30)]))[0]
        self.assertAlmostEqual((loc % 1) * 24, 17.5, delta=1e-6)

    def test_winter_2002_is_est(self):
        loc = D.ny_local(np.array([ole_utc(2002, 1, 15, 22, 0)]))[0]
        self.assertAlmostEqual((loc % 1) * 24, 17.0, delta=1e-6)

    def test_classify_2002_17h_edge(self):
        # 2002-07-01 (Monday) 17:00:00 EDT closes Monday's bar (edge "same"); 17:01 belongs to Tuesday's
        t = np.array([ole_utc(2002, 7, 1, 21, 0), ole_utc(2002, 7, 1, 21, 1)])
        bday, _, _ = D.classify(t, edge="same")
        d0 = (dt.date(2002, 7, 1) - dt.date(1899, 12, 30)).days
        self.assertEqual(list(bday), [d0, d0 + 1])

    def test_outside_table_raises(self):
        for bad in (ole_utc(1998, 12, 31, 23, 0), ole_utc(2028, 1, 1, 0, 0)):
            with self.assertRaises(ValueError):
                D.ny_local(np.array([bad]))

    def test_2003_on_unchanged(self):
        # (b) by construction the table from 2003 holds the same instants as before; spot-check both offsets
        self.assertAlmostEqual((D.ny_local(np.array([ole_utc(2010, 7, 1, 21, 0)]))[0] % 1) * 24, 17.0, delta=1e-6)
        self.assertAlmostEqual((D.ny_local(np.array([ole_utc(2010, 1, 4, 22, 0)]))[0] % 1) * 24, 17.0, delta=1e-6)


if __name__ == "__main__":
    unittest.main()
