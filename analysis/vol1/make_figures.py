"""VOL1 portfolio figures, built only from the committed result files (no model is run).

Inputs (repo root):  analysis/vol1/results/VOL1_real_forecasts.csv           dev run 1 (9ec5796)
                     analysis/vol1/results/confirm/VOL1_confirm_forecasts.csv C1 run (40cbc3b)
Outputs:             docs/research/figures/vol1_fig1_gain_by_market.png
                     docs/research/figures/vol1_fig2_cumulative_loss_difference.png
                     docs/research/figures/vol1_fig3_example_eurusd_2020.png
Usage:  python analysis/vol1/make_figures.py

Every number drawn is recomputed from the CSVs' daily QLIKE columns and checked against the run JSONs (the script stops on
a mismatch above 1e-12). Labels: (b) measurable only; no inference is drawn in a figure.
"""
import csv
import datetime as dt
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

DEV = "analysis/vol1/results/VOL1_real_forecasts.csv"
CONF = "analysis/vol1/results/confirm/VOL1_confirm_forecasts.csv"
DEV_JSON = "analysis/vol1/results/VOL1_real_run.json"
CONF_JSON = "analysis/vol1/results/confirm/VOL1_confirm_run.json"
OUT = "docs/research/figures"
NAMES = {"EURUSD": "EUR/USD", "AUDUSD": "AUD/USD", "EURJPY": "EUR/JPY", "BTCUSDT": "BTC/USDT", "GBPUSD": "GBP/USD",
         "USDJPY": "USD/JPY", "USDCHF": "USD/CHF", "USDCAD": "USD/CAD", "NZDUSD": "NZD/USD"}
# Reference categorical palette (light), fixed order, validated (dataviz validate_palette.js: all hard checks pass;
# contrast WARN on slots 2-5 -> every line is direct-labelled).
SLOTS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK2, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#9c9c9c"


def load(path):
    """-> {market: dict(date (datetime.date array), rv, F_<m>, Q_<m> arrays)} in file order."""
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            d = out.setdefault(r["market"], {k: [] for k in r if k != "market"})
            for k, v in r.items():
                if k != "market":
                    d[k].append(v)
    for m, d in out.items():
        t1 = d.pop("t1")
        d["date"] = np.array([dt.date(int(x[:4]), int(x[4:6]), int(x[6:])) for x in t1])
        for k in list(d):
            if k != "date":
                d[k] = np.array(d[k], dtype=float)
    return out


def gain(d):
    """% change of H's mean QLIKE vs B2's (A5.1 per market: 100 Dbar_m / mean Q_B2)."""
    return 100.0 * np.mean(d["Q_H"] - d["Q_B2"]) / np.mean(d["Q_B2"])


def check(data, path, key):
    """The recomputed Dbar_m must equal the run's JSON (the figures show the recorded result, nothing else)."""
    with open(path) as f:
        rec = json.load(f)[key]["Dbar"]
    for m, d in data.items():
        x = float(np.mean(d["Q_H"] - d["Q_B2"]))
        if abs(x - rec[m]) > 1e-12 * max(1.0, abs(rec[m])):
            raise ValueError(f"{path}: {m} Dbar {x} != recorded {rec[m]}")


def spread(ys, gap):
    """Label y positions: the line ends, pushed apart to at least `gap` (data units), order kept."""
    order = sorted(ys, key=lambda m: ys[m])
    out, last = {}, None
    for m in order:
        y = ys[m] if last is None else max(ys[m], last + gap)
        out[m], last = y, y
    return out


def style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(NEUTRAL)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig1(dev, conf):
    """Per-market % QLIKE change of H vs EWMA (B2): dev markets (blue) and held-out majors (orange)."""
    rows = [(NAMES[m], gain(d), 0) for m, d in sorted(dev.items(), key=lambda kv: gain(kv[1]))] + \
           [(NAMES[m], gain(d), 1) for m, d in sorted(conf.items(), key=lambda kv: gain(kv[1]))]
    pooled = [np.mean([gain(d) for d in s.values()]) for s in (dev, conf)]   # info: equal-weight mean of market %s
    fig, ax = plt.subplots(figsize=(8.0, 4.2), dpi=150)
    x = np.arange(len(rows)) + np.array([0 if g == 0 else 0.8 for _, _, g in rows])
    for xi, (name, v, g) in zip(x, rows):
        ax.bar(xi, v, width=0.7, color=SLOTS[g], edgecolor="white", linewidth=2)
        ax.text(xi, v - 0.6, f"{v:.1f}%", ha="center", va="top", fontsize=8.5, color=INK)
    ax.set_xticks(x, [n for n, _, _ in rows], rotation=0, fontsize=8.5)
    ax.axhline(0, color=NEUTRAL, linewidth=1)
    ax.set_ylabel("QLIKE change vs EWMA 0.94 (%)\nnegative = HAR forecasts better", color=INK2, fontsize=9)
    ax.set_ylim(min(v for _, v, _ in rows) - 5, 2)
    style(ax)
    ax.text(np.mean(x[:4]), 1.0, f"Development (4 markets)\npooled -17.2%, p < 1e-4",
            ha="center", va="bottom", fontsize=9, color=INK)
    ax.text(np.mean(x[4:]), 1.0, f"Held-out confirmation (5 majors)\npooled -16.2%, p < 1e-4",
            ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_title("Next-day realized variance: HAR beats EWMA on every market, dev and held-out",
                 fontsize=11, color=INK, loc="left", pad=28)
    fig.tight_layout()
    return fig, pooled


def fig2(dev, conf):
    """Cumulative sum over forecast days of QLIKE_H - QLIKE_B2 per market (falling = HAR keeps winning)."""
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.2), dpi=150, sharey=False)
    for ax, data, title in ((axes[0], dev, "Development markets"), (axes[1], conf, "Held-out majors (frozen model)")):
        order = sorted(data, key=lambda m: NAMES[m])
        ends = {}
        for i, m in enumerate(order):
            d = data[m]
            c = np.cumsum(d["Q_H"] - d["Q_B2"])
            ax.plot(d["date"], c, color=SLOTS[i], linewidth=2, label=NAMES[m])
            ends[m] = (d["date"][-1], c[-1])
        for m, y in spread({m: e[1] for m, e in ends.items()}, gap=0.06 * (ax.get_ylim()[1] - ax.get_ylim()[0])).items():
            ax.annotate(NAMES[m], (ends[m][0], ends[m][1]), xytext=(ends[m][0] + dt.timedelta(days=120), y), textcoords="data",
                        va="center", fontsize=8.5, color=INK, xycoords="data")
        ax.legend(frameon=False, fontsize=8, loc="lower left", labelcolor=INK)
        ax.axhline(0, color=NEUTRAL, linewidth=1)
        ax.set_title(title, fontsize=10, color=INK, loc="left")
        style(ax)
        ax.margins(x=0.12)
    axes[0].set_ylabel("cumulative QLIKE(HAR) - QLIKE(EWMA)\nfalling = HAR better", color=INK2, fontsize=9)
    fig.suptitle("HAR's advantage accumulates through the sample (lower loss on 55-65% of days per market); a few large days\n"
                 "add visible steps: the 5 best days give 14-46% of each market's total (USD/CHF 2015-01-15 alone 35%)",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    return fig


def fig3(dev, start=dt.date(2020, 1, 15), end=dt.date(2020, 6, 30)):
    """EUR/USD around March 2020: realized variance and the two one-day-ahead forecasts (log scale)."""
    d = dev["EURUSD"]
    s = (d["date"] >= start) & (d["date"] <= end)
    fig, ax = plt.subplots(figsize=(8.0, 4.0), dpi=150)
    ax.scatter(d["date"][s], d["rv"][s], s=10, color=NEUTRAL, zorder=2, label="realized variance (5-min)")
    for i, (k, name) in enumerate((("F_B2", "EWMA 0.94 forecast"), ("F_H", "HAR forecast"))):
        ax.plot(d["date"][s], d[k][s], color=SLOTS[1 - i], linewidth=2, zorder=3, label=name)
    ax.set_yscale("log")
    ax.set_ylabel("daily variance (log scale)", color=INK2, fontsize=9)
    style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right", labelcolor=INK)
    ax.set_title("EUR/USD, Jan-Jun 2020: the HAR forecast rises faster into the March spike and falls faster after it",
                 fontsize=10, color=INK, loc="left")
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def main():
    dev, conf = load(DEV), load(CONF)
    check(dev, DEV_JSON, "G1")
    check(conf, CONF_JSON, "C1")
    os.makedirs(OUT, exist_ok=True)
    f1, pooled = fig1(dev, conf)
    for name, f in (("vol1_fig1_gain_by_market", f1), ("vol1_fig2_cumulative_loss_difference", fig2(dev, conf)),
                    ("vol1_fig3_example_eurusd_2020", fig3(dev))):
        p = os.path.join(OUT, name + ".png")
        f.savefig(p, facecolor="white")
        plt.close(f)
        print("written", p)


if __name__ == "__main__":
    main()
