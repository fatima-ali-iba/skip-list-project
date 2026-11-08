"""Experiment 6: variability of search cost.

For n = 2^16 = 65 536 keys (the largest n in Pugh's Figure 8 [1]) and
p = 1/2, 1/4, 1/8: build the list (random insertion order, MaxLevel = L(n)),
search for every stored key and record each search's path length (right
moves + level drops). Pooled over 5 seeds (327 680 searches per p).

Compared with: the expected-value bound L(n)/p + 1/(1-p) [1] and the
empirical tail P(path > r x mean), the quantity Pugh bounds in Figure 8.
Also reported: Pugh's variance of his upper-bound random variable,
(1-p)L(n)/p^2 + p/(1-p)^2 + (2p-1)/p^2 ([1], "Probabilistic analysis of
search cost"), for context only - it is the variance of an upper bound, not a
bound on the variance.
"""

from __future__ import annotations

from common import SEEDS, Stopwatch, pugh_L, pugh_path_bound, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from skipproj import SkipList, max_level_for
from skipproj.workloads import insertion_order, make_keys

N = 2**16
PS = [("1/2", 0.5), ("1/4", 0.25), ("1/8", 0.125)]
PCOLORS = {"1/2": "#1f77b4", "1/4": "#17becf", "1/8": "#9467bd"}
RATIOS = np.linspace(1.0, 3.0, 41)


def path_lengths(p: float, seed: int) -> np.ndarray:
    """Return the path length of the search for every key of one list."""
    keys = make_keys(N, seed)
    sl = SkipList(p=p, max_level=max_level_for(N, p), seed=seed)
    for k in insertion_order(keys, "random", seed):
        sl.insert(k)
    st = sl.stats
    out = np.empty(len(keys), dtype=np.int64)
    for i, k in enumerate(keys):
        before = st.right_moves + st.down_moves
        sl.search(k)
        out[i] = st.right_moves + st.down_moves - before
    return out


def run() -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """Return a summary table and the pooled path lengths per p."""
    pooled: dict[str, np.ndarray] = {}
    rows = []
    for label, p in PS:
        per_seed = [path_lengths(p, seed) for seed in SEEDS]
        allv = np.concatenate(per_seed)
        pooled[label] = allv
        L = pugh_L(N, p)
        var_ub = (1 - p) * L / p**2 + p / (1 - p) ** 2 + (2 * p - 1) / p**2
        row = {"p_label": label, "p": p, "n": N, "searches": len(allv),
               "mean": allv.mean(), "sd": allv.std(), "seed_mean_sd": float(np.std([v.mean() for v in per_seed], ddof=1)),
               "median": float(np.median(allv)), "p99": float(np.percentile(allv, 99)), "max": int(allv.max()),
               "pugh_expected_bound": pugh_path_bound(N, p), "pugh_upper_bound_sd": var_ub**0.5}
        for r in (1.5, 2.0, 3.0):
            row[f"P(path > {r} x mean)"] = float((allv > r * allv.mean()).mean())
        rows.append(row)
    return pd.DataFrame(rows), pooled


def plot(summary: pd.DataFrame, pooled: dict[str, np.ndarray]) -> None:
    """(a) histograms with means and bounds; (b) empirical tail probability."""
    setup_style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.3))
    for label, _ in PS:
        v = pooled[label]
        bins = np.arange(v.min(), v.max() + 2) - 0.5
        ax1.hist(v, bins=bins, density=True, histtype="step", linewidth=1.5, color=PCOLORS[label], label=f"p={label}")
        r = summary[summary.p_label == label].iloc[0]
        ax1.axvline(r["mean"], color=PCOLORS[label], linestyle="-", alpha=0.5, linewidth=1)
        ax1.axvline(r["pugh_expected_bound"], color=PCOLORS[label], linestyle="--", alpha=0.9, linewidth=1)
    ax1.plot([], [], color="grey", linestyle="-", alpha=0.5, label="measured mean")
    ax1.plot([], [], color="grey", linestyle="--", label="bound L(n)/p + 1/(1-p)")
    ax1.set_xlabel("search path length")
    ax1.set_ylabel("fraction of searches")
    ax1.set_title(f"(a) Distribution of path lengths, n = 2^16")
    ax1.legend(loc="upper right")
    for label, _ in PS:
        v = pooled[label]
        tail = [(v > r * v.mean()).mean() for r in RATIOS]
        ax2.semilogy(RATIOS, np.maximum(tail, 1e-7), color=PCOLORS[label], label=f"p={label}")
    ax2.axhline(1 / len(pooled[PS[0][0]]), color="grey", linestyle=":", label="resolution (1 / #searches)")
    ax2.set_ylim(1e-7, 1.5)
    ax2.set_xlabel("ratio r of path length to its mean")
    ax2.set_ylabel("P(path length > r x mean)")
    ax2.set_title("(b) Empirical tail (cf. Pugh's Figure 8)")
    ax2.legend(loc="lower left")
    fig.text(0.5, -0.02, "Pooled over 5 seeds x 65 536 searches per p.", ha="center", fontsize=8.5)
    save_figure(fig, "exp6_variability")


def main() -> None:
    """Run the experiment and save CSVs + figure."""
    sw = Stopwatch("exp6")
    summary, pooled = run()
    save_csv(summary, "exp6_variability")
    hist_rows = []
    for label, v in pooled.items():
        values, counts = np.unique(v, return_counts=True)
        hist_rows += [{"p_label": label, "path_length": int(a), "count": int(c)} for a, c in zip(values, counts)]
    save_csv(pd.DataFrame(hist_rows), "exp6_variability_histogram")
    plot(summary, pooled)
    sw.done()


if __name__ == "__main__":
    main()
