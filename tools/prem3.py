"""PREM3 (docs/preregistration/PREM3_VolRegime_Criteria.md): directional memory inside volatility regimes, 4 dev markets.

Usage (repo root):
  python tools/prem3.py k4       <zorro_data_dir> <history_dir> <btc_zip_dir>
  python tools/prem3.py null     <fx|btc> <zorro_data_dir> <history_dir> <btc_zip_dir> <out.csv>     random-sign, 2,000 draws
  python tools/prem3.py stochvol <fx|btc> <zorro_data_dir> <history_dir> <btc_zip_dir> <out.csv>     information row
  python tools/prem3.py pc       <fx|btc> <zorro_data_dir> <history_dir> <btc_zip_dir> <null.csv> <out.csv>
  python tools/prem3.py pc-ext   <fx|btc> ... same arguments as pc (Amendment 2 ladders; seed 20261214)
  python tools/prem3.py cancel   <fx|btc> <zorro_data_dir> <history_dir> <btc_zip_dir> <null.csv> <pc.csv[+ext]>
                                 <prem12_null.csv> <sha_prefixes: prem3 null, pc file(s), prem12 null> <out.csv>
  python tools/prem3.py read     <zorro_data_dir> <history_dir> <btc_zip_dir> <files.txt> <out.md>
files.txt: lines "<role> <path> <sha256 prefix>", roles fx_null fx_sv fx_pc btc_null btc_sv btc_pc fx_cancel btc_cancel
(several fx_pc / btc_pc lines allowed: base + extension).
Data: FX as tools/prem1.py (PREM1), BTC as tools/prem2.py (PREM2). Real labelled VRs are computed only by `read` (K5).
Regime labels use |r| only (decision 1), so they are not VRs and may be computed before the read.
"""
import bisect
import csv
import hashlib
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prem1 as P1  # noqa: E402
import prem2 as P2  # noqa: E402

# ---- pre-registered constants ----------------------------------------------------------------------------------------
Q_DAYS = (2, 5, 10, 20, 40)                                  # decision 3 (H-b)
BPD = {"fx": 1, "btc": 6}                                    # bars per day (FX trading days, BTC calendar days)
QS = {f: tuple(q * BPD[f] for q in Q_DAYS) for f in BPD}     # FX 2..40, BTC 12..240
VOL_N = {"fx": 20, "btc": 120}                               # decision 1: 20-day RMS
MED_N = {"fx": 252, "btc": 2190}                             # decision 1: 1-year trailing median (A1.2)
MOM_N = VOL_N                                                # decision 6: momentum over the previous 20 days
FX_PAIRS = P1.PAIRS
REG = ("H", "L")                                             # regime codes 1, 0; -1 = no label (warm-up)
PARTS = ("all", "t1", "t2", "t3")
N_NULL = 2000                                                # decision 5
N_PC = 200
BAR_PCT = 97.5                                               # decision 4: family-wise 5%, two families
SEED_NULL = 20261211
SEED_SV = 20261212
SEED_PC = 20261213
SEED_PC_EXT = 20261214
SEED_CANCEL = 20261215                                       # Amendment 1 A1.5
LADDER = {"ar1": (0.02, 0.03, 0.05, 0.08, 0.12), "mom": (0.10, 0.20, 0.30, 0.40, 0.60)}
LADDER_EXT = {"fx": {"mom": (0.80, 1.00)},                  # Amendment 2 A2.1 (2026-11-29), before the read
              "btc": {"ar1": (0.16, 0.20, 0.25, 0.30), "mom": (0.80, 1.00, 1.20)}}
EXPLOSIVE = 1.0                                              # A2.2: +kappa >= 1.0 momentum rows never count


# ---- data (carried from PREM1 / PREM2) -------------------------------------------------------------------------------
def load_family(fam, zdata, history, zip_dir):
    """{series name: returns r} in the family's fixed order."""
    if fam == "fx":
        d = P1.load_all(zdata, history)
        return {p: d[p]["r"] for p in FX_PAIRS}
    return {"BTCUSDT": P2.returns_from(P2.load_bars(zip_dir))}


def demean(r):
    r = np.asarray(r, dtype=float)
    return r - r.mean()


# ---- regime labels (decision 1, A1.2, A1.3) --------------------------------------------------------------------------
def rolling_median(x, w):
    """Median of x[i-w+1..i] for i >= w-1 (nan before and wherever the window holds a nan); even w: mean of middle two."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    win, srt = [], []
    for i, v in enumerate(x):
        win.append(v)
        if not np.isnan(v):
            bisect.insort(srt, v)
        if len(win) > w:
            old = win.pop(0)
            if not np.isnan(old):
                del srt[bisect.bisect_left(srt, old)]
        if len(win) == w and len(srt) == w:
            k = w // 2
            out[i] = srt[k] if w % 2 else 0.5 * (srt[k - 1] + srt[k])
    return out


def sigma(x, n):
    """Trailing RMS over the n returns ending at i (nan for i < n-1). x is used as given (A1: no de-meaning here)."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    # direct window sums (no running cumsum): no rounding drift over long series, exact ties stay ties
    out[n - 1:] = np.sqrt(np.lib.stride_tricks.sliding_window_view(x * x, n).sum(axis=1) / n)
    return out


def labels(x, fam):
    """Label known at the close of return i: 1 = H (sigma_i > its trailing median), 0 = L, -1 = none (warm-up)."""
    s = sigma(x, VOL_N[fam])
    med = rolling_median(s, MED_N[fam])
    lab = np.full(len(s), -1, dtype=np.int8)
    ok = ~np.isnan(med)
    lab[ok] = (s[ok] > med[ok]).astype(np.int8)
    return lab


# ---- statistic (decision 2, A-1) ------------------------------------------------------------------------------------
def window_start_labels(lab, n, q):
    """Label of each window start t = 0..n-q: the label at t-1 (-1 for t = 0 or an unlabelled t-1)."""
    return np.concatenate([[-1], lab[: n - q]])


def vr_regime(x, lab, qs, lo=0, hi=None):
    """(2, nq): VR_R(q) = sum S_t^2 / sum (r_t^2 + .. + r_{t+q-1}^2) over windows starting in R, start t in [lo, hi).
    x is de-meaned over the whole series first (as PREM1 / PREM2); labels are the series' labels (len n)."""
    e = demean(x)
    n = len(e)
    hi = n if hi is None else hi
    c1 = np.concatenate([[0.0], np.cumsum(e)])
    c2 = np.concatenate([[0.0], np.cumsum(e * e)])
    out = np.full((2, len(qs)), np.nan)
    for j, q in enumerate(qs):
        S = c1[q:] - c1[:-q]                  # S_t, t = 0..n-q
        V = c2[q:] - c2[:-q]
        L = window_start_labels(lab, n, q)
        t = np.arange(n - q + 1)
        inr = (t >= lo) & (t < hi)
        for k, code in enumerate((1, 0)):
            m = inr & (L == code)
            den = V[m].sum()
            out[k, j] = (S[m] ** 2).sum() / den if den > 0 else np.nan
    return out


def vr_regime_parts(x, lab, qs):
    """(2, 4, nq): regimes H, L x parts all, t1, t2, t3 (a window belongs to the third its start falls in)."""
    n = len(x)
    parts = [vr_regime(x, lab, qs)] + [vr_regime(x, lab, qs, a, b) for a, b in P2.third_bounds(n)]
    return np.stack(parts, axis=1)


def vr_all_windows(x, q):
    """Unlabelled A-1 (every window) for the known-answer check (K3 / U1)."""
    e = demean(x)
    c1 = np.concatenate([[0.0], np.cumsum(e)])
    c2 = np.concatenate([[0.0], np.cumsum(e * e)])
    return ((c1[q:] - c1[:-q]) ** 2).sum() / (c2[q:] - c2[:-q]).sum()


def lm_from_a1(x, q):
    """PREM1's Lo-MacKinlay VR rebuilt from the A-1 numerator and the known factor (U1): exact algebra, not a fit."""
    e = demean(x)
    n = len(e)
    c1 = np.concatenate([[0.0], np.cumsum(e)])
    c2 = np.concatenate([[0.0], np.cumsum(e * e)])
    num = ((c1[q:] - c1[:-q]) ** 2).sum()
    den_a1 = (c2[q:] - c2[:-q]).sum()
    a1 = num / den_a1
    sa2 = (e * e).sum() / (n - 1)
    m = q * (n - q + 1) * (1 - q / n)
    return a1 * den_a1 / (m * sa2)


# ---- family statistic and flags (decisions 4, 5) --------------------------------------------------------------------
def family_D(v):
    """v: (n_series, 2, 4, nq) VRs -> D (2, 4, nq) = mean over series of VR - 1 (FX pooled; BTC: its own VR - 1)."""
    return (np.asarray(v) - 1.0).mean(axis=0)


def null_stats(Dn):
    """Dn: (draws, 2, 4, nq). Standardise on the 'all' part per (R, q); M = max |z| over the 10; bar = 97.5th pct."""
    A = Dn[:, :, 0, :]
    m, s = A.mean(axis=0), A.std(axis=0, ddof=1)
    M = np.abs((A - m) / s).reshape(len(A), -1).max(axis=1)
    return m, s, M, float(np.percentile(M, BAR_PCT))


def flags(v, m, s, bar, want=None):
    """v: (n_series, 2, 4, nq). Returns z (2, nq) and lists of (R, q idx) flagged / blocked with a reason.
    Flag: |z| > bar, sign of D on >= 2 of 3 series (FX only), sign of D_k in >= 2 of 3 thirds; want = {R: sign} filter."""
    v = np.asarray(v)
    D = family_D(v)
    z = (D[:, 0, :] - m) / s
    fl, blk = [], []
    for R in range(2):
        for j in range(z.shape[1]):
            if abs(z[R, j]) <= bar:
                continue
            sg = np.sign(D[R, 0, j])
            why = []
            if len(v) > 1 and (np.sign(v[:, R, 0, j] - 1.0) == sg).sum() < 2:
                why.append("pair")
            if sg == 0 or (np.sign(D[R, 1:, j]) == sg).sum() < 2:
                why.append("episode")
            if why:
                blk.append((R, j, "+".join(why)))
                continue
            if want is not None and want.get(R) != sg:
                continue
            fl.append((R, j))
    return z, fl, blk


# ---- planting (decision 6, A1.1) ------------------------------------------------------------------------------------
def coef_by_label(lab, cR):
    """Per-return coefficient from the label at t-1: cR = {code: coefficient}; 0 where unlabelled or not listed."""
    lab_prev = np.concatenate([[-1], lab[:-1]])
    c = np.zeros(len(lab))
    for code, v in cR.items():
        c[lab_prev == code] = v
    return c


def plant_ar1_regime(rs, c):
    """x_t = c_t x_{t-1} + r*_t (x_{-1} = 0); c (n,) from coef_by_label. rs (draws, n) or (n,)."""
    rs = np.asarray(rs, dtype=float)
    x = np.empty_like(rs)
    prev = np.zeros(rs.shape[:-1])
    for t in range(rs.shape[-1]):
        prev = c[t] * prev + rs[..., t]
        x[..., t] = prev
    return x


def plant_mom_regime(rs, c, L):
    """x_t = r*_t + c_t mean(x_{t-1}..x_{t-L}) from t = L on, x_t = r*_t before."""
    rs = np.asarray(rs, dtype=float)
    x = rs.copy()
    run = x[..., :L].sum(axis=-1)
    for t in range(L, rs.shape[-1]):
        x[..., t] = rs[..., t] + c[t] * run / L
        run = run + x[..., t] - x[..., t - L]
    return x


def plant(kind, rs, c, fam):
    return plant_ar1_regime(rs, c) if kind == "ar1" else plant_mom_regime(rs, c, MOM_N[fam])


# ---- runs ------------------------------------------------------------------------------------------------------------
FIELDS = ["draw", "series", "regime", "part"]


def _fields(fam):
    return FIELDS + [f"vr{q}" for q in QS[fam]]


def _write_v(w, d, names, v):
    for i, nm in enumerate(names):
        for R in range(2):
            for k, part in enumerate(PARTS):
                w.writerow([d, nm, REG[R], part] + [f"{x:.12f}" for x in v[i, R, k]])


def read_v(path, fam):
    t, names = {}, []
    for row in csv.DictReader(open(path, encoding="utf-8")):
        if row["series"] not in names:
            names.append(row["series"])
        t[(int(row["draw"]), row["series"], row["regime"], row["part"])] = [float(row[f"vr{q}"]) for q in QS[fam]]
    draws = sorted({k[0] for k in t})
    return np.array([[[[t[(d, nm, R, p)] for p in PARTS] for R in REG] for nm in names] for d in draws])


def real_labels(data, fam):
    return {nm: labels(demean(r), fam) for nm, r in data.items()}


def run_null(fam, zdata, history, zip_dir, out):
    data = load_family(fam, zdata, history, zip_dir)
    labs = real_labels(data, fam)
    rng = np.random.default_rng(SEED_NULL)
    with open(out, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(_fields(fam))
        for d in range(N_NULL):
            v = np.array([vr_regime_parts(P1.sign_surrogate(data[nm], rng), labs[nm], QS[fam]) for nm in data])
            _write_v(w, d, list(data), v)
    print(fam, "null draws", N_NULL)


def run_stochvol(fam, zdata, history, zip_dir, out):
    data = load_family(fam, zdata, history, zip_dir)
    rng = np.random.default_rng(SEED_SV)
    par = {nm: P1.stochvol_params(data[nm], rng) for nm in data}
    print(fam, "stochvol params (H_vol, s):", par)
    with open(out, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(_fields(fam))
        for d in range(N_NULL):
            vs = []
            for nm in data:
                x = P1.stochvol_surrogate(data[nm], *par[nm], rng)
                vs.append(vr_regime_parts(x, labels(x, fam), QS[fam]))       # labels recomputed (decision 5)
            _write_v(w, d, list(data), np.array(vs))
    print(fam, "stochvol draws", N_NULL)


def _planted_v(fam, data, labs, kind, cR, rng):
    """(N_PC, n_series, 2, 4, nq) for one level: plant on r* with r*'s labels (A1.1), score with labels recomputed on x."""
    out = np.empty((N_PC, len(data), 2, 4, len(QS[fam])))
    for i, nm in enumerate(data):
        rs = P1.sign_surrogates(data[nm], rng, N_PC)
        x = plant(kind, rs, coef_by_label(labs[nm], cR), fam)
        for d in range(N_PC):
            out[d, i] = vr_regime_parts(x[d], labels(x[d], fam), QS[fam])
    return out


def run_pc(fam, zdata, history, zip_dir, null_path, out, ladder=None, seed=SEED_PC):
    ladder = LADDER if ladder is None else ladder
    data = load_family(fam, zdata, history, zip_dir)
    labs = real_labels(data, fam)
    m, s, _, bar = null_stats(family_D_draws(read_v(null_path, fam)))
    rng = np.random.default_rng(seed)
    qs = QS[fam]
    with open(out, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kind", "regime", "level", "draw", "flagged", "flagged_q", "other_flagged", "blocked"]
                   + [f"D{R}{q}" for R in REG for q in qs])
        for kind, levels in ladder.items():
            for R in range(2):
                for lv in levels:
                    for sign in (1, -1):
                        par = sign * lv
                        V = _planted_v(fam, data, labs, kind, {1 - R: par}, rng)      # R index 0 = H (code 1), 1 = L (code 0)
                        for d in range(N_PC):
                            z, fl, blk = flags(V[d], m, s, bar)
                            hit = [j for (RR, j) in fl if RR == R and np.sign(family_D(V[d])[R, 0, j]) == sign]
                            other = int(any(RR != R for (RR, _) in fl))
                            D = family_D(V[d])[:, 0, :]
                            w.writerow([kind, REG[R], f"{par:+.2f}", d, int(bool(hit)), ";".join(str(qs[j]) for j in hit),
                                        other, ";".join(f"{REG[a]}{qs[b]}:{c}" for a, b, c in blk)]
                                       + [f"{x:.9f}" for x in D.ravel()])
                        print(fam, kind, REG[R], lv, "done", flush=True)


def family_D_draws(vn):
    """vn: (draws, n_series, 2, 4, nq) -> (draws, 2, 4, nq)."""
    return (np.asarray(vn) - 1.0).mean(axis=1)


# ---- bounds and cancellation (decision 6, A1.6) ---------------------------------------------------------------------
def detection_table(pc_rows):
    acc = {}
    for row in pc_rows:
        acc.setdefault((row["kind"], row["regime"], float(row["level"])), []).append(int(row["flagged"]))
    return {k: float(np.mean(v)) for k, v in acc.items()}


def meaningful(kind, level):
    """A2.2: momentum rows with +kappa >= EXPLOSIVE are not meaningful (unit root / explosive)."""
    return not (kind == "mom" and level >= EXPLOSIVE)


def bound(rates, kind, regime, thr=0.9, signs=(1, -1)):
    """Smallest |level| detected >= thr for every sign in `signs`, using meaningful rows only (A2.2); None = unreached."""
    lvls = sorted({abs(k[2]) for k in rates if k[0] == kind and k[1] == regime})
    for lv in lvls:
        if all(meaningful(kind, sg * lv) and rates.get((kind, regime, sg * lv), 0) >= thr for sg in signs):
            return lv
    return None


def leakage(pc_rows, kind, regime, level):
    v = [int(r["other_flagged"]) for r in pc_rows
         if r["kind"] == kind and r["regime"] == regime and abs(float(r["level"])) == level]
    return float(np.mean(v)) if v else float("nan")


def cancel_kappa(rates):
    """A2.4: max(H trend-side bound, L reversal-side bound); None = not demonstrable (either unreached, or >= 1.0)."""
    b = [bound(rates, "mom", "H", signs=(1,)), bound(rates, "mom", "L", signs=(-1,))]
    if None in b or max(b) >= EXPLOSIVE:
        return None
    return max(b)


def cancel_pass(both, whole_history):
    """Decision 6 pass rule: PREM3 flags both regimes in >= 90% and the whole-history test in <= 20%."""
    return both >= 0.90 and whole_history <= 0.20


def whole_history_flagged(fam, x, prem12):
    """Any flag, any q, any sign, by PREM1 (FX: x = list of 3 series) / PREM2 (BTC) statistic and rule, unchanged."""
    if fam == "fx":
        m, s, _, bar = prem12
        _, fl = P1.flags(np.array([P1.vr_all(xi) for xi in x]), m, s, bar)
        return bool(fl)
    m, s, _, bar = prem12
    _, fl, _ = P2.flags(P2.vr_parts(x[0]), m, s, bar)
    return bool(fl)


def check_sha(paths, prefixes):
    if len(paths) != len(prefixes):
        raise SystemExit(f"{len(paths)} files, {len(prefixes)} sha prefixes")
    for path, sp in zip(paths, prefixes):
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if len(sp) < 16 or not h.startswith(sp):
            raise SystemExit("sha256 mismatch " + path)


def run_cancel(fam, zdata, history, zip_dir, null_path, pc_path, prem12_null, shas, out):
    pcs = pc_path.split("+")
    check_sha([null_path] + pcs + [prem12_null], shas.split(","))
    rows = [r for p in pcs for r in csv.DictReader(open(p, encoding="utf-8"))]
    k = cancel_kappa(detection_table(rows))
    if k is None:
        raise SystemExit("cancellation not demonstrable at this family's power (A2.4): record it; nothing to run")
    data = load_family(fam, zdata, history, zip_dir)
    labs = real_labels(data, fam)
    m, s, _, bar = null_stats(family_D_draws(read_v(null_path, fam)))
    prem12 = P1.null_stats(P1.read_vr(prem12_null)) if fam == "fx" else P2.null_stats(P2.read_parts(prem12_null))
    rng = np.random.default_rng(SEED_CANCEL)
    xs = []
    for nm in data:
        rs = P1.sign_surrogates(data[nm], rng, N_PC)
        xs.append(plant("mom", rs, coef_by_label(labs[nm], {1: +k, 0: -k}), fam))
    with open(out, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kappa", "draw", "prem3_both", "prem3_H_plus", "prem3_L_minus", "whole_history_flagged"])
        for d in range(N_PC):
            V = np.array([vr_regime_parts(xs[i][d], labels(xs[i][d], fam), QS[fam]) for i in range(len(xs))])
            _, fl, _ = flags(V, m, s, bar)
            D = family_D(V)
            hp = any(R == 0 and D[0, 0, j] > 0 for R, j in fl)
            lm = any(R == 1 and D[1, 0, j] < 0 for R, j in fl)
            wh = whole_history_flagged(fam, [xs[i][d] for i in range(len(xs))], prem12)
            w.writerow([f"{k:.2f}", d, int(hp and lm), int(hp), int(lm), int(wh)])
    print(fam, "cancellation kappa", k, "done")


# ---- K4 (data) -------------------------------------------------------------------------------------------------------
def k4(zdata, history, zip_dir):
    ok = P1.k3(zdata, history)
    ok = P2.k3(zip_dir) and ok
    for fam in ("fx", "btc"):
        data = load_family(fam, zdata, history, zip_dir)
        for nm, lab in real_labels(data, fam).items():
            n = len(lab)
            first = int(np.argmax(lab >= 0))
            print(f"{nm} returns {n} first labelled return {first} ({100 * (first + 1) / n:.1f}% warm-up incl. the t-1 shift)"
                  f"; H share of labelled returns {100 * (lab == 1).sum() / (lab >= 0).sum():.1f}%")
    # U1 on the real series: A-1 numerator + known factor vs PREM1 / PREM2's published (unlabelled) estimator (K5 allows it)
    worst = 0.0
    for fam, qs in (("fx", P1.QS), ("btc", P2.QS)):
        for nm, r in load_family(fam, zdata, history, zip_dir).items():
            worst = max([worst] + [abs(lm_from_a1(r, q) / P1.vr(r, q) - 1) for q in qs])
    u1 = worst <= 1e-10
    print(f"U1 known answer on the real series: max relative difference {worst:.2e} ({'PASS' if u1 else 'FAIL'} at 1e-10)")
    ok = ok and u1
    print("K4 PASS" if ok else "K4 FAIL")
    return ok


# ---- read ------------------------------------------------------------------------------------------------------------
def read_files_list(path):
    roles = {}
    for line in open(path, encoding="utf-8"):
        p = line.split()
        if p:
            roles.setdefault(p[0], []).append((p[1], p[2]))
    need = ("fx_null", "fx_sv", "fx_pc", "btc_null", "btc_sv", "btc_pc")       # *_cancel only when demonstrable (A2.4)
    miss = [r for r in need if r not in roles]
    if miss:
        raise SystemExit("files list misses " + ", ".join(miss))
    for r, lst in roles.items():
        for path, sp in lst:
            check_sha([path], [sp])
    return {r: [p for p, _ in lst] for r, lst in roles.items()}


def read(zdata, history, zip_dir, files_txt, out):
    if os.path.exists(out):
        raise SystemExit("refusing to overwrite " + out)
    F = read_files_list(files_txt)
    o = ["# PREM3 read 1 — directional memory inside volatility regimes, 4 dev markets", "",
         "Criteria: `docs/preregistration/PREM3_VolRegime_Criteria.md` (+ Amendment 1).", ""]
    for fam in ("fx", "btc"):
        qs = QS[fam]
        Dn = family_D_draws(read_v(F[f"{fam}_null"][0], fam))
        m, s, _, bar = null_stats(Dn)
        Ds = family_D_draws(read_v(F[f"{fam}_sv"][0], fam))
        ms, ss, _, bar_sv = null_stats(Ds)
        rows = [r for p in F[f"{fam}_pc"] for r in csv.DictReader(open(p, encoding="utf-8"))]
        rates = detection_table(rows)
        kc = cancel_kappa(rates)
        if kc is not None and f"{fam}_cancel" not in F:
            raise SystemExit(f"{fam}: cancellation is demonstrable (kappa {kc}) but no {fam}_cancel file was given")
        crow = list(csv.DictReader(open(F[f"{fam}_cancel"][0], encoding="utf-8"))) if kc is not None else None
        data = load_family(fam, zdata, history, zip_dir)
        labs = real_labels(data, fam)
        real = np.array([vr_regime_parts(data[k], labs[k], qs) for k in data])   # real labelled VRs: here only (K5)
        z, fl, blk = flags(real, m, s, bar)
        zs, fls, _ = flags(real, ms, ss, bar_sv)
        D = family_D(real)
        names = lambda lst: ", ".join(f"{REG[R]} q={qs[j]}" for R, j, *_ in lst) or "none"   # noqa: E731
        o += [f"## {fam.upper()} family ({', '.join(data)})", "",
              f"**Random-sign null (decisive):** bar (97.5th pct of max|z| over 10) **{bar:.3f}**. Real M = "
              f"**{np.abs(z).max():.3f}**. Flagged: **{names(fl)}**"
              + (" (regime attribution uncertain: leakage, A2.5)" if fl else "") + ". Blocked (|z| > bar, a sign rule fails): "
              f"**{', '.join(f'{REG[R]} q={qs[j]} ({c})' for R, j, c in blk) or 'none'}**.", "",
              "| regime | q (bars) | days | D (VR - 1) | null 2.5 / 50 / 97.5 | pct | z | third 1 / 2 / 3 | per series VR |",
              "|---|---|---|---|---|---|---|---|---|"]
        for R in range(2):
            for j, q in enumerate(qs):
                col = Dn[:, R, 0, j]
                lo, md, hi = np.percentile(col, [2.5, 50, 97.5])
                o.append(f"| {REG[R]} | {q} | {Q_DAYS[j]} | {D[R, 0, j]:+.4f} | {lo:+.4f} / {md:+.4f} / {hi:+.4f} | "
                         f"{100 * np.mean(col <= D[R, 0, j]):.1f}% | {z[R, j]:+.2f} | "
                         + " / ".join(f"{D[R, k, j]:+.4f}" for k in (1, 2, 3)) + " | "
                         + " / ".join(f"{real[i, R, 0, j]:.4f}" for i in range(len(data))) + " |")
        hshare = [100 * (labs[k] == 1).sum() / (labs[k] >= 0).sum() for k in data]
        warm = [100 * (int(np.argmax(labs[k] >= 0)) + 1) / len(labs[k]) for k in data]
        o += ["", f"H share of labelled returns: {' / '.join(f'{h:.1f}%' for h in hshare)}; warm-up: "
              f"{' / '.join(f'{w:.1f}%' for w in warm)} (U4, U5).",
              f"D_H(q) < D_L(q) at {int((D[0, 0] < D[1, 0]).sum())} of 5 horizons (U8).", "",
              f"**Stochvol (information):** bar {bar_sv:.3f}; real M {np.abs(zs).max():.3f}; flagged: {names(fls)}.", "",
              "**Positive control (flagged in the planted regime with the planted sign):**", "",
              "| kind | regime | level | rate (+) | rate (-) | leakage (other regime) |", "|---|---|---|---|---|---|"]
        for kind in LADDER:
            for R in REG:
                for lv in sorted({abs(k[2]) for k in rates if k[0] == kind and k[1] == R}):
                    plus = f"{rates.get((kind, R, lv), float('nan')):.3f}" + ("" if meaningful(kind, lv) else " (explosive, A2.2)")
                    o.append(f"| {kind} | {R} | {lv:.2f} | {plus} | "
                             f"{rates.get((kind, R, -lv), float('nan')):.3f} | {leakage(rows, kind, R, lv):.3f} |")
        top = lambda k, R: max(abs(x[2]) for x in rates if x[0] == k and x[1] == R)       # noqa: E731
        fmt = lambda b, k, R: f"{b}" if b is not None else f"> {top(k, R):.2f}"           # noqa: E731
        o += ["", "**Detection bounds (>= 90%; A2.2 / A2.3):** "
              + "; ".join(f"{k} {R}: both {fmt(bound(rates, k, R), k, R)}, trend (+) "
                          f"{fmt(bound(rates, k, R, signs=(1,)), k, R)}, reversal (-) "
                          f"{fmt(bound(rates, k, R, signs=(-1,)), k, R)}" for k in LADDER for R in REG) + ".", ""]
        if crow is None:
            o += ["**Cancellation check:** not demonstrable at this family's power (A2.4); a no-flag here is uninformative "
                  "about opposite-sign regime effects.", ""]
        else:
            both = float(np.mean([int(r['prem3_both']) for r in crow]))
            wh = float(np.mean([int(r['whole_history_flagged']) for r in crow]))
            ok = cancel_pass(both, wh)
            o += [f"**Cancellation check (kappa {crow[0]['kappa']}): {'PASS' if ok else 'FAIL'}.** PREM3 both regimes "
                  f"{both:.3f} (pass >= 0.90); whole-history test {wh:.3f} (pass <= 0.20)."
                  + ("" if ok else " Read under Amendment 3: a no-flag here is uninformative about opposite-sign regime "
                     "effects."), ""]
    o += ["Limitations (c): one history per market; the random-sign null assumes sign symmetry; memory below the bounds is "
          "invisible; regimes are one definition (R-a).", ""]
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(o))
    print("\n".join(o))


def main(argv):
    cmd, a = argv[:1], argv[1:]
    if cmd == ["k4"] and len(a) == 3:
        return 0 if k4(*a) else 1
    if a and a[0] not in BPD and cmd != ["read"]:
        print(__doc__); return 2
    if cmd == ["null"] and len(a) == 5:
        run_null(*a); return 0
    if cmd == ["stochvol"] and len(a) == 5:
        run_stochvol(*a); return 0
    if cmd == ["pc"] and len(a) == 6:
        run_pc(*a); return 0
    if cmd == ["pc-ext"] and len(a) == 6:
        if not LADDER_EXT.get(a[0]):
            raise SystemExit("no ladder extension registered (amendment first)")
        run_pc(*a, ladder=LADDER_EXT[a[0]], seed=SEED_PC_EXT); return 0
    if cmd == ["cancel"] and len(a) == 9:
        run_cancel(*a); return 0
    if cmd == ["read"] and len(a) == 5:
        read(*a); return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
