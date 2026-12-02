"""Tests for tools/zip_list_remote.py (VOL1 Amendment 14, A14.1-A14.3): partial listing, the A14.1 source selection,
and the extract guards (each planted and seen to fire). Archives are built in memory; fetch reads byte ranges of them."""
import csv
import hashlib
import io
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import zip_list_remote as Z  # noqa: E402

YEARS = {"GBPUSD": [2008, 2010, 2020], "USDJPY": [2009, 2011, 2021], "USDCHF": [2002, 2015, 2020],
         "USDCAD": [2003, 2016, 2020], "NZDUSD": [2010, 2022, 2025]}


def content(name):
    return (name * 2000).encode()


def make_archives(drop=None, extra=None):
    """Tiny stand-ins of the 4 packages: majors' files in the right packages, a dev pair, and the duplicate
    USDCHF_2020 / USDCAD_2020 inside history_28 (different bytes) as in the real file lists."""
    files = {a: [] for a in Z.SOURCES}
    for m, ys in YEARS.items():
        for y in ys:
            arc = "history_28.zip" if m == "NZDUSD" else ("history_2002.zip" if y < 2010 else
                                                         "history_2010.zip" if y < 2020 else "history_2020.zip")
            files[arc].append(f"History/{m}_{y}.t6")
    files["history_2010.zip"].append("History/EURUSD_2012.t6")
    files["history_28.zip"] += ["USDCHF_2020.t6", "USDCAD_2020.t6", "EURJPY_2015.t6"]
    if drop:
        files[drop[0]].remove(drop[1])
    if extra:
        files[extra[0]].append(extra[1])
    data = {}
    for arc, names in files.items():
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                z.writestr(n, content(n) + (b"28" if arc == "history_28.zip" else b""))
        data[Z.BASE + arc] = b.getvalue()
    return data


def quiet(*_):
    pass


def opener(data):
    return lambda url: (len(data[url]), lambda a, b: data[url][a:b + 1])


class Listing(unittest.TestCase):
    def test_partial_read(self):
        d = make_archives()
        size, fetch = opener(d)(Z.BASE + "history_2010.zip")
        mem, got = Z.list_members(size, fetch)
        self.assertIn("History/EURUSD_2012.t6", [m[0] for m in mem])
        self.assertLess(got, size)                                # only the end of the archive was read

    def test_short_read_refused(self):
        d = make_archives()[Z.BASE + "history_2010.zip"]
        f = Z.RangeFile(len(d), lambda a, b: d[a:b])               # planted: one byte short per range
        with self.assertRaisesRegex(IOError, "expected"):         # the guard itself (zipfile would mask it in a listing)
            f.read(100)


class Extract(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.dest = self.t.name
        self.man = os.path.join(self.dest, "manifest.csv")

    def tearDown(self):
        self.t.cleanup()

    def test_select_and_extract(self):
        rows = Z.extract(opener(make_archives()), self.dest, self.man, YEARS, log=quiet)
        self.assertEqual(len(rows), 15)
        names = sorted(r["file"] for r in rows)
        self.assertNotIn("EURUSD_2012.t6", names)                 # dev pairs never extracted
        by = {r["file"]: r for r in rows}
        self.assertEqual(by["USDCHF_2020.t6"]["archive"], "history_2020.zip")   # A14.1: main package, not Forex-28
        self.assertEqual(by["USDCAD_2020.t6"]["archive"], "history_2020.zip")
        self.assertEqual(by["NZDUSD_2025.t6"]["archive"], "history_28.zip")
        with open(os.path.join(self.dest, "USDCHF_2020.t6"), "rb") as f:
            b = f.read()
        self.assertEqual(b, content("History/USDCHF_2020.t6"))  # the main-package bytes
        self.assertEqual(by["USDCHF_2020.t6"]["sha256"], hashlib.sha256(b).hexdigest())
        with open(self.man, newline="") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 15)
        self.assertFalse([n for n in os.listdir(self.dest) if n.endswith(".part")])

    def test_missing_year_refused(self):                        # planted: a year file absent -> nothing written
        d = make_archives(drop=("history_2010.zip", "History/GBPUSD_2010.t6"))
        with self.assertRaisesRegex(ValueError, "GBPUSD"):
            Z.extract(opener(d), self.dest, self.man, YEARS, log=quiet)
        self.assertEqual(os.listdir(self.dest), [])

    def test_unexpected_year_refused(self):                     # planted: an extra year (e.g. NZDUSD_2023) -> refused
        d = make_archives(extra=("history_28.zip", "NZDUSD_2023.t6"))
        with self.assertRaisesRegex(ValueError, "NZDUSD"):
            Z.extract(opener(d), self.dest, self.man, YEARS, log=quiet)

    def test_existing_destination_refused(self):                # planted: a file already in the History folder
        with open(os.path.join(self.dest, "GBPUSD_2020.t6"), "wb") as f:
            f.write(b"dev")
        with self.assertRaisesRegex(FileExistsError, "nothing written"):
            Z.extract(opener(make_archives()), self.dest, self.man, YEARS, log=quiet)
        self.assertEqual(sorted(os.listdir(self.dest)), ["GBPUSD_2020.t6"])

    def test_corrupt_member_refused(self):                      # planted: flipped bytes inside a member -> CRC error
        d = make_archives()
        url = Z.BASE + "history_2020.zip"
        raw = bytearray(d[url])
        with zipfile.ZipFile(io.BytesIO(bytes(raw))) as z:
            i = z.getinfo("History/GBPUSD_2020.t6")
        off = i.header_offset + 30 + len(i.filename) + len(i.extra) + 5
        raw[off] ^= 0xFF
        d[url] = bytes(raw)
        with self.assertRaisesRegex(Exception, "CRC|invalid|Error -3"):        # zipfile CRC or zlib stream error
            Z.extract(opener(d), self.dest, self.man, YEARS, log=quiet)
        self.assertFalse(os.path.exists(os.path.join(self.dest, "GBPUSD_2020.t6")))   # never renamed into place
        self.assertFalse(os.path.exists(self.man))


if __name__ == "__main__":
    unittest.main()
