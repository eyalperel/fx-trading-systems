"""CARRY1: per-pair FX carry, volatility-scaled by H (docs/preregistration/CARRY1_FXCarry_Criteria.md).

Step 1: rates and signal. Step 2: positions, returns, costs per pair and arm (Amendment 6).
Labels: (a) source states, (b) measurable, (c) inference.

Rules implemented here (criteria section / amendment item):
  §2, A3.1, A4.2   OECD 3-month interbank monthly (FRED IR3TIB01<cc>M156N), files checked against MANIFEST.md sha256
  §3 L-2           signal for every day of month m = sign(d_{m-2}), d = r_base - r_quote; LAG < 2 refused (look-ahead guard)
  A3.2             d = 0 exactly -> flat (0); a needed month missing / blank -> MissingRate (stop)
  A5.2             EUR/USD and GBP/USD windows end on their last forecast day in 2026-01 (F-a)
  A5.3             US 2020-04 blank carried forward from 2020-03 (G-a), flagged; any other blank stops
  §4 V3, A6.2      w_t = sign_t x min(TARGET / sqrt(252 F_t), CAP) for AH / AE, sign_t for AU; set at the close of t-1
  §5, A6.1-A6.3    net_t = w_t R_t + w_t d_m n_t / 36500 - |w_t| MARKUP n_t / 36500 - |w_t - w_{t-1}| MULT Spread / C_{t-1}
  A2.2             R_t = C_t / C_p - 1, p = the previous day with a close
  A2.3, A6.5       close without a forecast row inside the window: hold w_{t-1}, flagged; forecast row without close: stop
  A6.4             entry spread from w = 0 on the first window day; no exit spread
Month index mi = 12 * year + (month - 1).
"""
import csv
import datetime as dt
import hashlib
import math
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RATES_DIR = os.path.join(ROOT, "data", "rates", "oecd_ir3tib")
FORECASTS_DEV = os.path.join(ROOT, "analysis", "vol1", "results", "VOL1_real_forecasts.csv")
FORECASTS_CONF = os.path.join(ROOT, "analysis", "vol1", "results", "confirm", "VOL1_confirm_forecasts.csv")
OUT_DIR = os.path.join(ROOT, "analysis", "carry1", "results")

LAG = 2                                                     # §3 L-2
TARGET = 0.10                                               # §4 V3, per year per pair
CAP = 4.0                                                   # §4 V3, |w| cap (equity notional)
ANN = 252                                                   # §4 V3, trading days per year in sqrt(252 F)
MARKUP = 0.8556                                             # % per year, Amendment 1 A1.3 (EUR/USD, the largest)
SPREAD_MULT = 2                                             # §5 K1-a verdict multiple (1 reported)
ARMS = ("AH", "AE", "AU")                                   # §4 V2
CC = {"USD": "US", "EUR": "EZ", "JPY": "JP", "AUD": "AU", "GBP": "GB", "CHF": "CH", "CAD": "CA", "NZD": "NZ"}
DEV = ("AUDUSD", "EURUSD", "EURJPY")                         # §4
CONF = ("GBPUSD", "USDJPY", "USDCHF", "USDCAD", "NZDUSD")    # §8 C-a
END_BEFORE = {"EURUSD": 20260201, "GBPUSD": 20260201}       # A5.2 F-a: last forecast day before this ymd
FILL_ALLOWED = {("USD", 2020 * 12 + 3): 2020 * 12 + 2}      # A5.3 G-a: (currency, blank mi) -> source mi (2020-04 <- 2020-03)


class RateError(Exception):
    """A rate file or manifest fails a check (hash, header, month sequence, blank outside FILL_ALLOWED)."""


class MissingRate(Exception):
    """A3.2: a month needed inside a pair's window is missing from a currency's file."""


class LookAheadError(Exception):
    """§3 L-2: a signal month later than m - 2."""


def series_id(cur):
    return "IR3TIB01%sM156N" % CC[cur]


def mi_of(ymd):
    """Month index of a yyyymmdd int or 'yyyy-mm-dd' string."""
    s = str(ymd).replace("-", "")
    return int(s[:4]) * 12 + int(s[4:6]) - 1


def mi_str(mi):
    return "%04d-%02d" % (mi // 12, mi % 12 + 1)


def base_quote(pair):
    return pair[:3], pair[3:]


def read_manifest(folder):
    """{series id: sha256} from MANIFEST.md's table rows."""
    out = {}
    with open(os.path.join(folder, "MANIFEST.md"), encoding="utf-8") as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6 and cells[0].startswith("IR3TIB01"):
                out[cells[0]] = cells[5]
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def load_rates(folder=RATES_DIR, currencies=tuple(CC), fill_allowed=None, check_hash=True):
    """Returns (rates, fills): rates[cur] = {mi: value in % per year}; fills = list of (cur, mi, source mi).
    Guards: manifest hash, header, contiguous months, blank only where fill_allowed lists it (A5.3)."""
    fill_allowed = FILL_ALLOWED if fill_allowed is None else fill_allowed
    manifest = read_manifest(folder) if check_hash else {}
    rates, fills = {}, []
    for cur in currencies:
        sid = series_id(cur)
        path = os.path.join(folder, sid + ".csv")
        if check_hash:
            if sid not in manifest:
                raise RateError("%s not in MANIFEST.md" % sid)
            if sha256(path) != manifest[sid]:
                raise RateError("%s sha256 differs from MANIFEST.md" % sid)
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        if len(rows) < 2 or rows[0][-1].strip() != sid:
            raise RateError("%s: bad header %r" % (sid, rows[0] if rows else None))
        vals, prev = {}, None
        for r in rows[1:]:
            mi = mi_of(r[0])
            if prev is not None and mi != prev + 1:
                raise RateError("%s: month sequence breaks at %s" % (sid, mi_str(mi)))
            prev = mi
            v = r[1].strip()
            if v in ("", "."):
                src = fill_allowed.get((cur, mi))
                if src is None or src not in vals:
                    raise RateError("%s: blank value %s not allowed (A3.2 / A5.3)" % (sid, mi_str(mi)))
                vals[mi] = vals[src]
                fills.append((cur, mi, src))
            else:
                vals[mi] = float(v)
        rates[cur] = vals
    return rates, fills


def differential(rates, pair, mi):
    """d_m = r_base - r_quote (% per year); MissingRate if either is absent (A3.2)."""
    b, q = base_quote(pair)
    if mi not in rates[b] or mi not in rates[q]:
        raise MissingRate("%s: %s missing for %s" % (pair, mi_str(mi), b if mi not in rates[b] else q))
    return rates[b][mi] - rates[q][mi]


def signal(rates, pair, mi, lag=LAG):
    """Direction for every day of month mi: sign(d_{mi - lag}); +1 long base, -1 short, 0 flat (A3.2)."""
    if lag < LAG:
        raise LookAheadError("lag %d < %d (§3 L-2)" % (lag, LAG))
    d = differential(rates, pair, mi - lag)
    return (d > 0) - (d < 0)


def window(pair, path=None):
    """(first t1, last t1) of the pair's VOL1 forecast rows, with A5.2's end applied."""
    path = path or (FORECASTS_DEV if pair in DEV else FORECASTS_CONF)
    first = last = None
    end = END_BEFORE.get(pair)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["market"] != pair:
                continue
            t = int(r["t1"])
            if end is not None and t >= end:
                continue
            first = t if first is None else min(first, t)
            last = t if last is None else max(last, t)
    if first is None:
        raise RateError("%s: no forecast rows in %s" % (pair, path))
    return first, last


def needed_months(first, last, lag=LAG):
    """Accrual months m in the window and signal months m - lag."""
    acc = list(range(mi_of(first), mi_of(last) + 1))
    return acc, [m - lag for m in acc]


def check_coverage(rates, pair, first, last):
    """A3.2: every accrual and signal month present for both currencies; raises MissingRate listing them."""
    acc, sig = needed_months(first, last)
    b, q = base_quote(pair)
    miss = sorted({m for m in set(acc) | set(sig) for c in (b, q) if m not in rates[c]})
    if miss:
        raise MissingRate("%s: %d month(s) missing: %s .. %s" % (pair, len(miss), mi_str(miss[0]), mi_str(miss[-1])))
    return len(acc)


def sign_flips(rates, pair, first, last):
    """Number of changes of the monthly signal over the window's accrual months (P2); 0 -> nonzero counts as a change."""
    acc, _ = needed_months(first, last)
    s = [signal(rates, pair, m) for m in acc]
    return sum(1 for a, b in zip(s, s[1:]) if a != b), s.count(0)


def p17(rates, pair, mi=2020 * 12 + 5):
    """P17: June 2020's signal under G-a (carried) and under G-b (US 2020-04 = mean of 2020-03 and 2020-05)."""
    ga = signal(rates, pair, mi)
    alt = {c: dict(v) for c, v in rates.items()}
    alt["USD"][2020 * 12 + 3] = (rates["USD"][2020 * 12 + 2] + rates["USD"][2020 * 12 + 4]) / 2
    return ga, signal(alt, pair, mi)


class DayError(Exception):
    """A2.3: a forecast row whose day has no close; or day records out of order."""


def _date(ymd):
    ymd = int(ymd)
    return dt.date(ymd // 10000, ymd // 100 % 100, ymd % 100)


def size(F):
    """§4 V3: TARGET / sqrt(ANN F), capped; returns (size, capped?)."""
    if not (F > 0):
        raise DayError("forecast F <= 0 or missing (VOL1 A3.1)")
    x = TARGET / math.sqrt(ANN * F)
    return (CAP, True) if x > CAP else (x, False)


def pair_returns(days, forecasts, first, last, rates, pair, spread, markup=MARKUP, mult=SPREAD_MULT):
    """Net daily returns per arm for one pair (A6.1-A6.5).
    days: [(ymd, close)] oldest first, every day with a close (may start before the window);
    forecasts: {ymd: (F_H, F_B2)}; window [first, last] (inclusive ymd). Returns dict with per-arm lists of
    (ymd, net, w) and counts. Guards: order, forecast row without close (DayError), missing rates (MissingRate)."""
    ymds = [d for d, _ in days]
    if any(b <= a for a, b in zip(ymds, ymds[1:])):
        raise DayError("%s: day records not strictly increasing" % pair)
    have = set(ymds)
    lost = sorted(t for t in forecasts if first <= t <= last and t not in have)
    if lost:
        raise DayError("%s: %d forecast row(s) without a close, first %d (A2.3)" % (pair, len(lost), lost[0]))
    out = {a: [] for a in ARMS}
    w_prev = {a: 0.0 for a in ARMS}
    n = dict(days=0, hold=0, capped_AH=0, capped_AE=0, flips=0)
    prev = None                                     # (ymd, close) of the previous day with a close
    for ymd, c in days:
        if prev is not None and first <= ymd <= last:
            p_ymd, c_p = prev
            R = c / c_p - 1.0
            nd = (_date(ymd) - _date(p_ymd)).days
            mi = mi_of(ymd)
            d = differential(rates, pair, mi)
            sg = signal(rates, pair, mi)
            f = forecasts.get(ymd)
            if f is None and not out["AH"]:
                raise DayError("%s: first window day %d has no forecast row" % (pair, ymd))
            if f is None:
                w = dict(w_prev)
                n["hold"] += 1
            else:
                sH, kH = size(f[0])
                sE, kE = size(f[1])
                n["capped_AH"] += kH
                n["capped_AE"] += kE
                w = {"AH": sg * sH, "AE": sg * sE, "AU": float(sg)}
                if w_prev["AU"] != 0 and w["AU"] != w_prev["AU"]:
                    n["flips"] += 1
            for a in ARMS:
                cost = abs(w[a] - w_prev[a]) * mult * spread / c_p
                net = w[a] * R + w[a] * d * nd / 36500.0 - abs(w[a]) * markup * nd / 36500.0 - cost
                out[a].append((ymd, net, w[a]))
            w_prev = w
            n["days"] += 1
        prev = (ymd, c)
    return {"arms": out, "counts": n}


def rates_report(out_dir=OUT_DIR):
    """Step 1 run: coverage, sign flips (P2), fills, P17 for every CARRY1 pair. Rates only, no returns read."""
    rates, fills = load_rates()
    rep = {"fills": [[c, mi_str(m), mi_str(s)] for c, m, s in fills], "pairs": {}}
    for pair in DEV + CONF:
        first, last = window(pair)
        n = check_coverage(rates, pair, first, last)
        flips, zeros = sign_flips(rates, pair, first, last)
        row = {"first": first, "last": last, "months": n, "sign_flips": flips, "flat_months": zeros}
        if "USD" in base_quote(pair) and first <= 20200601 <= last:
            ga, gb = p17(rates, pair)
            row["p17_june2020_Ga_Gb"] = [ga, gb]
        rep["pairs"][pair] = row
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "CARRY1_rates_report.json")
    with open(path, "w", newline="\n") as f:
        json.dump(rep, f, indent=1, sort_keys=True)
        f.write("\n")
    return rep, path


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "rates":
        rep, path = rates_report()
        print(json.dumps(rep, indent=1, sort_keys=True))
        print("written", path)
    else:
        print("usage: python tools/carry1.py rates")
