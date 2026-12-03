"""CARRY1: per-pair FX carry, volatility-scaled by H (docs/preregistration/CARRY1_FXCarry_Criteria.md).

Step 1: rates and signal. Step 2: positions, returns, costs per pair and arm (Amendment 6).
Step 3: gates G1 / G2 (§6) on VOL1's circular block bootstrap (tools/vol1.py: block_length, _circ_window; A3.3-A3.6).
Step 4: controls (§7, Amendment 7): simulated spot paths through the same pair_returns / g1 / g2 code.
Step 5: the one real dev read (Amendment 10): closes from M1 by VOL1's day construction, guards, G1 (G2 if G1 passes).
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
  §6 G1            D = equal-weight mean over pairs of each pair's mean daily net (VOL1 compare pattern); index = union of
                   dates; L from Politis-White on the pooled daily series; p = share of draws with D* - D >= D, empty
                   draws count against; pass iff p < 0.05 and per-pair mean > 0 on >= AGREE[n] pairs
  §6 G2            D = mean over pairs of annualised Sharpe(AH) - Sharpe(AE) (ddof 1); paired: the same block starts for
                   both arms; L from the pooled daily AH - AE series; same p and agreement rule
Month index mi = 12 * year + (month - 1).
"""
import csv
import datetime as dt
import hashlib
import math
import json
import os
import sys

import numpy as np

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


AGREE = {3: 2, 5: 3}                                         # §6 G-b (dev), §8 (confirmation)
BOOT_DRAWS = 10_000                                          # §6 (VOL1 §10)
BOOT_SEED = 20261130                                         # §6 (VOL1 A3.6): fresh default_rng per comparison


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


def _vol1():
    import vol1                                              # step 3 only (imports r1_data)
    return vol1


def pool(series):
    """series {pair: (dates, values)} -> (union dates, {pair: (values on index, presence)}, pooled daily mean)."""
    dates = np.unique(np.concatenate([np.asarray(d) for d, _ in series.values()]))
    parts = {}
    for m, (d, v) in series.items():
        d = np.asarray(d)
        if len(np.unique(d)) != len(d):
            raise ValueError("%s: repeated dates" % m)
        pos = np.searchsorted(dates, d)
        x, has = np.zeros(len(dates)), np.zeros(len(dates), dtype=np.int64)
        x[pos], has[pos] = np.asarray(v, dtype=float), 1
        parts[m] = (x, has)
    tot = sum(p[0] for p in parts.values())
    cnt = sum(p[1] for p in parts.values())
    return dates, parts, tot / cnt


def boot_moments(x, has, starts, L):
    """Per draw: (sum x, sum x^2, count) over the resampled positions (blocks of L, last block r = N - (nb - 1) L)."""
    cw = _vol1()._circ_window
    N, nb = len(x), starts.shape[1]
    r = N - (nb - 1) * L
    if not (L <= N and 0 < r <= L):
        raise ValueError("N = %d, L = %d, %d blocks: no valid circular resample" % (N, L, nb))
    out = []
    for y in (x, x * x, has):
        out.append(cw(y, L)[starts[:, :-1]].sum(axis=1) + cw(y, r)[starts[:, -1]])
    return out


def sharpe(x):
    """Annualised Sharpe ratio, sd with ddof 1."""
    x = np.asarray(x, dtype=float)
    return float(np.mean(x) / np.std(x, ddof=1) * math.sqrt(ANN))


def _starts(N, L, draws, seed, starts):
    if starts is None:
        starts = np.random.default_rng(seed).integers(0, N, size=(draws, int(math.ceil(N / L))))
    return np.asarray(starts)


def _decide(p, stat):
    n = len(stat)
    if n not in AGREE:
        raise ValueError("%d pairs: agreement rule stated for %s only" % (n, sorted(AGREE)))
    agree = int(sum(v > 0 for v in stat.values()))
    alpha = _vol1().ALPHA
    return dict(passed=bool(p < alpha and agree >= AGREE[n]), p=float(p), agree=agree, need=AGREE[n], pairs=n)


def g1(series, draws=BOOT_DRAWS, seed=BOOT_SEED, pw=None, starts=None):
    """§6 G1 on {pair: (dates, net)} (arm AH)."""
    mean = {m: float(np.mean(v)) for m, (_, v) in series.items()}
    D = float(np.mean(list(mean.values())))
    dates, parts, pooled = pool(series)
    L, b = _vol1().block_length(pooled, pw)
    st = _starts(len(dates), L, draws, seed, starts)
    ms, empty = [], np.zeros(len(st), dtype=bool)
    for m in sorted(parts):
        s1, _, c = boot_moments(parts[m][0], parts[m][1], st, L)
        empty |= c == 0
        with np.errstate(invalid="ignore", divide="ignore"):
            ms.append(np.where(c > 0, s1 / np.maximum(c, 1), np.nan))
    with np.errstate(invalid="ignore"):
        Dstar = np.mean(np.column_stack(ms), axis=1)
        hit = empty | (Dstar - D >= D)
    p = float(hit.sum()) / len(st)
    return dict(_decide(p, mean), D=D, mean=mean, L=L, b_circular=b, N=len(dates), draws=len(st),
                empty=int(empty.sum()), seed=seed, Dstar=Dstar)


def g2(series_a, series_e, draws=BOOT_DRAWS, seed=BOOT_SEED, pw=None, starts=None):
    """§6 G2: paired Sharpe difference AH - AE; both arms must cover the same dates per pair."""
    if sorted(series_a) != sorted(series_e):
        raise ValueError("G2: arms cover different pairs")
    for m in series_a:
        if not np.array_equal(np.asarray(series_a[m][0]), np.asarray(series_e[m][0])):
            raise ValueError("G2: %s arms cover different dates (pairing broken)" % m)
    diff = {m: sharpe(series_a[m][1]) - sharpe(series_e[m][1]) for m in series_a}
    D = float(np.mean(list(diff.values())))
    dd = {m: (series_a[m][0], np.asarray(series_a[m][1]) - np.asarray(series_e[m][1])) for m in series_a}
    dates, _, pooled = pool(dd)
    L, b = _vol1().block_length(pooled, pw)
    st = _starts(len(dates), L, draws, seed, starts)
    _, pa, _ = pool(series_a)
    _, pe, _ = pool(series_e)
    cols, empty = [], np.zeros(len(st), dtype=bool)
    for m in sorted(pa):
        sr = []
        for parts in (pa, pe):
            s1, s2, c = boot_moments(parts[m][0], parts[m][1], st, L)       # same starts: paired
            empty |= c < 2
            with np.errstate(invalid="ignore", divide="ignore"):
                cc = np.maximum(c, 2)
                var = (s2 - s1 * s1 / cc) / (cc - 1)
                sr.append(np.where(c >= 2, (s1 / cc) / np.sqrt(var) * math.sqrt(ANN), np.nan))
        cols.append(sr[0] - sr[1])
    with np.errstate(invalid="ignore"):
        Dstar = np.mean(np.column_stack(cols), axis=1)
        hit = empty | (Dstar - D >= D)
    p = float(hit.sum()) / len(st)
    return dict(_decide(p, diff), D=D, diff=diff, L=L, b_circular=b, N=len(dates), draws=len(st),
                empty=int(empty.sum()), seed=seed, Dstar=Dstar)


# ---- step 4: controls (§7, Amendment 7) --------------------------------------------------------------------------------
ASSETS = os.path.join(ROOT, "config", "assets", "AssetsNNFX_FX.csv")
CTRL_PATHS = 200                                             # §7
CTRL_DRAWS = 2000                                            # A7.7 (compute concession, labelled)
PATH_SEED = 20261203                                         # A7.7
RUNGS = (0.2, 0.4, 0.6, 0.8, 1.0)                            # §7 ladder; control ids 1..5
CTRL_ID = {"null": 0, "G2null": 6, "G2real": 7}              # A7.7
NULL_MAX = 0.10                                              # §7: a null control passes on <= 10% of paths
DETECT = 0.80                                                # §7: bound = smallest rung with >= 80% passes
STOP_BOUND = 0.8                                             # §7 P-a: bound >= 0.8 -> no real read


def asset_row(pair, path=ASSETS):
    name = pair[:3] + "/" + pair[3:]
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["Name"] == name:
                return float(r["Price"]), float(r["Spread"])
    raise RateError("%s not in %s" % (name, path))


def ctrl_inputs(rates, pairs=DEV, path=None):
    """Per pair: window forecast rows (t1, rv, F_H, F_B2), daily d and sign, calendar days n (A7.6), Price, Spread."""
    out = {}
    for pair in pairs:
        first, last = window(pair, path)
        rows = []
        with open(path or FORECASTS_DEV, newline="") as f:
            for r in csv.DictReader(f):
                if r["market"] == pair and first <= int(r["t1"]) <= last:
                    rows.append((int(r["t1"]), float(r["rv"]), float(r["F_H"]), float(r["F_B2"])))
        rows.sort()
        t = np.array([x[0] for x in rows])
        d = np.array([differential(rates, pair, mi_of(x)) for x in t])
        sg = np.array([signal(rates, pair, mi_of(x)) for x in t], dtype=float)
        dates = [_date(x) for x in t]
        n = np.array([1] + [(b - a).days for a, b in zip(dates, dates[1:])], dtype=float)
        price, spread = asset_row(pair)
        out[pair] = dict(t=t, rv=np.array([x[1] for x in rows]), FH=np.array([x[2] for x in rows]),
                         FE=np.array([x[3] for x in rows]), d=d, sg=sg, n=n, price=price, spread=spread,
                         first=first, last=last)
    return out


def premium_c(inp, S, V):
    """A7.3: c = S sqrt(mean(w_H^2 V)) / (sqrt(252) mean(|w_H|)), w_H the capped AH size."""
    w = np.array([size(f)[0] for f in inp["FH"]])
    return S * math.sqrt(np.mean(w * w * V)) / (math.sqrt(ANN) * np.mean(w))


def sim_pair(inp, rates, pair, rng, S, truth):
    """One simulated path for one pair -> (pair_returns output, gross AH series). truth: 'rv' or 'FE' (A7.1, A7.4)."""
    V = inp["rv"] if truth == "rv" else inp["FE"]
    c = premium_c(inp, S, V) if S else 0.0
    mu = -inp["d"] * inp["n"] / 36500.0 + inp["sg"] * c                         # A7.2 + A7.3
    r = mu + np.sqrt(V) * rng.standard_normal(len(V))
    C_ = inp["price"] * np.cumprod(1.0 + r)                                     # A7.5
    t0 = _date(inp["t"][0]) - dt.timedelta(days=1)
    days = [(int(t0.strftime("%Y%m%d")), inp["price"])] + list(zip(inp["t"].tolist(), C_.tolist()))
    fc = {int(t): (fh, fe) for t, fh, fe in zip(inp["t"], inp["FH"], inp["FE"])}
    net = pair_returns(days, fc, inp["first"], inp["last"], rates, pair, inp["spread"])
    gross = pair_returns(days, fc, inp["first"], inp["last"], rates, pair, 0.0, markup=0.0)
    return net, np.array([x[1] for x in gross["arms"]["AH"]])


def run_path(inputs, rates, control, k, S, truth, pw=None, draws=CTRL_DRAWS):
    """One control path over the dev pairs: G1 (and G2 for the G2 controls) on the simulated nets."""
    cid = CTRL_ID.get(control, None)
    cid = cid if cid is not None else 1 + RUNGS.index(S)
    seed = PATH_SEED + 100000 * cid + k
    rng = np.random.default_rng(seed)
    sa, se, gsr = {}, {}, {}
    for pair in sorted(inputs):
        net, gross = sim_pair(inputs[pair], rates, pair, rng, S, truth)
        t = np.array([x[0] for x in net["arms"]["AH"]])
        sa[pair] = (t, np.array([x[1] for x in net["arms"]["AH"]]))
        se[pair] = (t, np.array([x[1] for x in net["arms"]["AE"]]))
        gsr[pair] = sharpe(gross)
    r1 = g1(sa, draws=draws, seed=seed + 50000, pw=pw)
    row = dict(control=control, S=S, path=k, seed=seed, G1=r1["passed"], G1_p=r1["p"], G1_D=r1["D"], G1_L=r1["L"],
               gross_sharpe_AH=gsr)
    if control in ("G2null", "G2real"):
        r2 = g2(sa, se, draws=draws, seed=seed + 50000, pw=pw)
        row.update(G2=r2["passed"], G2_p=r2["p"], G2_D=r2["D"], G2_L=r2["L"])
    return row


def control_plan(bound=None):
    """Run order (§7 + P-a): C-G1-null and the ladder; the G2 controls only once a bound < STOP_BOUND is known."""
    plan = [("null", 0.0, "rv")] + [("ladder", S, "rv") for S in RUNGS]
    if bound is not None and bound < STOP_BOUND:
        plan += [("G2null", bound, "FE"), ("G2real", bound, "rv")]
    return plan


def summarize(rows, paths=CTRL_PATHS):
    """§7 verdicts from path rows: null rates, ladder detection, bound, G2 rates, P-a decision, P18 calibration."""
    by = {}
    for r in rows:
        by.setdefault((r["control"], r["S"]), []).append(r)
    out = {"counts": {"%s %.1f" % k: len(v) for k, v in by.items()}}
    nul = by.get(("null", 0.0), [])
    out["G1_null_rate"] = sum(r["G1"] for r in nul) / len(nul) if nul else None
    lad = {S: by.get(("ladder", S), []) for S in RUNGS}
    out["ladder"] = {str(S): (sum(r["G1"] for r in v) / len(v) if v else None) for S, v in lad.items()}
    out["P18_mean_gross_sharpe"] = {str(S): (float(np.mean([np.mean(list(r["gross_sharpe_AH"].values())) for r in v]))
                                           if v else None) for S, v in lad.items()}
    bound = None
    for S in RUNGS:
        v = lad[S]
        if len(v) == paths and sum(r["G1"] for r in v) >= DETECT * paths:
            bound = S
            break
    out["bound"] = bound
    for c in ("G2null", "G2real"):
        v = [r for k, rr in by.items() if k[0] == c for r in rr]
        out[c + "_rate"] = sum(r["G2"] for r in v) / len(v) if v else None
    null_ok = out["G1_null_rate"] is not None and out["G1_null_rate"] <= NULL_MAX
    g2null_ok = out["G2null_rate"] is None or out["G2null_rate"] <= NULL_MAX
    out["real_read_allowed"] = bool(null_ok and g2null_ok and bound is not None and bound < STOP_BOUND
                                    and out["G2null_rate"] is not None)
    return out


def run_controls(out_path=None, paths=CTRL_PATHS, pw=None, draws=CTRL_DRAWS, path=None):
    """Resumable runner: appends one JSON line per path; skips (control, S, path) already present."""
    out_path = out_path or os.path.join(OUT_DIR, "CARRY1_controls_run.jsonl")
    rates, _ = load_rates()
    inputs = ctrl_inputs(rates, path=path)
    done = []
    if os.path.exists(out_path):
        with open(out_path) as f:
            done = [json.loads(x) for x in f if x.strip()]
    for phase in (0, 1):
        bound = summarize(done, paths)["bound"] if phase else None
        if phase and (bound is None or bound >= STOP_BOUND):
            break
        for control, S, truth in control_plan(bound):
            if phase == 1 and control not in ("G2null", "G2real"):
                continue
            have = {r["path"] for r in done if r["control"] == control and r["S"] == S}
            for k in range(paths):
                if k in have:
                    continue
                row = run_path(inputs, rates, control, k, S, truth, pw=pw, draws=draws)
                with open(out_path, "a", newline="\n") as f:
                    f.write(json.dumps(row, sort_keys=True) + "\n")
                done.append(row)
            print(control, S, "done", flush=True)
    return summarize(done, paths)


# ---- step 5: the real dev read (Amendment 10) ------------------------------------------------------------------------
FORECAST_SHA = "1f935a2b66a419a76433bdb1c04f31c845c22eb59c5733ce4d6258c1813b0b17"   # VOL1_real_run.json forecasts_csv
ASSETS_SHA = "35ed8044e4b9b17b1c1d7b53cb1408fa5948c2cb8051cd7aa456e192500ab8e5"     # config/assets at ca9d740
VOL1_RES = os.path.join(ROOT, "analysis", "vol1", "results")
REAL_JSON = os.path.join(OUT_DIR, "CARRY1_real_run.json")
REAL_CSV = os.path.join(OUT_DIR, "CARRY1_real_daily.csv")
CODE = [os.path.join(HERE, f) for f in ("carry1.py", "vol1.py", "r1_data.py")]
FREEZE_HASH = None                                           # §8: set by the freeze amendment's commit, never otherwise


def check_pair(pair, freeze_hash=None):
    """§8 guard: no confirmation pair's closes are built before a CARRY1 freeze is recorded and passed."""
    if pair in CONF and (FREEZE_HASH is None or freeze_hash != FREEZE_HASH):
        raise PermissionError("%s is a CARRY1 confirmation pair: no freeze recorded / passed (§8)" % pair)


def closes(pair, history, freeze_hash=None):
    """A2.1: [(ymd, close)] per VOL1 FX day = the last interval price of the day (= close of its last M1 record)."""
    check_pair(pair, freeze_hash)
    V = _vol1()
    return closes_from_m1(V.D.load_m1(history, stem=pair, years=V.FX_YEARS[pair]))


def closes_from_m1(m1):
    """Pure part of closes(): VOL1 fx_intervals (A1.2 order: weekend-dated records out, holidays folded), last price
    of each day."""
    V = _vol1()
    iv = V.fx_intervals(m1)
    day, p = iv["day"], iv["p"]
    last = np.r_[day[1:] != day[:-1], True]
    return [(int(V.D.ymd_int(d)), float(c)) for d, c in zip(day[last], p[last])]


def check_days(pair, days, res=VOL1_RES):
    """A10.3 guard: the closes' days are exactly the days of VOL1_RV_<pair>.csv (same construction)."""
    with open(os.path.join(res if pair in DEV else os.path.join(res, "confirm"), "VOL1_RV_%s.csv" % pair)) as f:
        want = [int(r["ymd"]) for r in csv.DictReader(f)]
    got = [d for d, _ in days]
    if got != want:
        raise DayError("%s: close days differ from VOL1_RV days (%d vs %d)" % (pair, len(got), len(want)))


def forecasts(pair, path=None):
    out = {}
    with open(path or (FORECASTS_DEV if pair in DEV else FORECASTS_CONF), newline="") as f:
        for r in csv.DictReader(f):
            if r["market"] == pair:
                out[int(r["t1"])] = (float(r["F_H"]), float(r["F_B2"]))
    return out


def check_sha(path, want, what):
    got = sha256(path)
    if got != want:
        raise RateError("A10.3 guard: %s sha256 %s != recorded %s" % (what, got[:16], want[:16]))
    return got


def _git(cwd, *args):
    import subprocess
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def check_committed(path):
    """A10.3 guard: tracked by git, no staged or unstaged change. Returns (sha256, HEAD)."""
    d, name = os.path.split(os.path.abspath(path))
    if not os.path.isfile(path):
        raise FileNotFoundError("A10.3 guard: %s does not exist" % path)
    if _git(d, "ls-files", "--error-unmatch", name).returncode != 0:
        raise PermissionError("A10.3 guard: %s is not tracked by git" % path)
    st = _git(d, "status", "--porcelain", "--", name)
    if st.returncode != 0 or st.stdout.strip():
        raise PermissionError("A10.3 guard: %s has uncommitted changes" % path)
    return sha256(path), _git(d, "rev-parse", "HEAD").stdout.strip()


def check_fresh(path):
    if os.path.exists(path):
        raise FileExistsError("A10.3 guard: %s exists; the real run is done once (a rerun needs an amendment)" % path)


def describe(arms_out):
    """Per arm: days, mean daily net, annualised mean, Sharpe, mean |w|, mean |dw|."""
    out = {}
    for a, rows in arms_out.items():
        x = np.array([r[1] for r in rows])
        w = np.array([r[2] for r in rows])
        out[a] = dict(days=len(x), mean=float(x.mean()), ann_mean=float(x.mean() * ANN), sharpe=sharpe(x),
                      mean_abs_w=float(np.abs(w).mean()), mean_abs_dw=float(np.abs(np.diff(w)).mean()))
    return out


def real_read(pair_days, rates, pw=None, draws=BOOT_DRAWS, pairs=DEV, spreads=None):
    """Pure core of the real read on given closes: nets at x2 (verdict), x1 and gross; G1 on AH x2; G2 if G1 passes."""
    res = {"pairs": {}}
    sa, se = {}, {}
    for pair in pairs:
        first, last = window(pair)
        fc = forecasts(pair)
        sp = (spreads or {}).get(pair) or asset_row(pair)[1]
        runs = {"x2": pair_returns(pair_days[pair], fc, first, last, rates, pair, sp, mult=2),
                "x1": pair_returns(pair_days[pair], fc, first, last, rates, pair, sp, mult=1),
                "gross": pair_returns(pair_days[pair], fc, first, last, rates, pair, 0.0, markup=0.0)}
        res["pairs"][pair] = dict(window=[first, last], counts=runs["x2"]["counts"],
                                  **{k: describe(v["arms"]) for k, v in runs.items()})
        ah, ae = runs["x2"]["arms"]["AH"], runs["x2"]["arms"]["AE"]
        sa[pair] = (np.array([r[0] for r in ah]), np.array([r[1] for r in ah]))
        se[pair] = (np.array([r[0] for r in ae]), np.array([r[1] for r in ae]))
        res["pairs"][pair]["_daily"] = runs["x2"]["arms"]
    r1 = g1(sa, draws=draws, pw=pw)
    res["G1"] = {k: v for k, v in r1.items() if k != "Dstar"}
    res["G2"] = None
    if r1["passed"]:
        r2 = g2(sa, se, draws=draws, pw=pw)
        res["G2"] = {k: v for k, v in r2.items() if k != "Dstar"}
    return res


def main_real(record, history):
    """A10: guards first (outputs absent, record + code committed, input hashes, close days = VOL1 days), then the read."""
    check_fresh(REAL_JSON)
    check_fresh(REAL_CSV)
    rec_sha, head = check_committed(record)
    code = {os.path.basename(p): check_committed(p)[0] for p in CODE}
    shas = dict(forecasts=check_sha(FORECASTS_DEV, FORECAST_SHA, "VOL1_real_forecasts.csv"),
                assets=check_sha(ASSETS, ASSETS_SHA, "AssetsNNFX_FX.csv"))
    rates, fills = load_rates()
    pair_days = {}
    for pair in DEV:
        pair_days[pair] = closes(pair, history)
        check_days(pair, pair_days[pair])
    res = real_read(pair_days, rates)
    with open(REAL_CSV, "w", newline="\n") as f:
        f.write("pair,arm,ymd,net_x2,w\n")
        for pair in DEV:
            for a in ARMS:
                for ymd, net, w in res["pairs"][pair]["_daily"][a]:
                    f.write("%s,%s,%d,%.17g,%.17g\n" % (pair, a, ymd, net, w))
    for pair in DEV:
        del res["pairs"][pair]["_daily"]
    res["header"] = dict(record=record.replace("\\", "/"), record_sha256=rec_sha, head=head, code_sha256=code,
                         inputs=shas, fills=[[c, mi_str(m), mi_str(x)] for c, m, x in fills], draws=BOOT_DRAWS,
                         seed=BOOT_SEED, markup=MARKUP, target=TARGET, cap=CAP, daily_csv_sha256=sha256(REAL_CSV))
    with open(REAL_JSON, "w", newline="\n") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=float)
        f.write("\n")
    print(json.dumps({k: res[k] for k in ("G1", "G2")}, indent=1, sort_keys=True, default=float))
    print("written", REAL_JSON, sha256(REAL_JSON))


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
    elif len(sys.argv) > 1 and sys.argv[1] == "controls":
        print(json.dumps(run_controls(), indent=1, sort_keys=True))
    elif len(sys.argv) > 2 and sys.argv[1] == "real":
        main_real(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "C:/Zorro/History")
    else:
        print("usage: python tools/carry1.py rates | controls | real <record.md> [history]")
