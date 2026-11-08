"""Experiment 2: space.

(a) Average forward pointers per node (= average node level) vs p, compared
with Pugh's 1/(1-p) [1] ("Avg. # of pointers per node (i.e., 1/(1-p))",
Table 1). n = 100 000 keys, MaxLevel = L(n).
(b) Total forward pointers vs n for p = 1/2 and 1/4, compared with
n/(1-p): expected space is linear in n.

5 seeds each.
"""

from __future__ import annotations

import math

from common import COLORS, SEEDS, Stopwatch, mean_std, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import SkipList, max_level_for
from skipproj.workloads import insertion_order, make_keys

N_FIXED = 100_000
PS = [0.05, 0.1, 1 / 16, 1 / 8, 0.2, 0.25, 0.3, 1 / math.e, 0.4, 0.5, 0.6, 0.7, 0.8]
NS = [1_000, 3_000, 10_000, 30_000, 100_000]


def build(n: int, p: float, seed: int) -> SkipList:
    """Build a skip list of n keys inserted in random order."""
    sl = SkipList(p=p, max_level=max_level_for(n, p), seed=seed)
    for k in insertion_order(make_keys(n, seed), "random", seed):
        sl.insert(k)
    return sl


def run() -> pd.DataFrame:
    """Return rows (part, p, n, seed, total_pointers, pointers_per_node)."""
    rows = []
    for p in PS:
        for seed in SEEDS:
            levels = build(N_FIXED, p, seed).node_levels()
            rows.append({"part": "vs_p", "p": p, "n": N_FIXED, "seed": seed,
                         "total_pointers": sum(levels), "pointers_per_node": sum(levels) / len(levels)})
    for p in (0.5, 0.25):
        for n in NS:
            for seed in SEEDS:
                levels = build(n, p, seed).node_levels()
                rows.append({"part": "vs_n", "p": p, "n": n, "seed": seed,
                             "total_pointers": sum(levels), "pointers_per_node": sum(levels) / len(levels)})
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """Draw pointers per node vs p, and total pointers vs n."""
    setup_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    a = mean_std(df[df.part == "vs_p"], ["p"], "pointers_per_node")
    grid = np.linspace(0.04, 0.82, 200)
    ax1.plot(grid, 1 / (1 - grid), "--", color="black", alpha=0.6, label="theory 1/(1-p) [1]")
    ax1.errorbar(a["p"], a["mean"], yerr=a["std"], fmt="o", capsize=3, color=COLORS["skip list p=1/2"], label=f"measured, n = {N_FIXED:,}")
    for p, lab in [(0.5, "1/2"), (1 / math.e, "1/e"), (0.25, "1/4"), (1 / 8, "1/8")]:
        ax1.annotate(f"p={lab}", (p, 1 / (1 - p)), textcoords="offset points", xytext=(-6, 9), fontsize=8)
    ax1.set_xlabel("promotion probability p")
    ax1.set_ylabel("forward pointers per node")
    ax1.set_title("(a) Average pointers per node vs p")
    ax1.legend(loc="upper left")

    for p, name in [(0.5, "skip list p=1/2"), (0.25, "skip list p=1/4")]:
        g = mean_std(df[(df.part == "vs_n") & (np.isclose(df.p, p))], ["n"], "total_pointers")
        ax2.errorbar(g["n"], g["mean"], yerr=g["std"], fmt="o", capsize=3, color=COLORS[name], label=f"measured, {name}")
        xs = np.array(NS, dtype=float)
        ax2.plot(xs, xs / (1 - p), "--", color=COLORS[name], alpha=0.7, label=f"n/(1-p), p={'1/2' if p == 0.5 else '1/4'}")
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("number of keys n")
    ax2.set_ylabel("total forward pointers")
    ax2.set_title("(b) Total pointers grow linearly with n")
    ax2.legend(loc="upper left")
    fig.text(0.5, -0.02, "Error bars: ±1 s.d. over 5 seeds (smaller than the markers).", ha="center", fontsize=8.5)
    save_figure(fig, "exp2_space")


def main() -> None:
    """Run the experiment and save CSV + figure."""
    sw = Stopwatch("exp2")
    df = run()
    save_csv(df, "exp2_space")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
