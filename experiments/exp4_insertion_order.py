"""Experiment 4: insertion order.

Insert n = 100 000 keys in random, sorted and reverse-sorted order into a
skip list (p = 1/2, MaxLevel = L(n)) [1] and an AVL tree. Per insert:
comparisons, rotations (AVL only; a skip list never rotates) and wall-clock
time. Then 20 000 random successful searches on the finished structure.
The skip list's levels come from its own coin flips, not from the input, so
the *structure* (and hence the search cost of the finished list) has the
same distribution for every order ([1], "Probabilistic Philosophy"). The cost
of an individual insert still depends on where the new key goes: in
reverse-sorted order every key is inserted at the front, so the search for
its position never moves right.

5 seeds. Time per insert is the total build time / n, measured once per seed
with time.perf_counter and the garbage collector paused.
"""

from __future__ import annotations

import random

from common import COLORS, SEEDS, Stopwatch, mean_std, save_csv, save_figure, setup_style, timed

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import AVLTree, SkipList, max_level_for
from skipproj.workloads import ORDERS, insertion_order, make_keys

N = 100_000
QUERIES = 20_000
STRUCTURES = ["skip list p=1/2", "AVL tree"]


def run() -> pd.DataFrame:
    """Return one row per (structure, order, seed)."""
    rows = []
    for seed in SEEDS:
        keys = make_keys(N, seed)
        queries = random.Random(seed + 1).sample(keys, QUERIES)
        for order in ORDERS:
            seq = insertion_order(keys, order, seed)
            for name in STRUCTURES:
                s = SkipList(p=0.5, max_level=max_level_for(N, 0.5), seed=seed) if name.startswith("skip") else AVLTree()

                def build() -> None:
                    """Insert every key of ``seq`` (the timed loop)."""
                    for k in seq:
                        s.insert(k)

                seconds = timed(build)
                ins = s.stats.snapshot()
                s.stats.reset()
                for q in queries:
                    s.search(q)
                rows.append({
                    "structure": name, "order": order, "seed": seed, "n": N,
                    "insert_comparisons": ins["comparisons"] / N,
                    "insert_rotations": ins["rotations"] / N,
                    "insert_pointer_updates": ins["pointer_updates"] / N,
                    "insert_time_us": seconds / N * 1e6,
                    "search_comparisons": s.stats.comparisons / QUERIES,
                })
        print(f"  seed={seed} done")
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """Four panels of grouped bars: comparisons, rotations, time per insert; search cost afterwards."""
    setup_style()
    fig, axes = plt.subplots(1, 4, figsize=(16, 4.0))
    panels = [("insert_comparisons", "comparisons per insert", "(a) Comparisons per insert"),
              ("insert_rotations", "rotations per insert", "(b) Rotations per insert"),
              ("insert_time_us", "µs per insert", "(c) Wall-clock time per insert"),
              ("search_comparisons", "comparisons per search", "(d) Search cost of the finished structure")]
    x = np.arange(len(ORDERS))
    w = 0.38
    for ax, (col, ylabel, title) in zip(axes, panels):
        for j, name in enumerate(STRUCTURES):
            g = mean_std(df[df.structure == name], ["order"], col).set_index("order").loc[list(ORDERS)]
            ax.bar(x + (j - 0.5) * w, g["mean"], w, yerr=g["std"], capsize=3, color=COLORS[name], label=name)
        ax.set_xticks(x, ORDERS)
        ax.set_xlabel("insertion order")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.07))
    axes[1].text(x[0] - w / 2, 0.02, "skip list: 0", fontsize=8, ha="center", va="bottom", rotation=90)
    fig.text(0.5, -0.03, f"n = {N:,} keys; error bars ±1 s.d. over 5 seeds.", ha="center", fontsize=8.5)
    save_figure(fig, "exp4_insertion_order")


def main() -> None:
    """Run the experiment and save CSV + figure."""
    sw = Stopwatch("exp4")
    df = run()
    save_csv(df, "exp4_insertion_order")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
