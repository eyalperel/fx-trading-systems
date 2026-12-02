"""VOL1: next-day 5-minute realized variance forecasting. Criteria docs/preregistration/VOL1_RVForecast_Criteria.md
(dc6daf1) + Amendment 1 (f67addc). This file holds the DATA LAYER (handoff order 1) and, below it, the MODELS
(order 2: series, HAR inputs, B1, B2, H, expanding window, QLIKE, T, F-b confirmation path); loss, bootstrap and controls
are added later (orders 3-4). Amendment 2 (28fc387): model clarifications A2.1-A2.6. Step 3 (loss,
§9 rule, §10 bootstrap) follows Amendment 3 (26c4fb5, A3.1-A3.6) and Amendment 4 (d54f3fd, A4.1).
Step 4 (controls, §11) follows Amendment 7 (aaa2f26, A7.1-A7.9) Amendment 8 (A8.1, the ladder's form) and Amendment 9 (A9.1, C-G1-null = EWMA truth).
Labels: (a) source states, (b) measurable, (c) inference.

Rules implemented here (criteria section / Amendment 1 item):
  9.1, A1.2, A1.6  FX day = 17:00 New York -> 17:00 New York via tools/r1_data.py: load_m1 (repeats removed), classify with
                   edge "same" (BAR_RULE), weekend-dated records left out BEFORE holiday folding, _fold_holidays; a folded
                   day is n x 288 intervals (its segments)
  9.2              BTC day = 00:00 -> 00:00 UTC (one segment)
  9.3, A1.3        interval k of a segment starting at S = (S + 300(k-1), S + 300k] s: a stamp on an interval's end closes it;
                   interval price = close of the last record in it; empty intervals carry the previous price (0 return)
  9.4, A1.1        a day's first return starts from the last earlier price if that price is stamped <= 96 h before the day's
                   start (convention, not sourced); otherwise the day has no first return
  9.5              a day counts if >= 50% of its n x 288 intervals hold a price (convention, not sourced)
  9.6, A1.4        FX prices = the .t6 closes r1_data reads (ask per the Zorro manual, "usually"; not verified); fVal reported
  9.8              guards: duplicated / non-increasing record or interval (raise), missing day (listed), gap across a day
                   boundary (flagged), 49.7% / 50.3% coverage (tests)
"""
import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r1_data as D  # noqa: E402

STEP = 300                     # s, one 5-minute interval (9.3)
DAY_S = 86400                  # s
N_INT = DAY_S // STEP          # 288 intervals per day / per segment (9.5, A1.6)
MAX_REF_AGE = 96 * 3600        # s, A1.1: convention, not sourced
OLE_UNIX = 25569               # OLE day number of 1970-01-01
FX_YEARS = {"EURUSD": range(2005, 2027), "AUDUSD": range(2002, 2027), "EURJPY": range(2010, 2027),   # files on disk
            # confirmation majors (Amendment 13 A13.3, 14): year files in the Zorro free packages (item 18 file lists,
            # analysis/vol1/VOL1_majors_filelists.txt); NZD/USD has no 2023 / 2024 file (A14.2: rules unchanged)
            "GBPUSD": range(2002, 2027), "USDJPY": range(2002, 2027), "USDCHF": range(2002, 2027),
            "USDCAD": range(2002, 2027), "NZDUSD": tuple(range(2010, 2023)) + (2025, 2026)}
BTC_GLOB = "BTCUSDT-5m-*.zip"
MARKETS = ("EURUSD", "AUDUSD", "EURJPY", "BTCUSDT")


# ---- shared guards ---------------------------------------------------------------------------------------------------
def check_increasing(x, what):
    """9.8 guard: a duplicated or out-of-order record / interval stops the build."""
    bad = np.nonzero(np.diff(x) <= 0)[0]
    if len(bad):
        raise ValueError(f"{what}: {len(bad)} non-increasing step(s), first at index {int(bad[0]) + 1}")


# ---- FX (9.1, A1.2, A1.3, A1.6) --------------------------------------------------------------------------------------
def ole_to_sec(t):
    """OLE days (UTC) -> integer Unix seconds. (b) M1 stamps are whole minutes; anything off a whole second stops the build."""
    s = (np.asarray(t, dtype=float) - OLE_UNIX) * DAY_S
    r = np.round(s)
    if np.any(np.abs(s - r) > 1e-3):
        raise ValueError("FX stamps not on whole seconds")
    return r.astype(np.int64)


def ny17(ole_day):
    """Unix seconds of 17:00 New York on the date with OLE day number ole_day."""
    y, m, d = D._ymd(ole_day)
    return int(dt.datetime(y, m, d, 17, tzinfo=D.NY).timestamp())


def segment_start(seg_day):
    """Start S of the FX segment of bar day seg_day = (17:00 NY of the previous date, 17:00 NY of seg_day].
    Guard: must be 24 h. (b) New York changes DST on a Sunday at 02:00, inside the left-out weekend (A1.2), so no kept
    segment should be 23 or 25 h; a planted Sunday segment must raise (test)."""
    s, e = ny17(seg_day - 1), ny17(seg_day)
    if e - s != DAY_S:
        raise ValueError(f"segment {D.ymd_int(seg_day)} spans {e - s} s, not {DAY_S}")
    return s


def prev_weekday(ole_day):
    d = ole_day - 1
    while D.weekday(d) >= 5:
        d -= 1
    return d


def fx_intervals(m1, report=None):
    """M1 records (r1_data REC_DT, oldest first, repeats already removed by load_m1) -> interval table (see daily_rv).
    A1.2 order: classify (edge "same") -> leave out every record whose bar day is a Saturday or Sunday -> _fold_holidays."""
    t = ole_to_sec(m1["t"])
    check_increasing(t, "FX records")
    bday, gap, fri = D.classify(m1["t"], edge=D.BAR_RULE[0])
    wknd = D.weekday(bday) >= 5
    if np.any(gap & ~wknd):                                         # (b) by construction gap records are weekend-dated
        raise ValueError("weekend-gap record with a weekday bar day")
    if report is not None:
        report.update(left_out_gap=int(gap.sum()),                  # (i)
                      left_out_fri_after_17=int((fri & wknd).sum()),  # (ii) Friday 17:00:00 < t < 20:00 New York
                      left_out_other=int((wknd & ~gap & ~fri).sum()))  # (iii) expected: Sunday 17:00:00 stamps only
    keep = ~wknd
    tk, pk, seg = t[keep], m1["c"][keep].astype(float), bday[keep]
    day = D._fold_holidays(seg)                                      # A1.2 step 3, A1.6
    E = -(-tk // STEP) * STEP                                        # A1.3: interval end, right-closed
    last = np.r_[E[1:] != E[:-1], True]                              # last record of each interval
    first = np.r_[True, E[1:] != E[:-1]]
    if np.any(seg[first] != seg[last]) or np.any(day[first] != day[last]):
        raise ValueError("an interval straddles two days")           # (b) day edges lie on the 5-minute grid
    E, p, rt, seg, day = E[last], pk[last], tk[last], seg[last], day[last]
    S_seg = {d: segment_start(d) for d in np.unique(seg)}
    Sv = np.array([S_seg[d] for d in seg])
    if np.any((E <= Sv) | (E > Sv + DAY_S)):
        raise ValueError("interval outside its segment")
    days = {}
    for d, sg in np.unique(np.stack([day, seg], axis=1), axis=0):    # (day, segment) pairs, sorted (one pass)
        days.setdefault(int(d), []).append(int(sg))
    for d, segs in days.items():
        days[d] = dict(n_seg=len(segs), S=S_seg[segs[0]], E_prev=ny17(prev_weekday(segs[0])), segs=segs)
    return dict(E=E, p=p, rt=rt, day=day.astype(np.int64), days=days, kind="fx")


def fval_summary(m1):
    """A1.4 report item, not used by any rule: per year, share of records with fVal != 0 and the median of the nonzero."""
    yr = (ole_to_sec(m1["t"]).astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
    out = {}
    for y in np.unique(yr):
        v = m1["val"][yr == y]
        nz = v[v != 0]
        out[int(y)] = dict(records=int(len(v)), share_nonzero=float(len(nz) / len(v)),
                           median_nonzero=float(np.median(nz)) if len(nz) else None)
    return out


# ---- BTC (9.2, 9.7, A1.3) --------------------------------------------------------------------------------------------
def norm_open_ms(s):
    """A1.3: kline open time -> ms. 13 digits = ms; 16 digits = us (from 2025), divided by 1,000; any other length raises."""
    s = s.strip()
    if len(s) == 13:
        return int(s)
    if len(s) == 16:
        return int(s) // 1000
    raise ValueError(f"kline open time of unexpected length {len(s)}: {s!r}")


def load_btc(zip_dir):
    """Open times (ms) and closes (column 5) from every BTCUSDT-5m-*.zip, in file order."""
    files = sorted(glob.glob(os.path.join(zip_dir, BTC_GLOB)))
    if not files:
        raise SystemExit("no " + BTC_GLOB + " in " + zip_dir)
    ot, c = [], []
    for f in files:
        with zipfile.ZipFile(f) as z:
            for nm in z.namelist():
                for line in z.read(nm).decode().splitlines():
                    q = line.split(",")
                    ot.append(norm_open_ms(q[0]))
                    c.append(float(q[4]))
    return np.array(ot, dtype=np.int64), np.array(c), len(files)


def btc_intervals(open_ms, close, report=None):
    """Klines -> interval table. A1.3: open time floored to the 5-minute grid; the kline closes the interval ending 300 s
    later; its close is the interval's price. Day = UTC date of (E - 1 s), so E = 00:00 closes the previous day.
    (c) Recorded approximations: the 241 off-grid klines (2018-02-09/10, open 3 min 14 s past the grid) put their close
    in an interval ending up to 3 min 14 s before it was set; a price's stamp is taken as E, not Binance's E - 1 ms."""
    open_ms = np.asarray(open_ms, dtype=np.int64)
    check_increasing(open_ms, "BTC klines")
    E = open_ms // (STEP * 1000) * STEP + STEP
    check_increasing(E, "BTC intervals after flooring")             # two klines in one interval stop the build
    day = (E - 1) // DAY_S
    if report is not None:
        report.update(off_grid=int(np.sum(open_ms % (STEP * 1000) != 0)))
    days = {int(d): dict(n_seg=1, S=int(d) * DAY_S, E_prev=int(d) * DAY_S, segs=[int(d)]) for d in np.unique(day)}
    return dict(E=E, p=np.asarray(close, dtype=float), rt=E.copy(), day=day, days=days, kind="btc")


# ---- RV per day (9.3-9.5, A1.1, A1.6) --------------------------------------------------------------------------------
def daily_rv(iv, max_age=MAX_REF_AGE):
    """One row per day that holds at least one priced interval. With carry-forward (9.3) the RV of a day is the sum of
    squared log changes between its consecutive priced intervals, plus (A1.1) the squared change from the reference
    price = the last priced interval before the day, if stamped <= max_age before the day's start S.
    gap_across: the previous calendar day's last interval held no price (9.8; FX previous weekday, BTC previous date)."""
    E, rt, day = iv["E"], iv["rt"], iv["day"]
    lp = np.log(iv["p"])
    check_increasing(E, "intervals")
    if np.any(np.diff(day) < 0):
        raise ValueError("days out of order")
    starts = np.r_[0, np.nonzero(np.diff(day))[0] + 1]
    ends = np.r_[starts[1:], len(E)]
    rows = []
    for a, b in zip(starts, ends):
        info = iv["days"][int(day[a])]
        n_int = N_INT * info["n_seg"]
        priced = int(b - a)
        rv = float(np.sum(np.diff(lp[a:b]) ** 2))
        if a == 0:
            ref, age, gap_across = "first_day", float("nan"), False
        else:
            age_s = info["S"] - int(rt[a - 1])
            if age_s < 0:
                raise ValueError("reference price after the day's start")
            if age_s <= max_age:
                rv += float((lp[a] - lp[a - 1]) ** 2)
                ref = "ok"
            else:
                ref = "stale"
            age = age_s / 3600.0
            gap_across = bool(rt[a - 1] <= info["E_prev"] - STEP)
        rows.append(dict(day=int(day[a]), n_seg=info["n_seg"], n_int=n_int, priced=priced,
                         counts=2 * priced >= n_int, rv=rv, ref=ref, ref_age_h=age, gap_across=gap_across))
    zero = [r["day"] for r in rows if r["counts"] and r["rv"] <= 0.0]
    if zero:                                   # guard G0-a (2026-12-01): ln(RV) in log-HAR and QLIKE need RV > 0
        raise ValueError(f"{len(zero)} counted day(s) with RV = 0 (frozen price), first day id {zero[0]}")
    return rows


def missing_days(iv):
    """9.8: calendar days with no priced interval. FX: weekdays between the first and last segment (holidays listed
    apart); BTC: every UTC date between the first and last day."""
    present = {s for d in iv["days"].values() for s in d["segs"]}
    lo, hi = min(present), max(present)
    cal = [d for d in range(lo, hi + 1) if iv["kind"] == "btc" or D.weekday(d) < 5]
    miss = [d for d in cal if d not in present]
    if iv["kind"] == "fx":
        hol = [d for d in miss if (D._ymd(d)[1] * 100 + D._ymd(d)[2]) in D.HOLIDAYS]
        return [d for d in miss if d not in hol], hol
    return miss, []


def ymd(iv, d):
    if iv["kind"] == "fx":
        return D.ymd_int(d)
    x = dt.datetime.fromtimestamp(int(d) * DAY_S, dt.timezone.utc)
    return x.year * 10000 + x.month * 100 + x.day


# ---- per-market build + report (A1.5) --------------------------------------------------------------------------------
def build(market, history, btc_dir, freeze_hash=None):
    check_market(market, freeze_hash)                   # §12: no confirmation data built before the freeze
    rep = dict(market=market)
    if market == "BTCUSDT":
        ot, c, nf = load_btc(btc_dir)
        rep.update(files=nf, klines=int(len(ot)))
        iv = btc_intervals(ot, c, rep)
    else:
        lr, conf = {}, []
        m1 = D.load_m1(history, stem=market, years=FX_YEARS[market], report=lr, conflicts=conf)
        rep.update(load_m1=lr)
        iv = fx_intervals(m1, rep)
        rep["fval"] = fval_summary(m1)
    rows = daily_rv(iv)
    if market != "BTCUSDT":
        rep["conflicts"] = check_conflicts(m1, conf, rows)          # Amendment 15 (A15.1)
    miss, miss_hol = missing_days(iv)
    rep.update(
        intervals=int(len(iv["E"])), days_built=len(rows), days_counted=sum(r["counts"] for r in rows),
        days_dropped_9_5=sum(not r["counts"] for r in rows),
        first_day=ymd(iv, rows[0]["day"]), last_day=ymd(iv, rows[-1]["day"]),
        stale_reference=[ymd(iv, r["day"]) for r in rows if r["ref"] == "stale"],
        gap_across=[ymd(iv, r["day"]) for r in rows if r["gap_across"]],
        folded_days=[ymd(iv, r["day"]) for r in rows if r["n_seg"] > 1],
        missing_days=[ymd(iv, d) for d in miss], missing_holidays=[ymd(iv, d) for d in miss_hol])
    for r in rows:
        r["ymd"] = ymd(iv, r["day"])
    return rows, rep


def check_conflicts(m1, conf, rows):
    """Amendment 15 (A15.1): `m1` keeps the first record of each repeated minute; `conf` lists repeats that differ from it
    (r1_data.load_m1 conflicts=). Rebuild the daily table with every conflicting repeat substituted (o, h, l, c; close
    clipped into its high-low range as load_m1 does) and require each day's counts and rv to be bitwise identical to `rows`;
    otherwise ValueError (the build stops). Returns the conflicts for the data report (time UTC, kept and repeat OHLC)."""
    if not conf:
        return []
    alt = m1.copy()
    out = []
    for c in conf:
        k = c["pos"]
        out.append(dict(utc=str(D.ole_to_dt(c["t"]))[:19], kept=[float(alt[f][k]) for f in "ohlc"],
                        repeat=[c[f] for f in "ohlc"]))
        for f in "ohlc":
            alt[f][k] = c[f]
        alt["c"][k] = min(max(alt["c"][k], alt["l"][k]), alt["h"][k])
    alt_rows = daily_rv(fx_intervals(alt))
    a = [(r["day"], r["counts"], r["rv"]) for r in rows]
    b = [(r["day"], r["counts"], r["rv"]) for r in alt_rows]
    if len(a) != len(b) or any(x[0] != y[0] or x[1] != y[1] or not (x[2] == y[2] or (x[2] != x[2] and y[2] != y[2]))
                               for x, y in zip(a, b)):
        raise ValueError(f"A15.1: a conflicting repeated record changes RV ({len(conf)} conflicts); build stopped")
    return out


COLS = ("ymd", "n_seg", "n_int", "priced", "counts", "rv", "ref", "ref_age_h", "gap_across")


def write_rows(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        for r in rows:
            w.writerow([r["ymd"], r["n_seg"], r["n_int"], r["priced"], int(r["counts"]), repr(r["rv"]), r["ref"],
                        "" if r["ref"] == "first_day" else f"{r['ref_age_h']:.4f}", int(r["gap_across"])])
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ==== MODELS (handoff step 2; criteria §4-§7) ==========================================================================
# ---- series and HAR inputs (§4, 9.5) ---------------------------------------------------------------------------------
W_W, W_M = 5, 22               # §4: RV_w = mean of the last 5 available RV, RV_m = mean of the last 22


def load_rv(path):
    """A VOL1_RV_<market>.csv (data layer output) -> (ymd int64, counts bool, rv float64), every row in file order.
    Reads only these three columns; dropped days are still in the file (counts = 0)."""
    with open(path, newline="") as f:
        r = list(csv.DictReader(f))
    return (np.array([int(x["ymd"]) for x in r], dtype=np.int64), np.array([x["counts"] == "1" for x in r], dtype=bool),
            np.array([float(x["rv"]) for x in r]))


def available(ymd, counts, rv):
    """9.5: "Dropped days are neither targets nor inputs" -> keep counted days only; every later step sees this series.
    Guards: dates strictly increasing; every kept RV > 0 and finite (ln RV is taken in §6, §7, QLIKE; G0-a repeated here
    so a hand-made or edited CSV cannot bypass it)."""
    ymd, counts, rv = np.asarray(ymd), np.asarray(counts, dtype=bool), np.asarray(rv, dtype=float)
    check_increasing(ymd, "RV dates")
    y, r = ymd[counts], rv[counts]
    if not np.all(np.isfinite(r) & (r > 0)):
        raise ValueError("counted day with RV <= 0 or not finite")
    return y, r


def har_rows(ymd, rv):
    """§4 / §6 on the AVAILABLE series (output of available()). Row for target = available day k uses available days
    k-22 .. k-1 only ("HAR averages use the last available days", 9.5):
        RV_d = rv[k-1];  RV_w = mean(rv[k-5:k]);  RV_m = mean(rv[k-22:k]);  x = ln of each (log of the averages, §6)
        y = ln rv[k]
    Rows start at k = 22. (c) Reading, not stated in §4: RV_m is "the mean of the last 22", undefined with fewer, so a
    target with fewer than 22 available days before it has no row (only the first 22 days of each market; forecasts
    start at day 1,001, §5). Returns dict: k, t (ymd of day k-1 = information date), t1 (ymd of target day k), x, y."""
    rv = np.asarray(rv, dtype=float)
    n = len(rv)
    if n <= W_M:
        raise ValueError(f"{n} available days: need more than {W_M}")
    sw = np.lib.stride_tricks.sliding_window_view
    k = np.arange(W_M, n)
    rv_d = rv[W_M - 1:n - 1]
    rv_w = sw(rv, W_W)[W_M - W_W:n - W_W].mean(axis=1)
    rv_m = sw(rv, W_M)[:n - W_M].mean(axis=1)
    return dict(k=k, t=np.asarray(ymd)[k - 1], t1=np.asarray(ymd)[k], x=np.log(np.column_stack([rv_d, rv_w, rv_m])),
                y=np.log(rv[k]))


# ---- benchmarks B1, B2 (§4) ------------------------------------------------------------------------------------------
LAMBDA = 0.94                  # §4, E-a: fixed. (a, secondary sources) RiskMetrics daily decay factor (1996 Technical
                               # Document, page not yet read); (c) set there for squared daily returns, applied to RV here


def b1_forecast(rv):
    """B1 (§4): F for available day k = RV_m = mean(rv[k-22:k]). Array of length n; NaN for k < 22 (no RV_m)."""
    rv = np.asarray(rv, dtype=float)
    f = np.full(len(rv), np.nan)
    f[W_M:] = np.lib.stride_tricks.sliding_window_view(rv, W_M)[:len(rv) - W_M].mean(axis=1)
    return f


def b2_forecast(rv, lam=LAMBDA):
    """B2 (§4): F(t+1) = lam F(t) + (1 - lam) RV(t) on the AVAILABLE series (9.5: dropped days are not inputs, so the
    recursion steps over them). Seed: F of the first available day = its own RV (§4), so F[1] = RV[0] too.
    F[k] uses rv[0..k-1] only. (b) The seed's weight at day k is lam^k: 0.94^1000 = 1.3e-27 at the first forecast."""
    rv = np.asarray(rv, dtype=float)
    f = np.empty(len(rv))
    f[0] = rv[0]
    for k in range(1, len(rv)):
        f[k] = lam * f[k - 1] + (1.0 - lam) * rv[k - 1]
    return f


# ---- H: HAR in logs, pooled OLS (§5, §6) -----------------------------------------------------------------------------
def har_fit(x, y, mkt):
    """§6 pooled OLS: y = a_market + b_d x_d + b_w x_w + b_m x_m + e (one intercept per market, shared slopes, §5 P-b).
    x: n x 3 (har_rows), y: n, mkt: n market labels. s2 = RSS / (n - p), p = markets + 3 (§6 "divisor n - number of
    parameters"). Also returns the slopes' standard errors (OLS, homoskedastic), used only by the U-check tolerance."""
    x, y, mkt = np.asarray(x, dtype=float), np.asarray(y, dtype=float), np.asarray(mkt)
    names = np.unique(mkt)
    X = np.column_stack([(mkt == m).astype(float) for m in names] + [x])
    n, p = X.shape
    if n <= p:
        raise ValueError(f"{n} rows for {p} parameters")
    beta, _, rank, _ = np.linalg.lstsq(X, y, rcond=None)
    if rank < p:
        raise ValueError(f"design rank {rank} < {p}")
    e = y - X @ beta
    s2 = float(e @ e) / (n - p)
    cov = s2 * np.linalg.inv(X.T @ X)
    return dict(a={str(m): float(beta[i]) for i, m in enumerate(names)}, b=beta[len(names):].copy(), s2=s2, n=n, p=p,
                se_a={str(m): float(np.sqrt(cov[i, i])) for i, m in enumerate(names)},
                se_b=np.sqrt(np.diag(cov))[len(names):])


def har_forecast(fit, x, mkt):
    """§6: F = exp(a_market + b.x + s2 / 2). (b) exp(fit) alone is the median of a log-normal, below its mean; (c) the
    s2 / 2 term is exact only for normal log residuals. A market without an intercept in the fit raises."""
    x, mkt = np.asarray(x, dtype=float), np.asarray(mkt)
    missing = set(map(str, np.unique(mkt))) - set(fit["a"])
    if missing:
        raise ValueError(f"no intercept for {sorted(missing)}")
    a = np.array([fit["a"][str(m)] for m in mkt])
    return np.exp(a + x @ fit["b"] + fit["s2"] / 2.0)


# ---- expanding window, yearly refit (§5) -----------------------------------------------------------------------------
FIRST_K = 1000                 # §5: a market's first 1,000 available days are training only; forecasts start on day 1,001


def train_cutoff(year):
    """§5: the fit for calendar year `year` uses rows whose TARGET date is before 1 January of that year (ymd int).
    A row's inputs are dated before its target, so no information from the forecast year enters the fit."""
    return year * 10000 + 101


def pooled_rows(series):
    """series: {market: (ymd, rv)} AVAILABLE days (available()). -> one pooled table of HAR rows (har_rows), all markets,
    with m (market), k, t, t1, x, y. A market's rows enter from its 22nd available day (§5: "from its first day";
    har_rows has the 22-day reading)."""
    parts = []
    for m in sorted(series):
        h = har_rows(*series[m])
        h["m"] = np.full(len(h["k"]), m)
        parts.append(h)
    return {c: np.concatenate([p[c] for p in parts]) for c in ("m", "k", "t", "t1", "x", "y")}


def expanding(series, fit_fn, forecast_fn, first_k=FIRST_K):
    """§5 for one model: for each calendar year Y holding a forecast target, fit_fn(training rows) on every row with
    t1 < train_cutoff(Y), then forecast_fn(fit, rows) for the rows of year Y with k >= first_k. Rows are dicts of the
    pooled_rows columns (fit_fn may use t1, e.g. the trees' inner split by date). Returns (table, fits): table = pooled
    rows + F (NaN where not forecast) + fc (forecast-row mask); fits = one record per year."""
    R = pooled_rows(series)
    fc = R["k"] >= first_k
    yr = R["t1"] // 10000
    F = np.full(len(R["y"]), np.nan)
    fits = []
    for Y in np.unique(yr[fc]):
        tr = R["t1"] < train_cutoff(int(Y))
        f = fit_fn({c: v[tr] for c, v in R.items()})
        sel = fc & (yr == Y)
        F[sel] = forecast_fn(f, {c: v[sel] for c, v in R.items()})
        fits.append(dict(year=int(Y), n_train=int(tr.sum()), n_fc=int(sel.sum()), last_train_t1=int(R["t1"][tr].max()),
                         fit=f))
    R.update(F=F, fc=fc)
    return R, fits


def fit_H(rows):
    return har_fit(rows["x"], rows["y"], rows["m"])


def forecast_H(fit, rows):
    return har_forecast(fit, rows["x"], rows["m"])


# ---- loss (§8) and the trees' tuning pieces (§7 + Amendment 2) ------------------------------------------------------
def qlike(rv, f):
    """§8: QLIKE = RV/F - ln(RV/F) - 1 per day; >= 0, = 0 iff F = RV; depends only on RV/F."""
    q = np.asarray(rv, dtype=float) / np.asarray(f, dtype=float)
    return q - np.log(q) - 1.0


def qlike_logres(r):
    """A2.4 + A2.5: validation QLIKE of log residuals r = y - prediction (demeaned log units) with s2 = var(r, ddof=1)
    (centred, n - 1). (b) RV/F = exp(r - s2/2), the market mean cancels. Returns (mean QLIKE, s2)."""
    r = np.asarray(r, dtype=float)
    s2 = float(np.var(r, ddof=1))
    z = r - s2 / 2.0
    return float(np.mean(np.exp(z) - z - 1.0)), s2


def inner_split(t1, share=0.8):
    """A2.2 (T-1a): validation mask. Sort by target date t1; cut date = t1 of the row at 0-based position ceil(0.8 n);
    every row with t1 >= cut date is validation (a date is never split)."""
    t1 = np.asarray(t1)
    n = len(t1)
    pos = int(np.ceil(share * n))
    if not 0 < pos < n:
        raise ValueError(f"{n} rows: no inner split")
    cut = np.sort(t1, kind="stable")[pos]
    return t1 >= cut


def inner_means(y, m, val):
    """§7 "for tuning, the per-market means are computed on the inner training part only" + A2.3 (T-2a): returns
    (means {market: mean y over its inner-training rows}, scored mask = validation rows of markets that have a mean,
    left_out = number of validation rows of markets without one)."""
    y, m, val = np.asarray(y, dtype=float), np.asarray(m), np.asarray(val, dtype=bool)
    means = {str(k): float(y[~val & (m == k)].mean()) for k in np.unique(m[~val])}
    has = np.array([str(k) in means for k in m])
    return means, val & has, int(np.sum(val & ~has))


# ---- T: gradient-boosted trees on HAR's inputs (§7 + Amendment 2) ----------------------------------------------------
GRID = tuple((d, lr) for d in (2, 3, 4) for lr in (0.03, 0.1))   # §7, in A2.6 tie order; conventional, not sourced
TREE_CAP, PATIENCE = 1000, 50                                    # §7; conventional defaults, not sourced
TREE_SEED = 20261130                                             # A2.6


def stop_round(curve, patience=PATIENCE, cap=TREE_CAP):
    """A2.6 early stopping on a per-round validation QLIKE curve (curve[i] = after i + 1 trees). Scan in order; an
    improvement must be strictly lower; stop once `patience` rounds pass without one, or at `cap`. Returns the tree count
    of the best round (earliest on ties). Values after the stop are never looked at."""
    best, bi = np.inf, -1
    for i, v in enumerate(curve[:cap]):
        if v < best:
            best, bi = v, i
        elif i - bi >= patience:
            break
    if bi < 0:
        raise ValueError("no finite validation QLIKE")
    return bi + 1


def _xgb():
    import xgboost as xgb                                        # imported here: the data layer must not need it
    return xgb


def _demean(rows, means):
    mu = np.array([means[str(k)] for k in rows["m"]])
    return rows["x"] - mu[:, None], rows["y"] - mu, mu


def fit_T(rows, grid=GRID, cap=TREE_CAP, patience=PATIENCE):
    """§7 + A2.2-A2.6 for one yearly refit. rows: training rows (pooled_rows columns).
    1. Inner split by whole dates (A2.2); per-market means from inner-training rows only (§7); markets without one are
       left out of validation scoring (A2.3).
    2. Each setting (grid order) trains `cap` trees on the inner part; validation QLIKE (A2.4 / A2.5, qlike_logres) is
       recorded after every tree; stop_round applies A2.6. The lowest stopped QLIKE wins; ties -> first in grid order.
    3. s2 = var(ddof=1) of the chosen setting's validation residuals at its stopped count (§7, A2.5).
    4. Refit the chosen setting with that tree count on the whole window, demeaned by whole-window means (§7).
    Booster parameters passed: max_depth, eta, seed, nthread only (A2.6)."""
    xgb = _xgb()
    val = inner_split(rows["t1"])
    mu_in, scored, left_out = inner_means(rows["y"], rows["m"], val)
    tr = {c: v[~val] for c, v in rows.items()}
    va = {c: v[scored] for c, v in rows.items()}
    Xtr, ytr, _ = _demean(tr, mu_in)
    Xva, yva, _ = _demean(va, mu_in)
    dtr, dva = xgb.DMatrix(Xtr, label=ytr), xgb.DMatrix(Xva, label=yva)

    tried = []
    for d, lr in grid:
        p = dict(max_depth=d, eta=lr, seed=TREE_SEED, nthread=1)
        res, full = {}, []

        def metric(pred, dm, full=full):                         # A2.4: QLIKE of log residuals, s2 re-estimated per round
            q = qlike_logres(dm.get_label().astype(float) - pred.astype(float))[0]
            full.append(q)                                       # full precision: (b) evals_result keeps ~6 digits only
            return "qlike", q

        bst = xgb.train(p, dtr, num_boost_round=cap, evals=[(dva, "val")], custom_metric=metric, evals_result=res,
                        verbose_eval=False)
        curve = np.array(full, dtype=float)
        if len(curve) != cap or not np.allclose(curve, np.array(res["val"]["qlike"], dtype=float), rtol=1e-4):
            raise ValueError(f"validation curve: {len(curve)} rounds (expected {cap}) or mismatch with evals_result")
        k = stop_round(curve, patience, cap)
        tried.append(dict(depth=d, eta=lr, trees=k, val_qlike=float(curve[k - 1]), booster=bst))
    best = min(range(len(tried)), key=lambda i: (tried[i]["val_qlike"], i))
    ch = tried[best]
    r = yva - ch["booster"].predict(dva, iteration_range=(0, ch["trees"])).astype(float)
    q, s2 = qlike_logres(r)
    if not np.isclose(q, ch["val_qlike"], rtol=1e-6, atol=1e-9):    # the recorded curve and the re-prediction agree
        raise ValueError(f"validation QLIKE mismatch {q} vs {ch['val_qlike']}")
    mu = {str(k): float(rows["y"][rows["m"] == k].mean()) for k in np.unique(rows["m"])}
    Xall, yall, _ = _demean(rows, mu)
    p = dict(max_depth=ch["depth"], eta=ch["eta"], seed=TREE_SEED, nthread=1)
    final = xgb.train(p, xgb.DMatrix(Xall, label=yall), num_boost_round=ch["trees"])
    return dict(booster=final, depth=ch["depth"], eta=ch["eta"], trees=ch["trees"], s2=s2, means=mu,
                val_qlike=ch["val_qlike"], val_rows=int(val.sum()), val_scored=int(scored.sum()), left_out=left_out,
                settings=[{k: v for k, v in t.items() if k != "booster"} for t in tried], xgboost=xgb.__version__)


def forecast_T(fit, rows):
    """§7: F = exp(prediction + market mean + s2 / 2), inputs demeaned by the whole-window market means of the fit."""
    missing = set(map(str, np.unique(rows["m"]))) - set(fit["means"])
    if missing:
        raise ValueError(f"no market mean for {sorted(missing)}")
    X, _, mu = _demean(rows, fit["means"])
    pred = fit["booster"].predict(_xgb().DMatrix(X)).astype(float)
    return np.exp(pred + mu + fit["s2"] / 2.0)


# ---- step 3: aligned forecasts and daily QLIKE (§8, Amendment 3 A3.1), mean F / RV (§6, Amendment 4 A4.1) -------------
def align(series, fitted, first_k=FIRST_K):
    """A3.1: per market, the comparison rows = all its HAR rows with k >= first_k (forecast targets from day 1,001, §5).
    series: {market: (ymd, rv)} AVAILABLE days (available()); fitted: {model name: table} from expanding() (or
    confirm_forecasts()), e.g. {"H": R_H, "T": R_T}; B1 and B2 are computed here from the series (§4).
    Every model must have a finite F > 0 on every row, or ValueError naming market, model and date (A3.1: no row is
    dropped). A fitted table whose forecast rows are not exactly these rows (k, t1) also raises.
    Returns {market: dict(k, t1, rv, F={model: F}, Q={model: daily QLIKE (§8)})}, models in order B1, B2, then fitted."""
    out = {}
    for m in sorted(series):
        ymd, rv = np.asarray(series[m][0]), np.asarray(series[m][1], dtype=float)
        if len(rv) <= max(first_k, W_M):
            raise ValueError(f"{m}: {len(rv)} available days, no forecast row")
        k = np.arange(max(first_k, W_M), len(rv))
        F = {"B1": b1_forecast(rv)[k], "B2": b2_forecast(rv)[k]}
        for name, R in fitted.items():
            sel = (R["m"] == m) & R["fc"]
            if not (np.array_equal(R["k"][sel], k) and np.array_equal(R["t1"][sel], ymd[k])):
                raise ValueError(f"A3.1: {name} forecast rows for {m} do not match the comparison rows")
            F[name] = np.asarray(R["F"][sel], dtype=float)
        for name, f in F.items():
            bad = ~(np.isfinite(f) & (f > 0))
            if bad.any():
                raise ValueError(f"A3.1: {m} {name} has no valid forecast (F = {f[bad][0]}) on {int(ymd[k][bad][0])}")
        out[m] = dict(k=k, t1=ymd[k], rv=rv[k], F=F, Q={name: qlike(rv[k], f) for name, f in F.items()})
    return out


def mean_ratio(al):
    """A4.1: per market and model, mean(F) / mean(RV) over the A3.1 rows; pooled per model = equal-weight mean over
    markets (V11 is scored on it). Information only: mean(RV / F) per market and model."""
    models = list(next(iter(al.values()))["F"])
    per = {n: {m: float(np.mean(a["F"][n]) / np.mean(a["rv"])) for m, a in al.items()} for n in models}
    inv = {n: {m: float(np.mean(a["rv"] / a["F"][n])) for m, a in al.items()} for n in models}
    return dict(per_market=per, pooled={n: float(np.mean(list(per[n].values()))) for n in models}, rv_over_f=inv)


# ---- step 3.2: §9 decision rule (G1 / G2; A3.2, A5.1) ---------------------------------------------------------------
ALPHA = 0.05                   # §9: one-sided bootstrap p-value of D < 0 below 0.05
AGREE = {4: 3, 5: 4}           # §9: Dbar_m < 0 on >= 3 of 4 markets (dev); §12 11c: >= 4 of 5 (confirmation)


def mean_qlike(al):
    """{model: {market: mean daily QLIKE over the A3.1 rows}} from align()."""
    models = list(next(iter(al.values()))["Q"])
    return {n: {m: float(np.mean(a["Q"][n])) for m, a in al.items()} for n in models}


def better_benchmark(al):
    """§9 + A3.2: of B1, B2 the one with the lower equal-weight mean over markets of its per-market mean QLIKE; an exact
    tie goes to B1 (§4 order). Returns (name, {"B1": pooled, "B2": pooled}); both are reported as information."""
    mq = mean_qlike(al)
    pooled = {n: float(np.mean(list(mq[n].values()))) for n in ("B1", "B2")}
    return ("B1" if pooled["B1"] <= pooled["B2"] else "B2"), pooled


def compare(al, A, B):
    """§9 for A vs B: Dbar_m = mean over market m's A3.1 rows of (QLIKE_A - QLIKE_B) (negative = A better);
    D = equal-weight mean over markets of Dbar_m; A5.1: pct = 100 D / Bbar, Bbar = equal-weight mean of B's per-market
    mean QLIKE (information, never a pass condition)."""
    Dbar = {m: float(np.mean(a["Q"][A] - a["Q"][B])) for m, a in al.items()}
    D = float(np.mean(list(Dbar.values())))
    Bbar = float(np.mean([np.mean(a["Q"][B]) for a in al.values()]))
    return dict(A=A, B=B, Dbar=Dbar, D=D, Bbar=Bbar, pct=100.0 * D / Bbar)


def decide(p, Dbar):
    """§9 / §12: pass iff p < ALPHA (strict) and Dbar_m < 0 (strict) on at least AGREE[number of markets] markets.
    A market count not in AGREE raises (the spec states 3 of 4 and 4 of 5 only)."""
    n = len(Dbar)
    if n not in AGREE:
        raise ValueError(f"{n} markets: the agreement rule is stated for {sorted(AGREE)} only")
    agree = int(sum(v < 0 for v in Dbar.values()))
    return dict(passed=bool(p < ALPHA and agree >= AGREE[n]), p=float(p), agree=agree, need=AGREE[n], markets=n)


# ---- step 3.3: §10 circular block bootstrap (A3.3-A3.6) -------------------------------------------------------------
FLOOR_L = 22                   # §10: block length floored at 22 days (the longest HAR input window)
BOOT_DRAWS = 10_000            # §10
BOOT_SEED = 20261130           # §10; A3.6: a fresh default_rng(BOOT_SEED) per comparison


def pooled_diff(al, A, B):
    """A3.3: the bootstrap index = sorted union of every market's A3.1 dates (N dates). Per market: its daily
    d = QLIKE_A - QLIKE_B placed on that index (sum array, 0 where absent) and a presence array; the daily pooled
    difference = mean of the available markets' d on each date (§10). Returns (dates, {m: (d_on_index, has)}, pooled)."""
    dates = np.unique(np.concatenate([a["t1"] for a in al.values()]))
    parts = {}
    for m, a in al.items():
        pos = np.searchsorted(dates, a["t1"])
        d, has = np.zeros(len(dates)), np.zeros(len(dates), dtype=np.int64)
        d[pos], has[pos] = a["Q"][A] - a["Q"][B], 1
        parts[m] = (d, has)
    tot = sum(p[0] for p in parts.values())
    cnt = sum(p[1] for p in parts.values())
    return dates, parts, tot / cnt


def block_length(pooled, pw=None):
    """A3.5 + A6.1: L = max(FLOOR_L, ceil(b)), b = column "circular" (by name, never by position; the docs' "b_cb") of
    arch.bootstrap.optimal_block_length (8.0.0) on the pooled difference series (1-D, date order; Politis-White with the
    Patton-Politis-White 2009 correction per the arch docs). pw: optional stand-in for arch in tests (pooled -> b).
    A non-finite b raises. Returns (L, b)."""
    if pw is None:
        from arch.bootstrap import optimal_block_length   # imported here: only step 3 needs arch
        b = float(optimal_block_length(np.asarray(pooled, dtype=float))["circular"].iloc[0])
    else:
        b = float(pw(pooled))
    if not np.isfinite(b):
        raise ValueError(f"block length (circular) = {b}")
    return max(FLOOR_L, int(np.ceil(b))), b


def cbb_indices(starts, N, L):
    """A3.6: draw j = blocks starting at starts[j, i], each covering positions (start + 0 .. L-1) mod N, concatenated
    in order, first N kept. Reference implementation (memory draws x N); boot_stats computes the same sums by windows."""
    starts = np.atleast_2d(starts)
    idx = (starts[:, :, None] + np.arange(L)) % N
    return idx.reshape(len(starts), -1)[:, :N]


def _circ_window(x, w):
    """Circular window sums: out[s] = x[s] + ... + x[(s + w - 1) mod N] for every start s (w <= N)."""
    cs = np.concatenate([[0], np.cumsum(np.concatenate([x, x[:w]]))])
    return cs[w:w + len(x)] - cs[:len(x)]


def boot_stats(parts, starts, L):
    """Dbar_m* for every draw (A3.4 multiplicity: a date drawn twice counts twice) from block window sums: the first
    nb - 1 blocks are full (length L), the last keeps r = N - (nb - 1) L positions (A3.6 "first N kept").
    Returns ({m: Dbar_m* per draw, NaN where the market has no resampled date}, empty mask = any market without one)."""
    N = len(next(iter(parts.values()))[0])
    nb = starts.shape[1]
    r = N - (nb - 1) * L
    if not (L <= N and 0 < r <= L):
        raise ValueError(f"N = {N}, L = {L}, {nb} blocks: no valid circular resample")
    out, empty = {}, np.zeros(len(starts), dtype=bool)
    for m, (d, has) in parts.items():
        s = _circ_window(d, L)[starts[:, :-1]].sum(axis=1) + _circ_window(d, r)[starts[:, -1]]
        c = _circ_window(has, L)[starts[:, :-1]].sum(axis=1) + _circ_window(has, r)[starts[:, -1]]
        empty |= c == 0
        with np.errstate(invalid="ignore", divide="ignore"):
            out[m] = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    return out, empty


def bootstrap_p(al, A, B, draws=BOOT_DRAWS, seed=BOOT_SEED, pw=None, starts=None):
    """§10 + A3.3-A3.6 for A vs B: one-sided p of D < 0 = (draws with (D* - D) <= D, plus A3.4 empty-market draws)
    / draws. Fresh default_rng(seed); one call rng.integers(0, N, size=(draws, ceil(N / L))). starts: test stand-in."""
    c = compare(al, A, B)
    dates, parts, pooled = pooled_diff(al, A, B)
    N = len(dates)
    L, b = block_length(pooled, pw)
    if starts is None:
        starts = np.random.default_rng(seed).integers(0, N, size=(draws, int(np.ceil(N / L))))
    starts = np.asarray(starts)
    dbs, empty = boot_stats(parts, starts, L)
    with np.errstate(invalid="ignore"):
        Dstar = np.mean(np.column_stack([dbs[m] for m in sorted(dbs)]), axis=1)
        hit = empty | (Dstar - c["D"] <= c["D"])
    return dict(c, p=float(hit.sum()) / len(starts), L=L, b_circular=b, N=N, draws=len(starts), empty=int(empty.sum()),
                seed=seed, Dstar=Dstar)


def gates(al, pw=None, draws=BOOT_DRAWS):
    """§9 fixed sequence: G1 = H vs the better benchmark (A3.2); G2 = T vs H only if G1 passes (and T is in al).
    Each comparison: its own block length (A3.5) and a fresh seed (A3.6). Returns {"bench": ..., "G1": ..., "G2": ...}."""
    name, pooled = better_benchmark(al)
    out = dict(bench=name, bench_pooled=pooled)
    g1 = bootstrap_p(al, "H", name, draws=draws, pw=pw)
    out["G1"] = dict(g1, **decide(g1["p"], g1["Dbar"]))
    out["G2"] = None
    if out["G1"]["passed"] and "T" in next(iter(al.values()))["Q"]:
        g2 = bootstrap_p(al, "T", "H", draws=draws, pw=pw)
        out["G2"] = dict(g2, **decide(g2["p"], g2["Dbar"]))
    return out


# ---- confirmation path, F-b (§12) behind the freeze-hash guard -------------------------------------------------------
CONFIRMATION = ("GBPUSD", "USDJPY", "USDCHF", "USDCAD", "NZDUSD")   # §12 K-b; data not on disk until the freeze (D-a)
FREEZE_HASH = "d636862e0156e5eec71a01e761b547a0f14cdf45"   # §12 + Amendment 13 (A13.2): the freeze commit (system H);
                                                           # set by the commit after it, never otherwise


def check_market(market, freeze_hash=None):
    """§12 code guard: a confirmation market is refused unless a freeze is recorded (FREEZE_HASH) and the caller passes
    exactly that hash. Dev markets pass unchanged."""
    if market not in CONFIRMATION:
        return
    if FREEZE_HASH is None:
        raise PermissionError(f"{market} is a confirmation market: no freeze recorded (§12)")
    if freeze_hash != FREEZE_HASH:
        raise PermissionError(f"{market} is a confirmation market: freeze hash {freeze_hash!r} != recorded {FREEZE_HASH!r}")


def confirm_level(dev_fit, model, rows):
    """§12 F-b: the dev fit with only each confirmation market's own level replaced, computed from its training rows
    (targets before the forecast year). H: intercept = mean(y - b.x); T: mean = mean(y). Slopes / trees / s2 unchanged."""
    lv = {}
    for m in np.unique(rows["m"]):
        s = rows["m"] == m
        lv[str(m)] = float(np.mean(rows["y"][s] - rows["x"][s] @ dev_fit["b"])) if model == "H" else \
            float(np.mean(rows["y"][s]))
    if model == "H":
        return dict(dev_fit, a=lv)
    if model == "T":
        return dict(dev_fit, means=lv)
    raise ValueError(f"model {model!r}: F-b applies to H or T")


def confirm_forecasts(dev_fits, series, model, freeze_hash=None, first_k=FIRST_K):
    """§12 F-b: forecast the confirmation markets in `series` ({market: (ymd, rv)} available days) with the dev run's
    yearly fits `dev_fits` (expanding()'s list). For each year Y with a forecast target (k >= first_k): dev fit of year Y,
    level from the market's own rows with t1 < train_cutoff(Y). Returns (table with F, levels per year)."""
    for m in series:
        check_market(m, freeze_hash)
    by_year = {f["year"]: f["fit"] for f in dev_fits}
    fc_fn = {"H": forecast_H, "T": forecast_T}[model]
    R = pooled_rows(series)
    fc = R["k"] >= first_k
    yr = R["t1"] // 10000
    F = np.full(len(R["y"]), np.nan)
    levels = []
    for Y in np.unique(yr[fc]):
        if int(Y) not in by_year:
            raise ValueError(f"no dev fit for {int(Y)}")
        tr = R["t1"] < train_cutoff(int(Y))
        cf = confirm_level(by_year[int(Y)], model, {c: v[tr] for c, v in R.items()})
        sel = fc & (yr == Y)
        F[sel] = fc_fn(cf, {c: v[sel] for c, v in R.items()})
        levels.append(dict(year=int(Y), level=cf["a"] if model == "H" else cf["means"]))
    R.update(F=F, fc=fc)
    return R, levels


# ==== CONTROLS (handoff step 4; criteria §11 + Amendment 7, aaa2f26) ==================================================
# ---- step 4.1: simulator on the real calendars (A7.1-A7.4, A7.8, A8.1, A9.1) ----------------------------------------------------
SIM_SEED = 20261201            # §11: default_rng(20261201), consumed in the A7.7 order (arms, paths, markets, rows)
ARMS = ("null", "har", "ladder")   # A7.6: C-G1-null (EWMA truth, A9.1); log-HAR shared by C-G1-power and C-G2-null;
                                   # C-G2-ladder (per Delta, A8.1)
DELTAS = (0.10, 0.20, 0.40)    # §11 C-G2-ladder; a judgement relative to typical daily slopes, not sourced (§11)


def read_calendar(path):
    """A7.1: a VOL1_RV_<market>.csv (data run 2) -> (ymd int64, counts bool), every row in file order. Reads ONLY the
    ymd and counts columns; the rv column is never parsed here (A7.5: real RV is read only by the calibration)."""
    with open(path, newline="") as f:
        r = csv.reader(f)
        head = next(r)
        iy, ic = head.index("ymd"), head.index("counts")
        rows = [(x[iy], x[ic]) for x in r]
    ymd = np.array([int(a) for a, _ in rows], dtype=np.int64)
    if not set(c for _, c in rows) <= {"0", "1"}:
        raise ValueError(f"{path}: counts column not 0 / 1")
    check_increasing(ymd, "calendar dates")
    return ymd, np.array([c == "1" for _, c in rows], dtype=bool)


def check_stationary(b):
    """A7.3 + A8.1 guard, every arm: the planted log-HAR process needs b_d + b_w + b_m < 1 (under the A8.1 ladder the
    upper regime is the fitted process and the lower one has the smaller slope b_d - Delta). Raises otherwise."""
    s = float(b[0] + b[1] + b[2])
    if not s < 1.0:
        raise ValueError(f"planted log-HAR not stationary: slope sum {s:.4f} >= 1")


def simulate_market(rng, counts, mean_rv, har=None, delta=0.0, c=None, ewma=False):
    """One market, one path: RV for EVERY calendar row (A7.1: counts = 0 rows included; available() drops them later).
    A7.2: a row with planted variance sigma2 gets 288 independent N(0, sigma2 / 288) returns; RV = sum of squares,
    computed as sigma2 x (sum of 288 squared standard normals) / 288.
    har=None, ewma=False: constant sigma2 = mean_rv on every row (A7.2 building block; tests only since A9.1).
    har=None, ewma=True: A9.1 C-G1-null, B2's recursion as the truth: sigma2 = mean_rv up to the first available row;
    after each AVAILABLE row t, sigma2 <- LAMBDA sigma2 + (1 - LAMBDA) RV(t); a counts = 0 row gets the current sigma2
    and does not update it. Both draw one (n, 288) block = rows in order, 288 returns each (A7.7).
    har=dict(a, b, s2): A7.3 log-HAR, draws one (n, 289) block = rows in order, [e, 288 returns] each (A7.7 order).
    A row with >= W_M available rows before it: ln sigma2 = a + b_d' x_d + b_w x_w + b_m x_m + e, e = sqrt(s2) z,
    x from the AVAILABLE simulated RV before it, as har_rows defines them; otherwise sigma2 = mean_rv (A7.3 start; its e
    is drawn and unused). Ladder, A8.1 shifted kink (replaces A7.8's b_d +- delta / 2): the term b_d x_d becomes
    b_d x_d - delta (x_d - c) when x_d <= c (slope b_d above c, b_d - delta at or below; c = A7.8 threshold).
    Returns rv (n,)."""
    counts = np.asarray(counts, dtype=bool)
    n = len(counts)
    if not (np.isfinite(mean_rv) and mean_rv > 0):
        raise ValueError(f"mean_rv = {mean_rv}")
    if har is None:
        z = rng.standard_normal((n, N_INT))
        chi = np.einsum("ij,ij->i", z, z) / N_INT
        if not ewma:
            return mean_rv * chi
        rv, s2 = np.empty(n), float(mean_rv)
        for i in range(n):
            rv[i] = s2 * chi[i]
            if counts[i]:
                s2 = LAMBDA * s2 + (1.0 - LAMBDA) * rv[i]
        return rv
    if ewma:
        raise ValueError("ewma and har are exclusive")
    b = np.asarray(har["b"], dtype=float)
    check_stationary(b)
    if delta != 0.0 and c is None:
        raise ValueError("ladder needs the threshold c (A7.8)")
    z = rng.standard_normal((n, 1 + N_INT))
    e = np.sqrt(har["s2"]) * z[:, 0]
    chi = np.einsum("ij,ij->i", z[:, 1:], z[:, 1:]) / N_INT
    rv = np.empty(n)
    av = np.empty(n)                           # available simulated RV, in order
    na = 0
    for i in range(n):
        if na >= W_M:
            xd = np.log(av[na - 1])
            xw = np.log(av[na - W_W:na].mean())
            xm = np.log(av[na - W_M:na].mean())
            kink = delta * (xd - c) if (delta != 0.0 and xd <= c) else 0.0
            s2 = np.exp(har["a"] + b[0] * xd - kink + b[1] * xw + b[2] * xm + e[i])
        else:
            s2 = mean_rv
        rv[i] = s2 * chi[i]
        if counts[i]:
            av[na] = rv[i]
            na += 1
    return rv


def simulate_path(rng, calendars, params, arm, delta=0.0):
    """One control path, all markets (A7.4: independent shocks; markets in sorted order, A7.7). calendars:
    {market: (ymd, counts)} from read_calendar; params: the A7.5 calibration {"mean_rv": {m}, "a": {m}, "b": [3],
    "s2", "c": {m}}. arm: "null" | "har" | "ladder" (delta from DELTAS). Each market's rows pass through the unchanged
    available() with the real counts flag (A7.1). Returns {market: (ymd, rv)} AVAILABLE series, ready for expanding()."""
    if arm not in ARMS:
        raise ValueError(f"arm {arm!r}")
    if (arm == "ladder") != (delta != 0.0):
        raise ValueError(f"arm {arm!r} with delta {delta}")
    out = {}
    for m in sorted(calendars):
        ymd, counts = calendars[m]
        har = None if arm == "null" else dict(a=params["a"][m], b=params["b"], s2=params["s2"])
        c = params["c"][m] if arm == "ladder" else None
        rv = simulate_market(rng, counts, params["mean_rv"][m], har, delta, c, ewma=(arm == "null"))
        out[m] = available(ymd, counts, rv)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("data", help="build daily RV for the 4 dev markets + data report (A1.5)")
    d.add_argument("--history", default="C:/Zorro/History")
    d.add_argument("--btc", default="data/crypto/binance_btcusdt_5m")
    d.add_argument("--out", default="analysis/vol1/results")
    d.add_argument("--markets", nargs="+", default=list(MARKETS), choices=MARKETS + CONFIRMATION)
    d.add_argument("--freeze-hash", default=None, help="required for a confirmation market (§12, A13.2)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    report = {}
    for m in a.markets:
        rows, rep = build(m, a.history, a.btc, freeze_hash=a.freeze_hash)
        rep["csv_sha256"] = write_rows(rows, os.path.join(a.out, f"VOL1_RV_{m}.csv"))
        report[m] = rep
        print(f"{m}: days {rep['days_built']}, counted {rep['days_counted']}, dropped {rep['days_dropped_9_5']}, "
              f"stale {len(rep['stale_reference'])}, folded {len(rep['folded_days'])}, missing {len(rep['missing_days'])}, "
              f"{rep['first_day']}..{rep['last_day']}")
    with open(os.path.join(a.out, "VOL1_data_report.json"), "w", newline="\n") as f:
        json.dump(report, f, indent=1)


if __name__ == "__main__":
    main()
