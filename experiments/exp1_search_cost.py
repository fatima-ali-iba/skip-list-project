"""Experiment 1: search cost vs n.

Average comparisons per successful search for Pugh's skip list with p = 1/2
and p = 1/4 [1], the AVL tree and the 1-2-3 deterministic skip list [3], for
n = 10^3 .. 10^6 keys inserted in random order. Overlaid: Pugh's expected
cost L(n)/p + 1/(1-p) + 1 comparisons and his path-length bound
L(n)/p + 1/(1-p), L(n) = log_{1/p} n [1]. Each skip list uses
MaxLevel = L(n) as Pugh recommends.

Setup: 5 seeds; per seed and n, a random sample of min(n, 20 000) stored keys
is searched.
"""

from __future__ import annotations

import random

from common import COLORS, SEEDS, Stopwatch, mean_std, pugh_comparison_bound, pugh_path_bound, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import AVLTree, DeterministicSkipList, SkipList, max_level_for
from skipproj.workloads import insertion_order, make_keys

NS = [1_000, 10_000, 100_000, 1_000_000]
MAX_QUERIES = 20_000


def make_structure(name: str, n: int, seed: int):
    """Create an empty structure by display name."""
    if name == "skip list p=1/2":
        return SkipList(p=0.5, max_level=max_level_for(n, 0.5), seed=seed)
    if name == "skip list p=1/4":
        return SkipList(p=0.25, max_level=max_level_for(n, 0.25), seed=seed)
    if name == "AVL tree":
        return AVLTree()
    if name == "1-2-3 skip list":
        return DeterministicSkipList()
    raise ValueError(name)


STRUCTURES = ["skip list p=1/2", "skip list p=1/4", "AVL tree", "1-2-3 skip list"]


def run() -> pd.DataFrame:
    """Measure average search comparisons and path lengths; return the raw rows."""
    rows = []
    for n in NS:
        for seed in SEEDS:
            keys = make_keys(n, seed)
            order = insertion_order(keys, "random", seed)
            queries = random.Random(seed + 1).sample(keys, min(n, MAX_QUERIES))
            for name in STRUCTURES:
                s = make_structure(name, n, seed)
                for k in order:
                    s.insert(k)
                s.stats.reset()
                for q in queries:
                    s.search(q)
                st = s.stats
                rows.append(
                    {
                        "n": n,
                        "seed": seed,
                        "structure": name,
                        "mean_comparisons": st.comparisons / len(queries),
                        "mean_path_length": (st.right_moves + st.down_moves) / len(queries),
                    }
                )
                del s
            print(f"  n={n:>9,} seed={seed} done")
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """Draw comparisons vs n (all structures) and path length vs Pugh's bound."""
    setup_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.3))
    grid = np.logspace(3, 6, 50)
    for name in STRUCTURES:
        g = mean_std(df[df.structure == name], ["n"], "mean_comparisons")
        ax1.errorbar(g["n"], g["mean"], yerr=g["std"], marker="o", capsize=3, color=COLORS[name], label=name)
    for p, name in [(0.5, "skip list p=1/2"), (0.25, "skip list p=1/4")]:
        ax1.plot(grid, [pugh_comparison_bound(n, p) for n in grid], "--", color=COLORS[name], alpha=0.7,
                 label=f"Pugh: L(n)/p + 1/(1-p) + 1, p={'1/2' if p == 0.5 else '1/4'}")
    ax1.set_xscale("log")
    ax1.set_xlabel("number of keys n")
    ax1.set_ylabel("comparisons per successful search")
    ax1.set_title("(a) Search comparisons vs n (random insertion order)")
    ax1.legend(loc="upper left")

    for p, name in [(0.5, "skip list p=1/2"), (0.25, "skip list p=1/4")]:
        g = mean_std(df[df.structure == name], ["n"], "mean_path_length")
        ax2.errorbar(g["n"], g["mean"], yerr=g["std"], marker="o", capsize=3, color=COLORS[name], label=f"measured, {name}")
        ax2.plot(grid, [pugh_path_bound(n, p) for n in grid], "--", color=COLORS[name], alpha=0.7,
                 label=f"bound L(n)/p + 1/(1-p), p={'1/2' if p == 0.5 else '1/4'}")
    ax2.set_xscale("log")
    ax2.set_xlabel("number of keys n")
    ax2.set_ylabel("search path length (right moves + level drops)")
    ax2.set_title("(b) Skip list path length vs Pugh's bound [1]")
    ax2.legend(loc="upper left")
    fig.text(0.5, -0.02, "Error bars: ±1 s.d. over 5 seeds (the spread for skip lists comes from different random levels per seed).", ha="center", fontsize=8.5)
    save_figure(fig, "exp1_search_cost")


def main() -> None:
    """Run the experiment, save results/exp1_search_cost.csv and the figure."""
    sw = Stopwatch("exp1")
    df = run()
    save_csv(df, "exp1_search_cost")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
