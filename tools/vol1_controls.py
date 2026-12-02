"""VOL1 step 4: control runner (criteria §11 + Amendments 7 aaa2f26, 8 efe53ab, 9 03df99e, 10) and the A7.5 calibration.
Labels: (a) source states, (b) measurable, (c) inference.

Run plan (A7.6, A7.7): arms in the order C-G1-null (index 0; EWMA truth, A9.1), log-HAR (1; shared by C-G1-power and C-G2-null), ladder
Delta 0.10 / 0.20 / 0.40 (2, 3, 4), then the A10.1 extension rung Delta 0.80 (5), appended on the same generator;
200 paths each = 1,200 paths. The main process simulates EVERY path in this order from
one default_rng(20261201) (A7.7), so the stream is the same however many workers run. Decision 8 (2026-12-01, user: as
recommended): the pipeline of each path (H, T, align, bootstraps) runs in a pool of worker processes (xgboost keeps
nthread = 1, A2.6); results are appended one JSON line per path, keyed (arm index, path), with a sha256 of the path's
simulated series; a rerun re-simulates, skips finished paths after checking their hash, and refuses a header mismatch.
Per path (A7.9): null -> G1; log-HAR -> G1 and G2 (G2 regardless of G1); ladder -> G2 only. Bootstrap: 2,000 draws (§11),
own generator default_rng([20261130, arm index, path, comparison]) (A7.7). Any exception stops the run (A7.9).

Usage (repo root):
  python tools/vol1_controls.py calibrate                 # A7.5: once; prints only "written" + sha256
  python tools/vol1_controls.py run --workers 15          # the controls (resumable)
  python tools/vol1_controls.py summary                   # pass counts vs the §11 bounds
  python tools/vol1_controls.py toy --workers 4           # dry run: synthetic calendars + parameters, small trees
"""
import argparse
import functools
import hashlib
import json
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vol1 as V  # noqa: E402

RES = "analysis/vol1/results"
CAL_JSON = os.path.join(RES, "VOL1_controls_calibration.json")
RUN_JSONL = os.path.join(RES, "VOL1_controls_run.jsonl")
TOY_DIR = os.path.join(RES, "toy")
CSV_SHA = {"EURUSD": "19abca9818af5b6a", "AUDUSD": "875548da8c567a47", "EURJPY": "89c66ae62d633d36",
           "BTCUSDT": "0bdd1ad40467b8fb"}               # data run 2 (A7.5)
PATHS = 200                                            # §11: 200 draws per arm
CTRL_DRAWS = 2000                                      # §11: 2,000 bootstrap draws inside controls (compute concession)
NULL_MAX, RATE_MIN = 18, 0.90                          # §11 bounds: null pass count <= 18 of 200; power / ladder >= 90%
EXT_DELTAS = (0.80,)                                   # A10.1: one extension rung, then the ladder stops
PLAN = (("null", 0.0), ("har", 0.0)) + tuple(("ladder", d) for d in V.DELTAS + EXT_DELTAS)  # arm index = position
NEEDS = {"null": ("G1",), "har": ("G1", "G2"), "ladder": ("G2",)}               # A7.6 / A7.9


# ---- A7.5 calibration -------------------------------------------------------------------------------------------------
def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def calibrate(res=RES, out=CAL_JSON, expect=CSV_SHA):
    """A7.5 (+ A7.8 threshold, A8.1 form): per market mean RV over its available days; the pooled har_fit on all HAR rows
    of all markets, all dates; per market c_m = median of x_d over its HAR rows with k < FIRST_K (its first 1,000
    available days). CSV sha256 prefixes checked first (a mismatch raises). Writes the JSON; returns its sha256. Prints
    nothing: no value is to be read before the controls report (A7.5)."""
    series, shas = {}, {}
    for m in sorted(expect):
        p = os.path.join(res, f"VOL1_RV_{m}.csv")
        shas[m] = sha_file(p)
        if not shas[m].startswith(expect[m]):
            raise ValueError(f"A7.5: {p} sha256 {shas[m][:16]} != data run 2 {expect[m]}")
        ymd, counts, rv = V.load_rv(p)
        series[m] = V.available(ymd, counts, rv)
    R = V.pooled_rows(series)
    fit = V.har_fit(R["x"], R["y"], R["m"])
    c = {m: float(np.median(R["x"][(R["m"] == m) & (R["k"] < V.FIRST_K), 0])) for m in sorted(series)}
    rec = dict(mean_rv={m: float(np.mean(series[m][1])) for m in sorted(series)}, a=fit["a"], b=fit["b"].tolist(),
               s2=fit["s2"], c=c, n_rows=fit["n"], csv_sha256=shas, rule="A7.5 + A7.8 + A8.1")
    with open(out, "w", newline="\n") as f:
        json.dump(rec, f, indent=1)
    return sha_file(out)


def load_params(path):
    with open(path) as f:
        p = json.load(f)
    return {k: p[k] for k in ("mean_rv", "a", "b", "s2", "c")}


# ---- plan, simulation, hashes (A7.6, A7.7) --------------------------------------------------------------------------
def series_sha(series):
    h = hashlib.sha256()
    for m in sorted(series):
        h.update(m.encode())
        h.update(np.ascontiguousarray(series[m][0], dtype=np.int64).tobytes())
        h.update(np.ascontiguousarray(series[m][1], dtype=np.float64).tobytes())
    return h.hexdigest()


def calendar_sha(cal):
    return series_sha({m: (y, c.astype(np.float64)) for m, (y, c) in cal.items()})


def simulate_all(cal, params, paths=PATHS, seed=V.SIM_SEED):
    """A7.7: one generator, arms in PLAN order, paths 0..paths-1 (markets sorted, rows in order inside simulate_path).
    Yields (arm index, arm, delta, path, series) in that order."""
    rng = np.random.default_rng(seed)
    for ai, (arm, delta) in enumerate(PLAN):
        for j in range(paths):
            yield ai, arm, delta, j, V.simulate_path(rng, cal, params, arm, delta)


def boot_seed(ai, j, comparison):
    """A7.7: own generator per (arm, path, comparison); comparison 1 = G1, 2 = G2."""
    return [V.BOOT_SEED, ai, j, {"G1": 1, "G2": 2}[comparison]]


# ---- one path's pipeline (worker) ---------------------------------------------------------------------------------
def _cmp(al, A, B, seed, cfg):
    r = V.bootstrap_p(al, A, B, draws=cfg["draws"], seed=seed, pw=cfg["pw"])
    d = V.decide(r["p"], r["Dbar"])
    return dict(A=A, B=B, p=r["p"], D=r["D"], Dbar=r["Dbar"], pct=r["pct"], L=r["L"], b_circular=r["b_circular"],
                N=r["N"], empty=r["empty"], passed=d["passed"], agree=d["agree"], seed=list(seed))


def run_path(task, cfg):
    """A7.9 for one path. task = (ai, arm, delta, j, sha, series); cfg = dict(fit_T, forecast_T, pw, draws).
    Returns the record (JSON-ready). Exceptions propagate (the run stops)."""
    ai, arm, delta, j, sha, series = task
    need = NEEDS[arm]
    R_H, _ = V.expanding(series, V.fit_H, V.forecast_H)
    fitted, tfits = {"H": R_H}, []
    if "G2" in need:
        R_T, fits = V.expanding(series, cfg["fit_T"], cfg["forecast_T"])
        fitted["T"] = R_T
        tfits = [dict(year=f["year"], depth=f["fit"].get("depth"), eta=f["fit"].get("eta"),
                      trees=f["fit"].get("trees"), s2=float(f["fit"]["s2"])) for f in fits]
    al = V.align(series, fitted)
    rec = dict(ai=ai, arm=arm, delta=delta, path=j, sha=sha)
    if "G1" in need:
        bench, pooled = V.better_benchmark(al)
        rec.update(bench=bench, bench_pooled=pooled, G1=_cmp(al, "H", bench, boot_seed(ai, j, "G1"), cfg))
    if "G2" in need:
        rec["G2"] = _cmp(al, "T", "H", boot_seed(ai, j, "G2"), cfg)
    rec["T_fits"] = tfits
    return rec


def _worker(args):
    task, cfg = args
    return run_path(task, cfg)


# ---- the resumable run (Decision 8) -----------------------------------------------------------------------------------
def read_done(out):
    """Existing results: (header or None, {(ai, path): sha})."""
    if not os.path.exists(out):
        return None, {}
    with open(out) as f:
        lines = [json.loads(x) for x in f if x.strip()]
    if not lines or "header" not in lines[0]:
        raise ValueError(f"{out}: no header line")
    done = {}
    for r in lines[1:]:
        k = (r["ai"], r["path"])
        if k in done:
            raise ValueError(f"{out}: path {k} recorded twice")
        done[k] = r["sha"]
    return lines[0]["header"], done


def run(cal, params, header, out, workers, cfg, paths=PATHS):
    """Simulate all paths in A7.7 order; skip finished ones after checking their hash; run the rest in a pool, appending
    one line per finished path. A header mismatch with an existing file raises. Returns (ran, skipped)."""
    old, done = read_done(out)
    if old is not None and old != header:
        raise ValueError(f"{out}: header differs from this run's; refusing to mix runs")
    if old is None:
        with open(out, "w", newline="\n") as f:
            f.write(json.dumps(dict(header=header)) + "\n")
    tasks, skipped = [], 0
    for ai, arm, delta, j, s in simulate_all(cal, params, paths):
        sha = series_sha(s)
        if (ai, j) in done:
            if done[(ai, j)] != sha:
                raise ValueError(f"resume: path ({ai}, {j}) re-simulates to a different series")
            skipped += 1
            continue
        tasks.append(((ai, arm, delta, j, sha, s), cfg))
    ran = 0
    with open(out, "a", newline="\n") as f:
        if not tasks:
            pass
        elif workers <= 1:
            results = map(_worker, tasks)
            for rec in results:
                f.write(json.dumps(rec) + "\n")
                f.flush()
                ran += 1
        else:
            with mp.get_context("spawn").Pool(workers) as pool:
                for rec in pool.imap_unordered(_worker, tasks, chunksize=1):
                    f.write(json.dumps(rec) + "\n")
                    f.flush()
                    ran += 1
                    print(f"\r{ran}/{len(tasks)} paths", end="", flush=True)
            print()
    return ran, skipped


# ---- summary vs the §11 bounds -------------------------------------------------------------------------------------
def summary(out, paths=PATHS):
    """§11 + A7.6: C-G1-null G1 passes <= NULL_MAX; C-G1-power G1 rate >= RATE_MIN; C-G2-null G2 passes <= NULL_MAX;
    ladder G2 rate per Delta (A10.1: 0.10, 0.20, 0.40, 0.80), detection bound = smallest Delta with rate >= RATE_MIN,
    else None ("unreached at 0.80"). Requires every path present."""
    header, _ = read_done(out)
    with open(out) as f:
        recs = [json.loads(x) for x in f if x.strip()][1:]
    by = {}
    for r in recs:
        by.setdefault(r["ai"], []).append(r)
    for ai in range(len(PLAN)):
        if len(by.get(ai, [])) != paths:
            raise ValueError(f"arm {ai}: {len(by.get(ai, []))} of {paths} paths")
    cnt = lambda ai, g: sum(r[g]["passed"] for r in by[ai])                              # noqa: E731
    s = dict(paths=paths,
             C_G1_null=dict(passes=cnt(0, "G1"), max=NULL_MAX, ok=cnt(0, "G1") <= NULL_MAX),
             C_G1_power=dict(passes=cnt(1, "G1"), rate=cnt(1, "G1") / paths, ok=cnt(1, "G1") / paths >= RATE_MIN),
             C_G2_null=dict(passes=cnt(1, "G2"), max=NULL_MAX, ok=cnt(1, "G2") <= NULL_MAX),
             ladder={str(PLAN[ai][1]): cnt(ai, "G2") / paths for ai in range(2, len(PLAN))},
             empty_draws=sum(r[g]["empty"] for r in recs for g in ("G1", "G2") if g in r))
    hit = [float(d) for d, v in s["ladder"].items() if v >= RATE_MIN]
    s["detection_bound"] = min(hit) if hit else None
    return s


# ---- toy dry run (synthetic calendars + parameters; small trees) ------------------------------------------------------
def toy_inputs(n_fx=1400, n_btc=1500):
    """Synthetic calendars (4 market names, real-like weekday / daily structure, a few counts = 0 rows) and placeholder
    parameters (c, not from data). Enough days for forecasts (> FIRST_K available) in 1-3 calendar years."""
    import datetime as dt
    cal = {}
    for m, start, n, wk in (("AUDUSD", "2019-01-01", n_fx, True), ("BTCUSDT", "2020-06-01", n_btc, False),
                            ("EURJPY", "2019-03-01", n_fx, True), ("EURUSD", "2019-02-01", n_fx, True)):
        d, days = dt.date.fromisoformat(start), []
        while len(days) < n:
            if not wk or d.weekday() < 5:
                days.append(d.year * 10000 + d.month * 100 + d.day)
            d += dt.timedelta(1)
        counts = np.ones(n, bool)
        counts[[50, 400, 900]] = False
        cal[m] = (np.array(days, dtype=np.int64), counts)
    par = dict(mean_rv={m: float(np.exp(-11.0)) for m in cal}, a={m: -1.1 for m in cal}, b=[0.40, 0.35, 0.15], s2=0.25,
               c={m: -11.0 for m in cal})
    return cal, par


def real_cfg():
    return dict(fit_T=V.fit_T, forecast_T=V.forecast_T, pw=None, draws=CTRL_DRAWS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("calibrate")
    r = sub.add_parser("run")
    r.add_argument("--workers", type=int, default=1)
    sub.add_parser("summary")
    t = sub.add_parser("toy")
    t.add_argument("--workers", type=int, default=1)
    t.add_argument("--paths", type=int, default=2)
    a = ap.parse_args(argv)
    if a.cmd == "calibrate":
        print(f"written {CAL_JSON} sha256 {calibrate()}")
    elif a.cmd == "run":
        cal = {m: V.read_calendar(os.path.join(RES, f"VOL1_RV_{m}.csv")) for m in V.MARKETS}
        params = load_params(CAL_JSON)
        header = dict(calibration_sha256=sha_file(CAL_JSON), calendar_sha256=calendar_sha(cal), paths=PATHS,
                      draws=CTRL_DRAWS, sim_seed=V.SIM_SEED, boot_seed=V.BOOT_SEED, tree_cap=V.TREE_CAP,
                      patience=V.PATIENCE, toy=False)
        ran, skipped = run(cal, params, header, RUN_JSONL, a.workers, real_cfg())
        print(f"ran {ran}, skipped (already done, hash checked) {skipped}")
    elif a.cmd == "summary":
        print(json.dumps(summary(RUN_JSONL), indent=1))
    elif a.cmd == "toy":
        os.makedirs(TOY_DIR, exist_ok=True)
        cal, par = toy_inputs()
        cfg = dict(fit_T=functools.partial(V.fit_T, cap=30, patience=10), forecast_T=V.forecast_T, pw=None,
                   draws=CTRL_DRAWS)
        header = dict(toy=True, paths=a.paths, tree_cap=30, patience=10, draws=CTRL_DRAWS, calendar_sha256=calendar_sha(cal))
        out = os.path.join(TOY_DIR, "VOL1_controls_toy.jsonl")
        ran, skipped = run(cal, par, header, out, a.workers, cfg, paths=a.paths)
        print(f"ran {ran}, skipped {skipped}")
        print(json.dumps(summary(out, paths=a.paths), indent=1))


if __name__ == "__main__":
    main()
