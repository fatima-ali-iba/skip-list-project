"""Experiment 3: reproduce Pugh's Table 1 (choice of p) [1].

For p = 1/2, 1/e, 1/4, 1/8, 1/16: measured search cost normalised by the
p = 1/2 value, next to Pugh's "normalized search times (i.e., normalized
L(n)/p)", and measured average pointers per node next to 1/(1-p).

Pugh's normalised column keeps only the leading term L(n)/p, so it does not
depend on n; measured costs include the additive terms 1/(1-p) + 1, which do.
We therefore also print the normalised full expression L(n)/p + 1/(1-p) + 1.

n = 100 000 keys inserted in random order, MaxLevel = L(n); 20 000 random
successful searches; 5 seeds. Writes a CSV, a Markdown table and a figure.
"""

from __future__ import annotations

import math
import random

from common import RESULTS, SEEDS, Stopwatch, pugh_L, pugh_comparison_bound, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import SkipList, max_level_for
from skipproj.workloads import insertion_order, make_keys

N = 100_000
QUERIES = 20_000
PS = [("1/2", 0.5), ("1/e", 1 / math.e), ("1/4", 0.25), ("1/8", 0.125), ("1/16", 0.0625)]
PUGH_TABLE = {"1/2": (1.0, 2.0), "1/e": (0.94, 1.58), "1/4": (1.0, 1.33), "1/8": (1.33, 1.14), "1/16": (2.0, 1.07)}


def run() -> pd.DataFrame:
    """Return one row per (p, seed) with mean comparisons, path length and pointers per node."""
    rows = []
    for label, p in PS:
        for seed in SEEDS:
            keys = make_keys(N, seed)
            sl = SkipList(p=p, max_level=max_level_for(N, p), seed=seed)
            for k in insertion_order(keys, "random", seed):
                sl.insert(k)
            sl.stats.reset()
            for q in random.Random(seed + 1).sample(keys, QUERIES):
                sl.search(q)
            levels = sl.node_levels()
            rows.append({"p_label": label, "p": p, "seed": seed,
                         "mean_comparisons": sl.stats.comparisons / QUERIES,
                         "mean_path_length": (sl.stats.right_moves + sl.stats.down_moves) / QUERIES,
                         "pointers_per_node": sum(levels) / len(levels)})
    return pd.DataFrame(rows)


def summarise(df: pd.DataFrame) -> pd.DataFrame:
    """Build the reproduced Table 1."""
    g = df.groupby(["p_label", "p"], sort=False).agg(
        comparisons=("mean_comparisons", "mean"), comparisons_sd=("mean_comparisons", "std"),
        pointers=("pointers_per_node", "mean"), pointers_sd=("pointers_per_node", "std")).reset_index()
    base = float(g.loc[g.p_label == "1/2", "comparisons"].iloc[0])
    lead_base = pugh_L(N, 0.5) / 0.5
    full_base = pugh_comparison_bound(N, 0.5)
    g["measured_normalised_search"] = g["comparisons"] / base
    g["theory_normalised_L_over_p"] = [pugh_L(N, p) / p / lead_base for p in g["p"]]
    g["theory_normalised_full"] = [pugh_comparison_bound(N, p) / full_base for p in g["p"]]
    g["pugh_table_search"] = [PUGH_TABLE[l][0] for l in g["p_label"]]
    g["measured_pointers_per_node"] = g["pointers"]
    g["theory_pointers_1_over_1_minus_p"] = 1 / (1 - g["p"])
    g["pugh_table_pointers"] = [PUGH_TABLE[l][1] for l in g["p_label"]]
    return g


def write_markdown(t: pd.DataFrame) -> None:
    """Write results/exp3_p_table.md."""
    lines = [
        f"Reproduction of Pugh's Table 1 [1] (n = {N:,}, 5 seeds, {QUERIES:,} searches per seed).",
        "",
        "| p | Pugh: normalised search time | theory L(n)/p, normalised | theory L(n)/p+1/(1-p)+1, normalised | measured comparisons, normalised | measured comparisons (mean) | Pugh: pointers/node | theory 1/(1-p) | measured pointers/node |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in t.iterrows():
        lines.append(
            f"| {r.p_label} | {r.pugh_table_search:.2f} | {r.theory_normalised_L_over_p:.3f} | {r.theory_normalised_full:.3f} | "
            f"{r.measured_normalised_search:.3f} | {r.comparisons:.2f} ± {r.comparisons_sd:.2f} | {r.pugh_table_pointers:.2f} | "
            f"{r.theory_pointers_1_over_1_minus_p:.3f} | {r.measured_pointers_per_node:.3f} ± {r.pointers_sd:.3f} |"
        )
    (RESULTS / "exp3_p_table.md").write_text("\n".join(lines) + "\n")


def plot(t: pd.DataFrame) -> None:
    """Grouped bars: normalised search time and pointers per node, theory vs measured."""
    setup_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(len(t))
    w = 0.27
    ax1.bar(x - w, t["theory_normalised_L_over_p"], w, label="Pugh: L(n)/p, normalised", color="#bbbbbb")
    ax1.bar(x, t["theory_normalised_full"], w, label="L(n)/p + 1/(1-p) + 1, normalised", color="#7f7f7f")
    ax1.bar(x + w, t["measured_normalised_search"], w, label="measured comparisons, normalised", color="#1f77b4")
    ax1.set_xticks(x, [f"p={l}" for l in t["p_label"]])
    ax1.set_ylabel("search cost relative to p = 1/2")
    ax1.set_title(f"(a) Normalised search time (n = {N:,})")
    ax1.legend(loc="upper left")
    ax2.bar(x - w / 2, t["theory_pointers_1_over_1_minus_p"], w, label="theory 1/(1-p)", color="#bbbbbb")
    ax2.bar(x + w / 2, t["measured_pointers_per_node"], w, yerr=t["pointers_sd"], capsize=3, label="measured", color="#1f77b4")
    ax2.set_xticks(x, [f"p={l}" for l in t["p_label"]])
    ax2.set_ylabel("forward pointers per node")
    ax2.set_title("(b) Average pointers per node")
    ax2.legend(loc="upper right")
    save_figure(fig, "exp3_p_table")


def main() -> None:
    """Run the experiment and save CSV, Markdown table and figure."""
    sw = Stopwatch("exp3")
    df = run()
    save_csv(df, "exp3_p_table_raw")
    t = summarise(df)
    save_csv(t, "exp3_p_table")
    write_markdown(t)
    plot(t)
    sw.done()


if __name__ == "__main__":
    main()
