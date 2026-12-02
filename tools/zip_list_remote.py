"""List (and, for VOL1 Stage D, extract selected members of) remote .zip archives without downloading them whole
(VOL1 Amendment 13 A13.3 / handoff item 18; Amendment 14 A14.1-A14.3 / item 19).

A zip keeps its file list (the central directory) at the end of the archive; Python's zipfile reads only that part when it
is given a seekable file. RangeFile turns HTTP Range requests into such a file, so only a few hundred kB per archive are
fetched. The server must support Range (it answers 206); otherwise this refuses rather than downloading the whole file.

Usage (repo root):
  python tools/zip_list_remote.py https://opserver.de/down/history_2002.zip https://opserver.de/down/history_2010.zip \
      https://opserver.de/down/history_2020.zip https://opserver.de/down/history_28.zip > analysis/vol1/VOL1_majors_filelists.txt
Prints, per archive: its size, then every member name with size and date; a final summary lists, for each of the five
majors, which archives hold a file whose name starts with the pair (e.g. GBPUSD_2015.t6).

Extract (A14.3), repo root:
  python tools/zip_list_remote.py extract --dest C:/Zorro/History --manifest analysis/vol1/VOL1_majors_manifest.csv
Source per major is fixed (A14.1): GBP/USD, USD/JPY, USD/CHF, USD/CAD from the main packages (2002, 2010, 2020) only,
NZD/USD from Forex-28 only; the Forex-28 copies of USDCHF_2020 / USDCAD_2020 are not used. Guards, all checked before
any file is written: the selected files are exactly the years of vol1.FX_YEARS per major, once each; no destination file
exists (dev files are never overwritten). Each member is CRC-checked by zipfile while read, written to a temporary name,
then renamed; its sha256 goes into the manifest.
"""
import csv
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

MAJORS = ("GBPUSD", "USDJPY", "USDCHF", "USDCAD", "NZDUSD")   # criteria 12 K-b
BASE = "https://opserver.de/down/"
SOURCES = {"history_2002.zip": ("GBPUSD", "USDJPY", "USDCHF", "USDCAD"),        # A14.1: one feed per market
           "history_2010.zip": ("GBPUSD", "USDJPY", "USDCHF", "USDCAD"),
           "history_2020.zip": ("GBPUSD", "USDJPY", "USDCHF", "USDCAD"),
           "history_28.zip": ("NZDUSD",)}


class RangeFile(io.RawIOBase):
    """Read-only seekable view of a remote file. fetch(start, end) -> bytes for the inclusive range (injected in tests)."""

    def __init__(self, size, fetch):
        self.size, self.fetch, self.pos, self.fetched = size, fetch, 0, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0:
            return 0
        data = self.fetch(self.pos, self.pos + n - 1)
        if len(data) != n:
            raise IOError(f"range {self.pos}-{self.pos + n - 1}: got {len(data)} bytes, expected {n}")
        b[:n] = data
        self.pos += n
        self.fetched += n
        return n


def http_size(url):
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        return int(r.headers["Content-Length"])


def http_fetch(url):
    def fetch(start, end):
        req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{end}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            if r.status != 206:                                  # guard: never fall back to a full download
                raise IOError(f"{url}: server answered {r.status} to a Range request (no partial reads)")
            return r.read()
    return fetch


def list_members(size, fetch):
    """-> ([(name, size, date)], bytes fetched)."""
    f = RangeFile(size, fetch)
    with zipfile.ZipFile(io.BufferedReader(f, buffer_size=1 << 16)) as z:
        out = [(i.filename, i.file_size, "%04d-%02d-%02d" % i.date_time[:3]) for i in z.infolist()]
    return out, f.fetched


def majors_summary(listings):
    """{major: [archive names holding a member whose base name starts with the pair]}"""
    res = {}
    for m in MAJORS:
        res[m] = [a for a, mem in listings.items() if any(n.split("/")[-1].upper().startswith(m) for n, _, _ in mem)]
    return res


def main(urls):
    listings = {}
    for u in urls:
        size = http_size(u)
        mem, got = list_members(size, http_fetch(u))
        name = u.rsplit("/", 1)[-1]
        listings[name] = mem
        print(f"== {name}: {size:,} bytes, {len(mem)} files (fetched {got:,} bytes)")
        for n, s, d in mem:
            print(f"   {n}\t{s}\t{d}")
    print("== majors (criteria 12 K-b): archives holding files")
    present = 0
    for m, arcs in majors_summary(listings).items():
        print(f"   {m}: {', '.join(arcs) if arcs else 'NONE'}")
        present += bool(arcs)
    print(f"== {present} of 5 majors present (A13.3: >= 4 needed, else K-b by amendment)")


# ---- extract (A14.1-A14.3) -------------------------------------------------------------------------------------------
def http_open(url):
    return http_size(url), http_fetch(url)


def select(listings, years):
    """A14.1: {archive: [member names]} to extract. listings: {archive: [(name, size, date)]}; years: {major: years}.
    Guard: every major gets exactly its listed years, each once, from its allowed archives; otherwise ValueError."""
    sel, got = {}, {m: [] for m in years}
    for arc, majors in SOURCES.items():
        for n, _, _ in listings.get(arc, []):
            b = n.split("/")[-1]
            for m in majors:
                if b.upper().startswith(m + "_") and b.lower().endswith(".t6"):
                    sel.setdefault(arc, []).append(n)
                    got[m].append(int(b[len(m) + 1:-3]))
    for m, ys in years.items():
        if sorted(got[m]) != sorted(ys):
            raise ValueError(f"A14.1: {m} years {sorted(got[m])} != expected {sorted(ys)}")
    return sel


def extract(urls_open, dest, manifest, years, base=BASE, log=print):
    """Lists the 4 archives, selects (A14.1), refuses if any destination exists, then extracts with CRC check and sha256.
    urls_open(url) -> (size, fetch). Returns the manifest rows."""
    listings, files = {}, {}
    for arc in SOURCES:
        size, fetch = urls_open(base + arc)
        listings[arc], _ = list_members(size, fetch)
        files[arc] = (size, fetch)
    sel = select(listings, years)
    targets = [os.path.join(dest, n.split("/")[-1]) for arc in sel for n in sel[arc]]
    clash = [t for t in targets if os.path.exists(t) or os.path.exists(t + ".part")]
    if clash:
        raise FileExistsError(f"A14.3: {len(clash)} destination file(s) exist, e.g. {clash[0]}; nothing written")
    rows = []
    for arc, names in sel.items():
        size, fetch = files[arc]
        with zipfile.ZipFile(io.BufferedReader(RangeFile(size, fetch), buffer_size=1 << 23)) as z:
            for n in names:
                t = os.path.join(dest, n.split("/")[-1])
                h, nb = hashlib.sha256(), 0
                with z.open(n) as src, open(t + ".part", "wb") as out:     # zipfile checks the CRC at end of member
                    while True:
                        chunk = src.read(1 << 22)
                        if not chunk:
                            break
                        h.update(chunk)
                        out.write(chunk)
                        nb += len(chunk)
                os.replace(t + ".part", t)
                info = z.getinfo(n)
                rows.append(dict(file=os.path.basename(t), archive=arc, member=n, bytes=nb,
                                 zip_date="%04d-%02d-%02d" % info.date_time[:3], sha256=h.hexdigest()))
                log(f"   {arc} {n} {nb:,} {rows[-1]['sha256'][:16]}")
    with open(manifest, "w", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["file"]))
    return rows


if __name__ == "__main__":
    if sys.argv[1:2] == ["extract"]:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--dest", required=True)
        ap.add_argument("--manifest", required=True)
        a = ap.parse_args()
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import vol1
        rows = extract(http_open, a.dest, a.manifest, {m: list(vol1.FX_YEARS[m]) for m in MAJORS})
        print(f"== extracted {len(rows)} files, {sum(r['bytes'] for r in rows):,} bytes; manifest {a.manifest}")
    else:
        main(sys.argv[1:])
