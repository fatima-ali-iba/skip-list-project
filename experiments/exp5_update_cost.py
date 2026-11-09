"""Experiment 5: update cost.

Pugh [1] ("Analysis of skip list algorithms"): insert and delete cost the
same search plus "an additional cost proportional to the level of the node
being inserted or deleted". Our insert writes 2 pointers per level and our
delete 1, so the expected pointer updates are 2/(1-p) per insert and
1/(1-p) per delete (mean node level = 1/(1-p)).

For p = 1/2 and 1/4 and n = 10^3 .. 10^5: build a list of n random keys,
then for each of 5 000 fresh keys insert it and immediately delete it again
(so the list always holds n keys), recording comparisons and pointer updates
of each insert and delete; also the comparisons of an (unsuccessful) search
for the same fresh keys and of searching for up to 5 000 stored keys.
5 seeds.
"""

from __future__ import annotations

import random

from common import COLORS, SEEDS, Stopwatch, mean_std, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import SkipList, max_level_for
from skipproj.workloads import insertion_order, make_keys

NS = [1_000, 10_000, 100_000]
PS = [("1/2", 0.5), ("1/4", 0.25)]
OPS = 5_000


def run() -> pd.DataFrame:
    """Return one row per (p, n, seed) with per-operation costs."""
    rows = []
    for label, p in PS:
        for n in NS:
            for seed in SEEDS:
                keys = make_keys(n, seed)
                key_set = set(keys)
                rng = random.Random(seed + 7)
                fresh = []
                while len(fresh) < OPS:  # absent keys from the same range [0, 10n) as the stored keys
                    k = rng.randrange(10 * n)
                    if k not in key_set:
                        key_set.add(k)
                        fresh.append(k)
                sl = SkipList(p=p, max_level=max_level_for(n + OPS, p), seed=seed)
                for k in insertion_order(keys, "random", seed):
                    sl.insert(k)
                sl.stats.reset()
                for q in rng.sample(keys, min(OPS, n)):
                    sl.search(q)
                search_cmp = sl.stats.comparisons / min(OPS, n)
                sl.stats.reset()
                for k in fresh:  # unsuccessful searches for the keys about to be inserted
                    sl.search(k)
                miss_cmp = sl.stats.comparisons / OPS
                # Insert each fresh key and delete it again straight away, so
                # the list keeps exactly n keys while we measure.
                ins = {"comparisons": 0, "pointer_updates": 0}
                dele = {"comparisons": 0, "pointer_updates": 0}
                for k in fresh:
                    sl.stats.reset()
                    sl.insert(k)
                    ins["comparisons"] += sl.stats.comparisons
                    ins["pointer_updates"] += sl.stats.pointer_updates
                    sl.stats.reset()
                    sl.delete(k)
                    dele["comparisons"] += sl.stats.comparisons
                    dele["pointer_updates"] += sl.stats.pointer_updates
                rows.append({"p_label": label, "p": p, "n": n, "seed": seed,
                             "search_comparisons": search_cmp,
                             "unsuccessful_search_comparisons": miss_cmp,
                             "insert_comparisons": ins["comparisons"] / OPS,
                             "delete_comparisons": dele["comparisons"] / OPS,
                             "insert_pointer_updates": ins["pointer_updates"] / OPS,
                             "delete_pointer_updates": dele["pointer_updates"] / OPS})
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """(a) comparisons per search/insert/delete vs n; (b) pointer updates vs theory."""
    setup_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    styles = {"search_comparisons": ("successful search", "o", "-"),
              "unsuccessful_search_comparisons": ("unsuccessful search, same keys as inserts", "D", "-."),
              "insert_comparisons": ("insert", "s", "--"), "delete_comparisons": ("delete", "^", ":")}
    for label, p in PS:
        name = f"skip list p={label}"
        sub = df[df.p_label == label]
        for col, (op, marker, ls) in styles.items():
            g = mean_std(sub, ["n"], col)
            ax1.errorbar(g["n"], g["mean"], yerr=g["std"], marker=marker, linestyle=ls, capsize=3, color=COLORS[name], label=f"{op}, p={label}")
    ax1.set_xscale("log")
    ax1.set_xlabel("number of keys n")
    ax1.set_ylabel("comparisons per operation")
    ax1.set_title("(a) Insert/delete search the same path as a search")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=2, fontsize=7.5)

    x = np.arange(len(PS))
    w = 0.2
    for j, (op, col, factor, color) in enumerate([("insert", "insert_pointer_updates", 2, "#1f77b4"), ("delete", "delete_pointer_updates", 1, "#ff7f0e")]):
        means, sds = [], []
        for label, _ in PS:
            g = mean_std(df[(df.p_label == label) & (df.n == NS[-1])], ["n"], col)
            means.append(float(g["mean"].iloc[0]))
            sds.append(float(g["std"].iloc[0]))
        ax2.bar(x + (2 * j - 1) * w, means, w, yerr=sds, capsize=3, color=color, label=f"measured, {op}")
        ax2.bar(x + (2 * j) * w, [factor / (1 - p) for _, p in PS], w, color=color, alpha=0.35, hatch="//",
                label=f"theory {factor}/(1-p), {op}" if factor == 2 else f"theory 1/(1-p), {op}")
    ax2.set_xticks(x + w / 2, [f"p={label}" for label, _ in PS])
    ax2.set_ylabel("pointer updates per operation")
    ax2.set_title(f"(b) Pointer updates per insert/delete (n = {NS[-1]:,})")
    ax2.legend(loc="upper right")
    fig.text(0.78, -0.02, "Error bars: ±1 s.d. over 5 seeds.", ha="center", fontsize=8.5)
    save_figure(fig, "exp5_update_cost")


def main() -> None:
    """Run the experiment and save CSV + figure."""
    sw = Stopwatch("exp5")
    df = run()
    save_csv(df, "exp5_update_cost")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
