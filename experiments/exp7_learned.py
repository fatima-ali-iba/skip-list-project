"""Experiment 7: learning-augmented vs standard skip list on Zipfian queries [7].

Part A (skew): n = 100 000 keys; query frequencies Zipf with exponent
s = 0.5 .. 2.0 (ranks assigned to keys at random); 50 000 queries drawn from
the true distribution. Compared: a standard skip list (p = 1/2,
MaxLevel = L(n)) [1] and the learning-augmented skip list of [7]
(Algorithm 1) built from an exact, a noisy (factors in [1/4, 4]) and a wrong
(shuffled) oracle. All four are searched with the procedure [7] describes in
Section 1 (stop as soon as the target is met on any level; see
``early_exit_search``), so only the levels differ. Pugh's search [1], which
always drops to level 1, is also measured for every variant and saved in the
CSV (``pugh_*`` columns).
Reported: average comparisons and search steps (path length = the "search
time" of [7]) per query. Panel (a) plots steps, because its reference lines
are bounds on steps;
reference lines: the entropy H(f), a lower bound on the search time of any
skip list ([7], Theorem 2.2), and the consistency bound
20 + 2 sum_i f_i min(log2 1/p_i, log2 n) ([7], Theorem 2.1) for the exact
oracle.

Part B (cost vs n at fixed skew): n = 10^3 .. 10^5, s = 0.5 and 2.0, exact
oracle vs standard, showing near-constant cost for s > 1 ([7], Corollary 2.4).

5 seeds throughout.
"""

from __future__ import annotations

import math

from common import COLORS, SEEDS, Stopwatch, mean_std, save_csv, save_figure, setup_style

import matplotlib.pyplot as plt
import pandas as pd

from skipproj import ExactOracle, LearnedSkipList, NoisyOracle, ShuffledOracle, SkipList, max_level_for
from skipproj.learned import early_exit_search
from skipproj.workloads import entropy_bits, insertion_order, make_keys, sample_queries, zipf_frequencies

N = 100_000
QUERIES = 50_000
SKEWS = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
NS_B = [1_000, 10_000, 100_000]
SKEWS_B = [0.5, 2.0]
NOISE_C = 4.0
VARIANTS = ["standard", "exact oracle", "noisy oracle", "wrong oracle"]


def build_variant(variant: str, keys: list[int], freq: dict[int, float], seed: int) -> SkipList:
    """Build the standard or learned skip list for one variant."""
    if variant == "standard":
        sl = SkipList(p=0.5, max_level=max_level_for(len(keys), 0.5), seed=seed)
        for k in insertion_order(keys, "random", seed):
            sl.insert(k)
        return sl
    oracle = {"exact oracle": ExactOracle(freq),
              "noisy oracle": NoisyOracle(freq, c=NOISE_C, seed=seed + 100),
              "wrong oracle": ShuffledOracle(freq, seed=seed + 200)}[variant]
    return LearnedSkipList(keys, oracle.predict(keys), seed=seed)


def consistency_bound(freq: dict[int, float], preds: dict[int, float], n: int) -> float:
    """[7] Theorem 2.1: 20 + 2 sum_i f_i min(log2(1/p_i), log2 n)."""
    total = 0.0
    for k, f in freq.items():
        p = preds[k]
        total += f * min(math.log2(1 / p) if p > 0 else math.inf, math.log2(n))
    return 20 + 2 * total


def measure(sl: SkipList, queries: list[int], early_exit: bool) -> tuple[float, float]:
    """Average comparisons and path length over ``queries`` with [7]'s early-exit search or Pugh's search."""
    sl.stats.reset()
    for q in queries:
        if early_exit:
            early_exit_search(sl, q)
        else:
            SkipList.search(sl, q)
    st = sl.stats
    return st.comparisons / len(queries), (st.right_moves + st.down_moves) / len(queries)


def run_part(ns: list[int], skews: list[float], variants: list[str], part: str) -> pd.DataFrame:
    """Measure every (n, s, variant, seed) combination."""
    rows = []
    for n in ns:
        for s in skews:
            for seed in SEEDS:
                keys = make_keys(n, seed)
                freq = zipf_frequencies(keys, s, seed)
                queries = sample_queries(freq, QUERIES, seed + 1)
                h = entropy_bits(freq)
                bound = consistency_bound(freq, freq, n)
                for variant in variants:
                    sl = build_variant(variant, keys, freq, seed)
                    cmp_, path = measure(sl, queries, early_exit=True)
                    pcmp, ppath = measure(sl, queries, early_exit=False)
                    rows.append({"part": part, "n": n, "s": s, "seed": seed, "variant": variant,
                                 "mean_comparisons": cmp_, "mean_path_length": path,
                                 "pugh_mean_comparisons": pcmp, "pugh_mean_path_length": ppath, "levels": sl.level,
                                 "entropy_bits": h, "thm21_bound_exact": bound})
            print(f"  part {part}: n={n:,} s={s} done")
    return pd.DataFrame(rows)


def plot(df: pd.DataFrame) -> None:
    """(a) comparisons vs skew; (b) wrong/standard ratio; (c) cost vs n."""
    setup_style()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    a = df[df.part == "A"]
    ax = axes[0]
    for v in VARIANTS:
        g = mean_std(a[a.variant == v], ["s"], "mean_path_length")
        ax.errorbar(g["s"], g["mean"], yerr=g["std"], marker="o", capsize=3, color=COLORS[v], label=v if v != "standard" else "standard skip list (p=1/2)")
    h = a.groupby("s")["entropy_bits"].mean()
    ax.plot(h.index, h.values, "k:", label="entropy H(f) [7, Thm 2.2]")
    b = a.groupby("s")["thm21_bound_exact"].mean()
    ax.plot(b.index, b.values, "--", color=COLORS["exact oracle"], alpha=0.6, label="Thm 2.1 bound (exact) [7]")
    ax.set_xlabel("Zipf exponent s")
    ax.set_ylabel("search steps per query (right moves + drops)")
    ax.set_title(f"(a) Search time (steps) vs skew (n = {N:,})")
    ax.set_ylim(0, 75)
    ax.legend(loc="upper right", fontsize=7.5, ncol=2)

    ax = axes[1]
    piv = a.pivot_table(index=["s", "seed"], columns="variant", values="mean_comparisons").reset_index()
    for v in ["exact oracle", "noisy oracle", "wrong oracle"]:
        piv["ratio"] = piv[v] / piv["standard"]
        g = mean_std(piv, ["s"], "ratio")
        ax.errorbar(g["s"], g["mean"], yerr=g["std"], marker="o", capsize=3, color=COLORS[v], label=v)
    ax.axhline(1.0, color="black", linewidth=1, alpha=0.6)
    ax.set_xlabel("Zipf exponent s")
    ax.set_ylabel("comparisons relative to standard skip list")
    ax.set_title("(b) Ratio to the standard skip list")
    ax.legend(loc="lower left")

    ax = axes[2]
    bpart = df[df.part == "B"]
    for s, ls in zip(SKEWS_B, ["--", "-"]):
        for v in ["standard", "exact oracle"]:
            g = mean_std(bpart[(bpart.s == s) & (bpart.variant == v)], ["n"], "mean_comparisons")
            ax.errorbar(g["n"], g["mean"], yerr=g["std"], marker="o", linestyle=ls, capsize=3, color=COLORS[v], label=f"{v}, s={s}")
    ax.set_xscale("log")
    ax.set_xlabel("number of keys n")
    ax.set_ylabel("comparisons per query")
    ax.set_title("(c) Cost vs n at fixed skew")
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left")
    fig.text(0.5, -0.02, "All variants use the early-exit search of [7]. Error bars: ±1 s.d. over 5 seeds. Noisy oracle: each frequency times a factor in [1/4, 4]; wrong oracle: frequencies shuffled across keys.",
             ha="center", fontsize=8.5)
    save_figure(fig, "exp7_learned")


def main() -> None:
    """Run both parts and save CSV + figure."""
    sw = Stopwatch("exp7")
    df_a = run_part([N], SKEWS, VARIANTS, "A")
    df_b = run_part(NS_B, SKEWS_B, ["standard", "exact oracle"], "B")
    df = pd.concat([df_a, df_b], ignore_index=True)
    save_csv(df, "exp7_learned")
    plot(df)
    sw.done()


if __name__ == "__main__":
    main()
