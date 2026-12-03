"""CARRY1 portfolio figures, built only from the committed result files (no model or simulation is run).

Inputs (repo root):  analysis/carry1/results/CARRY1_real_run.json     real dev read (3f7edc0)
                     analysis/carry1/results/CARRY1_real_daily.csv    its daily x2 nets
                     analysis/carry1/results/CARRY1_controls_run.jsonl controls (3ad0e56)
Outputs:             docs/research/figures/carry1_fig1_sharpe_costs.png
                     docs/research/figures/carry1_fig2_cumulative_net.png
Usage:  python analysis/carry1/make_figures.py

The x2 Sharpe ratios are recomputed from the daily CSV and checked against the JSON (stops on a mismatch above 1e-12);
the detection bound is recomputed from the control rows. Labels: (b) measurable only; no inference is drawn in a figure.
Palette: VOL1's validated categorical slots (analysis/vol1/make_figures.py).
"""
import csv
import datetime as dt
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RES = "analysis/carry1/results"
OUT = "docs/research/figures"
PAIRS = ("AUDUSD", "EURJPY", "EURUSD")
NAMES = {"AUDUSD": "AUD/USD", "EURJPY": "EUR/JPY", "EURUSD": "EUR/USD"}
SLOTS = ["#257de0", "#f47230"]                        # VOL1 slots 1-2: AH, AE
SEQ = ["#a9cdf5", "#5fa2ec", "#1d5fae"]               # one hue light -> dark: gross, spread x1, spread x2
INK, INK2, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#9c9c9c"


def sharpe(x):
    x = np.asarray(x, dtype=float)
    return float(np.mean(x) / np.std(x, ddof=1) * math.sqrt(252))


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(NEUTRAL)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    j = json.load(open(os.path.join(RES, "CARRY1_real_run.json")))
    daily = {}
    with open(os.path.join(RES, "CARRY1_real_daily.csv"), newline="") as f:
        for r in csv.DictReader(f):
            daily.setdefault((r["pair"], r["arm"]), []).append((int(r["ymd"]), float(r["net_x2"])))
    for p in PAIRS:
        for a in ("AH", "AE"):
            got = sharpe([x[1] for x in daily[(p, a)]])
            want = j["pairs"][p]["x2"][a]["sharpe"]
            if abs(got - want) > 1e-12:
                raise SystemExit("mismatch %s %s: %r vs %r" % (p, a, got, want))
    rows = [json.loads(x) for x in open(os.path.join(RES, "CARRY1_controls_run.jsonl")) if x.strip()]
    lad = {}
    for r in rows:
        if r["control"] == "ladder":
            lad.setdefault(r["S"], []).append(r["G1"])
    bound = min(S for S, v in lad.items() if len(v) == 200 and sum(v) >= 160)
    det = sum(lad[bound]) / len(lad[bound])
    os.makedirs(OUT, exist_ok=True)

    # Figure 1: AH Sharpe by pair, before costs and after each spread level, with the detection bound
    fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=150)
    style(ax)
    levels = (("gross", "before costs"), ("x1", "spread x1 + markup"), ("x2", "spread x2 + markup (verdict)"))
    wbar, gap = 0.24, 0.02
    for i, (k, lab) in enumerate(levels):
        xs = [n + (i - 1) * (wbar + gap) for n in range(len(PAIRS))]
        ys = [j["pairs"][p][k]["AH"]["sharpe"] for p in PAIRS]
        ax.bar(xs, ys, width=wbar, color=SEQ[i], label=lab, zorder=2)
        for x, y in zip(xs, ys):
            ax.text(x, y + (0.012 if y >= 0 else -0.012), "%+.2f" % y, ha="center", va="bottom" if y >= 0 else "top",
                    fontsize=8, color=INK2)
    ax.axhline(0, color=NEUTRAL, linewidth=1)
    ax.axhline(bound, color=INK, linewidth=1.2, linestyle=(0, (4, 3)))
    ax.text(len(PAIRS) - 0.55, bound + 0.012, "detection bound %.1f (detected on %.1f%% of simulated paths)"
            % (bound, 100 * det), ha="right", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(range(len(PAIRS)))
    ax.set_xticklabels([NAMES[p] for p in PAIRS], color=INK, fontsize=10)
    ax.set_ylabel("Annualised Sharpe ratio, H-scaled carry", color=INK2, fontsize=9)
    ax.set_ylim(-0.15, 0.72)
    ax.legend(frameon=False, fontsize=8, loc="center right", bbox_to_anchor=(1.0, 0.62), ncol=1, labelcolor=INK)
    ax.set_title("CARRY1: carry is positive before costs; after costs it is far below what the test can detect",
                 fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "carry1_fig1_sharpe_costs.png"), metadata={"Software": None})
    plt.close(fig)

    # Figure 2: cumulative net return (spread x2), H-scaled vs EWMA-scaled, one panel per pair
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.4), dpi=150, sharey=True)
    for ax, p in zip(axs, PAIRS):
        style(ax)
        for a, col, lab in (("AH", SLOTS[0], "H-scaled"), ("AE", SLOTS[1], "EWMA-scaled")):
            d = daily[(p, a)]
            t = [dt.date(y // 10000, y // 100 % 100, y % 100) for y, _ in d]
            c = 100 * np.cumsum([x for _, x in d])
            ax.plot(t, c, color=col, linewidth=1.6, label=lab)
            ax.text(t[-1], c[-1], "  " + lab, color=INK2, fontsize=7.5, va="center", ha="left")
        ax.axhline(0, color=NEUTRAL, linewidth=1)
        ax.set_title(NAMES[p], fontsize=10, color=INK, loc="left")
        ax.set_xlim(right=dt.date(2029, 6, 1))
        ax.xaxis.set_major_locator(mdates.YearLocator(4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axs[0].set_ylabel("Cumulative net return, % of notional\n(sum of daily, spread x2 + markup)", color=INK2, fontsize=8.5)
    axs[0].legend(frameon=False, fontsize=8, loc="upper left", labelcolor=INK)
    fig.suptitle("CARRY1: net of costs, EWMA sizing ends above H sizing on EUR/JPY and EUR/USD (H trades ~6x more)",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "carry1_fig2_cumulative_net.png"), metadata={"Software": None})
    plt.close(fig)
    print("bound %.1f detected %.3f; figures written" % (bound, det))


if __name__ == "__main__":
    main()
