"""VOL1 Stage C: the one real run on the 4 dev markets (criteria §5-§10, §13 + Amendments 1-12; A12.1 order, A12.2 guards).
Labels: (a) source states, (b) measurable, (c) inference.

Order (A12.1): B1, B2, H by the expanding window (§5) -> align (A3.1) -> better benchmark (A3.2) -> G1 = H vs it
(§9, §10: 10,000 draws, fresh default_rng(20261130), A3.5 / A6.1 block length). **T is fitted only if G1 passes**; then T
joins the aligned rows and G2 = T vs H runs the same way. If G1 fails no T forecast exists and G2 is "not reached".
Guards (A12.2, each seen to fire in tools/tests/test_vol1_real.py):
  1. RV CSV sha256 prefixes = data run 2 (as A7.5);
  2. the prediction record (--record) is tracked by git with no uncommitted change; its sha256 + HEAD are written to the
     header. Also checked (stricter than A12.2's text, handoff item 14 "code ... committed"): tools/vol1.py and
     tools/vol1_real.py tracked and unmodified;
  3. the output JSON must not exist (no silent second run).
Single process; xgboost nthread = 1 (A2.6).

Usage (repo root):
  python tools/vol1_real.py run --record analysis/vol1/VOL1_real_run_prediction.md
  python tools/vol1_real.py confirm --record analysis/vol1/VOL1_confirm_run_prediction.md      # Stage D, C1 (once)

C1 (criteria §12, Amendment 13 A13.1-A13.5, 14, 15): the frozen H = the 22 yearly fits stored in VOL1_real_run.json (sha256
checked), each major's level from its own past only (F-b, confirm_level); B1, B2 on the majors; better benchmark chosen on
them (A3.2); C1 = H vs it, 10,000 draws, fresh default_rng(20261130), own L; pass iff p < 0.05 and Dbar_m < 0 on >= 4
markets (A13.4: 4 of 5, or 4 of 4 if one major had too few days; fewer than 4 usable majors: no run). Guards as A12.2:
output must not exist, record + code committed, RV CSV hashes = the confirmation data run (attempt 2), FREEZE_HASH passed.
"""
import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vol1 as V  # noqa: E402
import vol1_controls as C  # noqa: E402

RES = C.RES
OUT_JSON = os.path.join(RES, "VOL1_real_run.json")
OUT_CSV = os.path.join(RES, "VOL1_real_forecasts.csv")
CODE = ("tools/vol1.py", "tools/vol1_real.py")
QUANTILES = (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)
CONF_RES = os.path.join(RES, "confirm")
CONF_JSON = os.path.join(CONF_RES, "VOL1_confirm_run.json")
CONF_CSV = os.path.join(CONF_RES, "VOL1_confirm_forecasts.csv")
FROZEN_SHA = "5a2e582440b8ae40863d78f82f80f0a8f61e193532557eb6df91fba897418555"   # A13.1: VOL1_real_run.json (9ec5796)
CONF_SHA = {"GBPUSD": "52187bc0dc5970f5", "USDJPY": "9ca53516e5896b6d", "USDCHF": "66aee045326ac37f",
            "USDCAD": "5f26c1f3ed2aee18", "NZDUSD": "caa6495d38cfdc15"}         # confirmation data attempt 2 (A13.3)
C1_AGREE = 4                   # A13.4: Dbar_m < 0 on >= 4 markets (4 of 5; 4 of 4 if one major is left out)


# ---- guards (A12.2) ---------------------------------------------------------------------------------------------------
def load_dev(res=RES, expect=C.CSV_SHA):
    """Guard 1: each VOL1_RV_<m>.csv's sha256 must start with its data run 2 prefix (a mismatch raises before anything
    is read). Returns ({m: available (ymd, rv)}, {m: sha256})."""
    series, shas = {}, {}
    for m in sorted(expect):
        p = os.path.join(res, f"VOL1_RV_{m}.csv")
        shas[m] = C.sha_file(p)
        if not shas[m].startswith(expect[m]):
            raise ValueError(f"A12.2 guard 1: {p} sha256 {shas[m][:16]} != data run 2 {expect[m]}")
        series[m] = V.available(*V.load_rv(p))
    return series, shas


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def check_committed(path):
    """Guard 2: `path` tracked by git and identical to HEAD (no staged or unstaged change). Returns (sha256, HEAD)."""
    d, name = os.path.split(os.path.abspath(path))
    if not os.path.isfile(path):
        raise FileNotFoundError(f"A12.2 guard 2: {path} does not exist")
    if _git(d, "ls-files", "--error-unmatch", name).returncode != 0:
        raise PermissionError(f"A12.2 guard 2: {path} is not tracked by git (commit it before the run)")
    st = _git(d, "status", "--porcelain", "--", name)
    if st.returncode != 0 or st.stdout.strip():
        raise PermissionError(f"A12.2 guard 2: {path} has uncommitted changes ({st.stdout.strip() or st.stderr.strip()})")
    head = _git(d, "rev-parse", "HEAD").stdout.strip()
    return C.sha_file(path), head


def check_fresh(path):
    """Guard 3: the output must not exist (A12.2: no silent second run)."""
    if os.path.exists(path):
        raise FileExistsError(f"A12.2 guard 3: {path} exists; the real run is done once (a rerun needs an amendment)")


# ---- the run (pure on the series; A12.1 order) ------------------------------------------------------------------------
def _gate(al, A, B, cfg):
    """§9 / §10 for A vs B with the real-run settings: fresh default_rng(BOOT_SEED) (A3.6), cfg draws, own L (A3.5)."""
    r = V.bootstrap_p(al, A, B, draws=cfg["draws"], seed=V.BOOT_SEED, pw=cfg["pw"])
    d = V.decide(r["p"], r["Dbar"])
    ds = r.pop("Dstar")
    r.update(d, Dstar_q={str(q): float(np.nanquantile(ds, q)) for q in QUANTILES},
             Dstar_centred_le_D=int(np.sum(ds - r["D"] <= r["D"])))
    return r


def _h_fits(fits):
    return [dict(year=f["year"], n_train=f["n_train"], n_fc=f["n_fc"], last_train_t1=f["last_train_t1"],
                 a=f["fit"]["a"], b=[float(v) for v in f["fit"]["b"]], s2=float(f["fit"]["s2"]), n=f["fit"]["n"])
            for f in fits]


def _t_fits(fits):
    keep = ("depth", "eta", "trees", "s2", "val_qlike", "val_rows", "val_scored", "left_out", "settings", "means",
            "xgboost")
    return [dict(year=f["year"], n_train=f["n_train"], n_fc=f["n_fc"], last_train_t1=f["last_train_t1"],
                 **{k: f["fit"][k] for k in keep if k in f["fit"]}) for f in fits]


def real_run(series, cfg, log=print):
    """A12.1: returns (result dict, al). cfg = dict(fit_T, forecast_T, pw, draws). fit_T is called only if G1 passes."""
    t0 = time.time()
    R_H, fits_H = V.expanding(series, V.fit_H, V.forecast_H)
    al = V.align(series, {"H": R_H})
    bench, bench_pooled = V.better_benchmark(al)
    g1 = _gate(al, "H", bench, cfg)
    log(f"G1: H vs {bench}: D {g1['D']:+.6f} ({g1['pct']:+.2f}%), p {g1['p']:.4f}, L {g1['L']}, "
        f"agree {g1['agree']}/{g1['markets']} -> {'PASS' if g1['passed'] else 'FAIL'}  [{time.time() - t0:.0f} s]")
    res = dict(bench=bench, bench_pooled=bench_pooled, G1=g1, G2="not reached (A12.1: G1 failed)", H_fits=_h_fits(fits_H),
               T_fits="not reached (A12.1: G1 failed)")
    if g1["passed"]:
        R_T, fits_T = V.expanding(series, cfg["fit_T"], cfg["forecast_T"])
        al = V.align(series, {"H": R_H, "T": R_T})
        g2 = _gate(al, "T", "H", cfg)
        log(f"G2: T vs H: D {g2['D']:+.6f} ({g2['pct']:+.2f}%), p {g2['p']:.4f}, L {g2['L']}, "
            f"agree {g2['agree']}/{g2['markets']} -> {'PASS' if g2['passed'] else 'FAIL'}  [{time.time() - t0:.0f} s]")
        res.update(G2=g2, T_fits=_t_fits(fits_T))
    res.update(mean_qlike=V.mean_qlike(al), mean_ratio=V.mean_ratio(al),
               rows={m: dict(n=len(a["k"]), first_t1=int(a["t1"][0]), last_t1=int(a["t1"][-1])) for m, a in al.items()},
               seconds=round(time.time() - t0, 1))
    return res, al


# ---- C1: the confirmation run (§12, Amendment 13) ------------------------------------------------------------------------
def load_frozen(path=OUT_JSON, expect=FROZEN_SHA):
    """A13.1: the frozen H = run 1's yearly fits, read (not refitted) from the committed JSON; sha256 must match.
    Returns expanding()-style records [dict(year, fit=dict(a, b (array), s2))]."""
    sha = C.sha_file(path)
    if sha != expect:
        raise ValueError(f"A13.1: {path} sha256 {sha[:16]} != frozen {expect[:16]}")
    with open(path) as f:
        fits = json.load(f)["H_fits"]
    return [dict(year=int(r["year"]), fit=dict(a=dict(r["a"]), b=np.array(r["b"], dtype=float), s2=float(r["s2"])))
            for r in fits]


def usable(series, first_k=V.FIRST_K):
    """A13.4: a major with fewer than first_k + 1 available days has no forecast row and is left out."""
    keep = {m: s for m, s in series.items() if len(s[1]) > first_k}
    return keep, sorted(set(series) - set(keep))


def decide_c1(p, Dbar):
    """A13.4: pass iff p < 0.05 and Dbar_m < 0 on >= 4 markets; 4 or 5 markets only (fewer: no C1 run, raise)."""
    n = len(Dbar)
    if n not in (4, 5):
        raise ValueError(f"A13.4: {n} usable majors; C1 needs 4 or 5 (K-b revisited by amendment)")
    agree = int(sum(v < 0 for v in Dbar.values()))
    return dict(passed=bool(p < V.ALPHA and agree >= C1_AGREE), p=float(p), agree=agree, need=C1_AGREE, markets=n)


def confirm_run(series, dev_fits, cfg, freeze_hash, log=print):
    """A13.1-A13.5: F-b forecasts of H on the majors, B1 / B2 on the majors, better benchmark chosen on them, C1 gate.
    Returns (result, al)."""
    t0 = time.time()
    series, left_out = usable(series)
    R_H, levels = V.confirm_forecasts(dev_fits, series, "H", freeze_hash=freeze_hash)
    al = V.align(series, {"H": R_H})
    bench, bench_pooled = V.better_benchmark(al)
    r = V.bootstrap_p(al, "H", bench, draws=cfg["draws"], seed=V.BOOT_SEED, pw=cfg["pw"])
    ds = r.pop("Dstar")
    r.update(decide_c1(r["p"], r["Dbar"]), Dstar_q={str(q): float(np.nanquantile(ds, q)) for q in QUANTILES})
    log(f"C1: H (F-b) vs {bench}: D {r['D']:+.6f} ({r['pct']:+.2f}%), p {r['p']:.4f}, L {r['L']}, "
        f"agree {r['agree']}/{r['markets']} (need {r['need']}) -> {'PASS' if r['passed'] else 'FAIL'}  [{time.time() - t0:.0f} s]")
    res = dict(bench=bench, bench_pooled=bench_pooled, C1=r, left_out=left_out, levels=levels,
               mean_qlike=V.mean_qlike(al), mean_ratio=V.mean_ratio(al),
               rows={m: dict(n=len(a["k"]), first_t1=int(a["t1"][0]), last_t1=int(a["t1"][-1])) for m, a in al.items()},
               seconds=round(time.time() - t0, 1))
    return res, al


# ---- outputs -------------------------------------------------------------------------------------------------------------
def _js(o):
    if isinstance(o, dict):
        return {str(k): _js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_js(v) for v in o]
    if isinstance(o, np.ndarray):
        return [_js(v) for v in o.tolist()]
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    return o


def write_forecasts(al, path):
    """One row per market and A3.1 date: market, t1, rv, then F_<model> and Q_<model> for every model in al (B1, B2, H
    [, T]). repr floats (round-trip exact). Returns sha256."""
    models = list(next(iter(al.values()))["F"])
    with open(path, "w", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["market", "t1", "rv"] + [f"F_{n}" for n in models] + [f"Q_{n}" for n in models])
        for m in sorted(al):
            a = al[m]
            for i in range(len(a["k"])):
                w.writerow([m, int(a["t1"][i]), repr(float(a["rv"][i]))] + [repr(float(a["F"][n][i])) for n in models]
                           + [repr(float(a["Q"][n][i])) for n in models])
    return C.sha_file(path)


def versions():
    out = dict(python=platform.python_version(), numpy=np.__version__)
    for mod in ("xgboost", "arch"):
        try:
            out[mod] = __import__(mod).__version__
        except ImportError:
            out[mod] = None
    return out


def real_cfg():
    return dict(fit_T=V.fit_T, forecast_T=V.forecast_T, pw=None, draws=V.BOOT_DRAWS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--record", required=True, help="the committed real-run prediction record (A12.2 guard 2)")
    c = sub.add_parser("confirm")
    c.add_argument("--record", required=True, help="the committed C1 prediction record (A13.5)")
    a = ap.parse_args(argv)
    if a.cmd == "confirm":
        return main_confirm(a)
    check_fresh(OUT_JSON)                                                 # guard 3
    check_fresh(OUT_CSV)
    rec_sha, head = check_committed(a.record)                             # guard 2
    code = {p: check_committed(p)[0] for p in CODE}
    series, shas = load_dev()                                             # guard 1
    header = dict(record=a.record.replace("\\", "/"), record_sha256=rec_sha, head=head, code_sha256=code,
                  csv_sha256=shas, draws=V.BOOT_DRAWS, boot_seed=V.BOOT_SEED, first_k=V.FIRST_K, tree_cap=V.TREE_CAP,
                  patience=V.PATIENCE, grid=[list(g) for g in V.GRID], versions=versions(),
                  started=time.strftime("%Y-%m-%d %H:%M:%S"))
    res, al = real_run(series, real_cfg())
    res["forecasts_csv"] = dict(path=OUT_CSV.replace("\\", "/"), sha256=write_forecasts(al, OUT_CSV))
    with open(OUT_JSON, "w", newline="\n") as f:
        json.dump(_js(dict(header=header, **res)), f, indent=1)
    print(f"written {OUT_JSON} sha256 {C.sha_file(OUT_JSON)}")
    print(f"written {OUT_CSV} sha256 {res['forecasts_csv']['sha256']}")


def main_confirm(a):
    """A13.5: guards first (output, record + code committed, frozen JSON, confirmation CSVs), then the one C1 run."""
    check_fresh(CONF_JSON)
    check_fresh(CONF_CSV)
    rec_sha, head = check_committed(a.record)
    code = {p: check_committed(p)[0] for p in CODE + ("tools/r1_data.py",)}
    dev_fits = load_frozen()
    series, shas = load_dev(CONF_RES, CONF_SHA)
    header = dict(record=a.record.replace("\\", "/"), record_sha256=rec_sha, head=head, code_sha256=code,
                  frozen_json_sha256=FROZEN_SHA, freeze_hash=V.FREEZE_HASH, csv_sha256=shas, draws=V.BOOT_DRAWS,
                  boot_seed=V.BOOT_SEED, first_k=V.FIRST_K, agree_needed=C1_AGREE, versions=versions(),
                  started=time.strftime("%Y-%m-%d %H:%M:%S"))
    res, al = confirm_run(series, dev_fits, real_cfg(), V.FREEZE_HASH)
    res["forecasts_csv"] = dict(path=CONF_CSV.replace("\\", "/"), sha256=write_forecasts(al, CONF_CSV))
    with open(CONF_JSON, "w", newline="\n") as f:
        json.dump(_js(dict(header=header, **res)), f, indent=1)
    print(f"written {CONF_JSON} sha256 {C.sha_file(CONF_JSON)}")
    print(f"written {CONF_CSV} sha256 {res['forecasts_csv']['sha256']}")


if __name__ == "__main__":
    main()
