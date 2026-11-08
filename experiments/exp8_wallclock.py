"""Experiment 8: running time, skip list vs AVL tree (with the 1-2-3 skip list).

For each n and insertion order (random, sorted, reverse-sorted): insert all n
keys in that order, then search for all n keys in random order, then delete
all n keys in random order. Wall-clock time per operation with
time.perf_counter (garbage collector paused), plus comparisons per operation
so the timings can be explained.

Python timing is noisy, so each measurement is repeated and the median is
taken. Budget (to keep run_all.py near 10 minutes in pure Python):

    n = 10^3, 10^4 : 5 seeds x 3 runs (median of 3 per seed)
    n = 10^5       : 3 seeds x 3 runs
    n = 10^6       : 1 seed  x 1 run  (no error bar)

Error bars are ±1 s.d. over seeds of the per-seed medians.
Skip list: p = 1/2, MaxLevel = L(n) [1].
"""

from __future__ import annotations

import statistics

from common import COLORS, Stopwatch, mean_std, save_csv, save_figure, setup_style, timed

import matplotlib.pyplot as plt
import pandas as pd

from skipproj import AVLTree, DeterministicSkipList, SkipList, max_level_for
from skipproj.workloads import ORDERS, insertion_order, make_keys

PLAN = {1_000: (5, 3), 10_000: (5, 3), 100_000: (3, 3), 1_000_000: (1, 1)}  # n -> (seeds, runs)
STRUCTURES = ["skip list p=1/2", "AVL tree", "1-2-3 skip list"]
OPS = ["insert", "search", "delete"]


def new_structure(name: str, n: int, seed: int):
    """Create an empty structure by display name."""
    if name == "skip list p=1/2":
        return SkipList(p=0.5, max_level=max_level_for(n, 0.5), seed=seed)
    if name == "AVL tree":
        return AVLTree()
    return DeterministicSkipList()


def one_run(name: str, n: int, seed: int, run: int, inserts: list[int], probes: list[int], deletes: list[int]) -> dict[str, float]:
    """Time insert/search/delete of all keys once; return µs and comparisons per op."""
    s = new_structure(name, n, seed * 100 + run)
    out: dict[str, float] = {}
    for op, seq, fn in (("insert", inserts, s.insert), ("search", probes, s.search), ("delete", deletes, s.delete)):
        s.stats.reset()

        def work(seq=seq, fn=fn) -> None:
            """Apply ``fn`` to every key of ``seq`` (the timed loop)."""
            for k in seq:
                fn(k)

        out[f"{op}_us"] = timed(work) / n * 1e6
        out[f"{op}_comparisons"] = s.stats.comparisons / n
        if op == "insert":
            out["insert_rotations"] = s.stats.rotations / n
    return out


def run() -> pd.DataFrame:
    """Return one row per (n, order, structure, seed) holding medians over runs."""
    rows = []
    for n, (n_seeds, n_runs) in PLAN.items():
        for seed in range(n_seeds):
            keys = make_keys(n, seed)
            probes = insertion_order(keys, "random", seed + 11)
            deletes = insertion_order(keys, "random", seed + 23)
            for order in ORDERS:
                inserts = insertion_order(keys, order, seed)
                for name in STRUCTURES:
                    runs = [one_run(name, n, seed, r, inserts, probes, deletes) for r in range(n_runs)]
                    row = {"n": n, "order": order, "structure": name, "seed": seed, "runs": n_runs}
                    for col in runs[0]:
                        row[col] = statistics.median(r[col] for r in runs)
                    rows.append(row)
            print(f"  n={n:,} seed={seed} done")
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """3 x 3 grid: rows = operation, columns = insertion order; time vs n."""
    setup_style()
    fig, axes = plt.subplots(3, 3, figsize=(13, 10), sharex=True)
    for i, op in enumerate(OPS):
        for j, order in enumerate(ORDERS):
            ax = axes[i, j]
            for name in STRUCTURES:
                g = mean_std(df[(df.order == order) & (df.structure == name)], ["n"], f"{op}_us")
                ax.errorbar(g["n"], g["mean"], yerr=g["std"], marker="o", capsize=3, color=COLORS[name], label=name)
            ax.set_xscale("log")
            ax.set_ylim(bottom=0)
            if i == 0:
                ax.set_title(f"{order} insertion order")
            if j == 0:
                ax.set_ylabel(f"µs per {op}")
            if i == 2:
                ax.set_xlabel("number of keys n")
    axes[0, 0].legend(loc="upper left")
    fig.suptitle("Wall-clock time per operation (median of repeated runs; searches and deletes in random key order)", y=1.0)
    fig.text(0.5, -0.01, "Seeds x runs: n=10^3,10^4: 5x3; n=10^5: 3x3; n=10^6: 1x1. Error bars ±1 s.d. over seeds.", ha="center", fontsize=8.5)
    save_figure(fig, "exp8_wallclock")


def main() -> None:
    """Run the experiment and save CSV + figure."""
    sw = Stopwatch("exp8")
    df = run()
    save_csv(df, "exp8_wallclock")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
