"""Draw the running-example figures (report/figures/ex*.png) in our own notation.

Every structure is built with the real package code, so the pictures show
exactly what the implementation does. Run from the project root:

    python report/draw_running_example.py

It also prints the numbers quoted in report/running_example.md.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

from skipproj import DeterministicSkipList, ExactOracle, LearnedSkipList, SkipList  # noqa: E402
from skipproj.learned import early_exit_search, learned_levels  # noqa: E402

FIG = ROOT / "report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

KEYS = [3, 7, 12, 19, 24, 31, 38, 45, 52, 60]
SEED = 859  # gives levels [1, 3, 2, 1, 1, 1, 4, 1, 1, 2] with p = 1/2, MaxLevel = 4
LEARNED_SEED = 24  # construction seed for the learned list (typical coin flips)
FREQ_COUNTS = {45: 40, 12: 20, 60: 10, 3: 6, 7: 4, 19: 4, 24: 4, 31: 4, 38: 4, 52: 4}  # out of 100 queries

BOX_W, BOX_H = 0.62, 0.42
PATH_COLOR = "#d62728"
NEW_COLOR = "#2ca02c"
OLD_COLOR = "#9e9e9e"


# --------------------------------------------------------------------------- drawing helpers
def draw_list(ax, keys, levels, max_level, *, path=None, highlight=None, faded=None, new_links=None,
              removed_links=None, update=None, header_label="head", final_step=None, bypass=None):
    """Draw a skip list: header at x=0, keys at x=1..n, NIL at x=n+1.

    ``path`` is a list of (x, level) points drawn as red arrows.
    ``highlight`` maps x -> colour for whole towers. ``update`` maps level -> x of update[level].
    ``final_step`` is a dashed arrow ((x1, l1), (x2, l2)) for Pugh's last x := x.forward[1].
    """
    n = len(keys)
    xs = list(range(1, n + 1))
    highlight = highlight or {}
    faded = faded or set()
    tall = [max_level] + list(levels) + [max_level]
    # boxes
    for x, h in zip([0] + xs + [n + 1], tall):
        colour = highlight.get(x, "white")
        for lv in range(1, h + 1):
            ax.add_patch(Rectangle((x - BOX_W / 2, lv - BOX_H / 2), BOX_W, BOX_H, facecolor=colour,
                                   edgecolor=OLD_COLOR if x in faded else "black", linewidth=1, linestyle="--" if x in faded else "-"))
    # forward pointers
    for lv in range(1, max_level + 1):
        pos = [0] + [x for x, h in zip(xs, levels) if h >= lv] + [n + 1]
        for a, b in zip(pos, pos[1:]):
            colour, lw, ls = "#444444", 1.0, "-"
            if new_links and (a, b, lv) in new_links:
                colour, lw = NEW_COLOR, 2.0
            if removed_links and (a, b, lv) in removed_links:
                colour, ls = OLD_COLOR, ":"
            ax.add_patch(FancyArrowPatch((a + BOX_W / 2, lv), (b - BOX_W / 2, lv), arrowstyle="-|>", mutation_scale=9,
                                         color=colour, linewidth=lw, linestyle=ls))
    # search path
    if path:
        for (x1, l1), (x2, l2) in zip(path, path[1:]):
            if l1 == l2:  # horizontal move: drawn just above the level's pointers
                start, end = (x1 + 0.1, l1 + 0.3), (x2 - 0.1, l2 + 0.3)
            else:  # drop to the level below
                start, end = (x1 + 0.12, l1 - BOX_H / 2), (x2 + 0.12, l2 + BOX_H / 2)
            ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=11, color=PATH_COLOR, linewidth=2.2))
    if final_step:
        (x1, l1), (x2, l2) = final_step
        ax.add_patch(FancyArrowPatch((x1 + 0.1, l1 + 0.3), (x2 - 0.1, l2 + 0.3), arrowstyle="-|>", mutation_scale=11,
                                     color=PATH_COLOR, linewidth=1.6, linestyle="--"))
    for (a, b, lv) in bypass or ():  # new pointers that skip a deleted node, drawn below the level
        ax.add_patch(FancyArrowPatch((a + 0.1, lv - BOX_H / 2), (b - 0.1, lv - BOX_H / 2), arrowstyle="-|>", mutation_scale=10,
                                     color=NEW_COLOR, linewidth=2.0, connectionstyle="arc3,rad=0.25"))
    if update:
        for lv, x in update.items():
            ax.text(x, lv + BOX_H / 2 + 0.04, f"update[{lv}]", ha="center", va="bottom", fontsize=6.5, color="#1f77b4")
    labels = [header_label] + [str(k) for k in keys] + ["NIL"]
    for x, lab in zip([0] + xs + [n + 1], labels):
        ax.text(x, 0.3, lab, ha="center", va="top", fontsize=9, fontweight="bold" if x in highlight else "normal")
    for lv in range(1, max_level + 1):
        ax.text(-0.75, lv, f"L{lv}", ha="right", va="center", fontsize=8, color="#555555")
    ax.set_xlim(-1.6, n + 1.7)
    ax.set_ylim(-0.2, max_level + 0.8)
    ax.set_aspect("equal")
    ax.axis("off")


def pugh_search_path(keys, levels, level, target):
    """Positions visited by Pugh's search [1, Fig. 2] as (x, level) pairs, and comparisons made."""
    path = [(0, level)]
    x = 0
    comparisons = 0
    for lv in range(level, 0, -1):
        while True:
            nxt = next((i + 1 for i in range(x, len(keys)) if levels[i] >= lv), len(keys) + 1)
            nxt_key = keys[nxt - 1] if nxt <= len(keys) else math.inf
            comparisons += 1
            if nxt_key < target:
                x = nxt
                path.append((x, lv))
            else:
                break
        if lv > 1:
            path.append((x, lv - 1))
    comparisons += 1  # final equality test
    return path, comparisons


def save(fig, name):
    """Save a figure to report/figures/<name>."""
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote report/figures/{name}")


# --------------------------------------------------------------------------- figures
def main() -> None:
    """Build the running example and draw figures Ex. 1-6."""
    sl = SkipList(p=0.5, max_level=4, seed=SEED)
    for k in KEYS:
        sl.insert(k)
    levels = sl.node_levels()
    print("levels:", dict(zip(KEYS, levels)))

    # 1. structure
    fig, ax = plt.subplots(figsize=(10, 3.2))
    draw_list(ax, KEYS, levels, 4)
    ax.set_title("Ex. 1  Running example: 10 keys, p = 1/2, MaxLevel = 4 (levels from the seeded coin flips)")
    save(fig, "ex1_structure.png")

    # 2. search for 45
    path, comps = pugh_search_path(KEYS, levels, sl.level, 45)
    sl.stats.reset()
    assert sl.search(45)
    assert sl.stats.comparisons == comps
    print("search 45: comparisons", comps, "right", sl.stats.right_moves, "down", sl.stats.down_moves)
    fig, ax = plt.subplots(figsize=(10, 3.2))
    draw_list(ax, KEYS, levels, 4, path=path, highlight={KEYS.index(45) + 1: "#ffd8d8"},
              final_step=(path[-1], (KEYS.index(45) + 1, 1)))
    ax.set_title(f"Ex. 2  Search(45): {sl.stats.right_moves} right moves, {sl.stats.down_moves} drops, {comps} comparisons (dashed: final x := x.forward[1])")
    save(fig, "ex2_search.png")

    # 3. insert 28 (its level comes from the same seeded generator)
    before_levels = list(levels)
    sl.stats.reset()
    sl.insert(28)
    keys2 = sorted(KEYS + [28])
    levels2 = sl.node_levels()
    new_lvl = levels2[keys2.index(28)]
    print("insert 28: level", new_lvl, "comparisons", sl.stats.comparisons, "pointer updates", sl.stats.pointer_updates)
    xnew = keys2.index(28) + 1
    update = {}
    for lv in range(1, new_lvl + 1):
        left = [i + 1 for i, (k, h) in enumerate(zip(keys2, levels2)) if k < 28 and h >= lv]
        update[lv] = left[-1] if left else 0
    new_links = set()
    for lv in range(1, new_lvl + 1):
        right = next((i + 1 for i, (k, h) in enumerate(zip(keys2, levels2)) if k > 28 and h >= lv), len(keys2) + 1)
        new_links |= {(update[lv], xnew, lv), (xnew, right, lv)}
    fig, ax = plt.subplots(figsize=(11, 3.3))
    draw_list(ax, keys2, levels2, 4, highlight={xnew: "#d8f5d8"}, new_links=new_links, update=update)
    ax.set_title(f"Ex. 3  Insert(28): new node of level {new_lvl}; update vector shown; "
                 f"{sl.stats.pointer_updates} pointer writes (green)")
    save(fig, "ex3_insert.png")

    # 4. delete 12
    sl.stats.reset()
    x12 = keys2.index(12) + 1
    lvl12 = levels2[keys2.index(12)]
    upd_del = {}
    for lv in range(1, lvl12 + 1):
        left = [i + 1 for i, (k, h) in enumerate(zip(keys2, levels2)) if k < 12 and h >= lv]
        upd_del[lv] = left[-1] if left else 0
    removed = set()
    bypass = set()
    for lv in range(1, lvl12 + 1):
        right = next((i + 1 for i, (k, h) in enumerate(zip(keys2, levels2)) if k > 12 and h >= lv), len(keys2) + 1)
        removed |= {(upd_del[lv], x12, lv), (x12, right, lv)}
        bypass.add((upd_del[lv], right, lv))
    sl.delete(12)
    print("delete 12: comparisons", sl.stats.comparisons, "pointer updates", sl.stats.pointer_updates)
    fig, ax = plt.subplots(figsize=(11, 3.3))
    draw_list(ax, keys2, levels2, 4, faded={x12}, removed_links=removed, update=upd_del, bypass=bypass)
    ax.set_title(f"Ex. 4  Delete(12): each update[i].forward[i] is re-pointed past 12 (green); {sl.stats.pointer_updates} pointer writes")
    save(fig, "ex4_delete.png")

    # 5. the same 10 keys in a top-down 1-2-3 skip list [3], inserted in increasing order
    dsl = DeterministicSkipList()
    for k in KEYS:
        dsl.insert(k)
    dsl.check_invariant()
    heights = dsl.element_heights()
    dlev = [heights[k] for k in KEYS]
    print("1-2-3 heights (sorted inserts):", heights, "head height", dsl.height())
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 5.6), gridspec_kw={"height_ratios": [1.1, 1]})
    top = max(dlev) + 1
    draw_list(ax1, KEYS, dlev, top)
    ax1.set_title("Ex. 5  The same keys in a 1-2-3 skip list [3] (inserted in increasing order): every gap holds 1-3 nodes")
    draw_234_tree(ax2, KEYS, dlev)
    save(fig, "ex5_123_skiplist.png")

    # 6. learned skip list [7] with the given frequencies
    total = sum(FREQ_COUNTS.values())
    freq = {k: c / total for k, c in FREQ_COUNTS.items()}
    preds = ExactOracle(freq).predict(KEYS)
    n = len(KEYS)
    d = [max(0, 1 + math.floor(math.log2(n * p))) if p > 0 else 0 for p in preds]  # [7], Lemma B.3
    lsl = LearnedSkipList(KEYS, preds, seed=LEARNED_SEED)
    llev = lsl.node_levels()
    tops = learned_levels(preds, random.Random(LEARNED_SEED))
    assert [t + 1 for t in tops] == llev
    print("learned: d_i (paper levels)", dict(zip(KEYS, d)), "Pugh levels", dict(zip(KEYS, llev)))
    lsl.stats.reset()
    early_exit_search(lsl, 45)
    ee = lsl.stats.snapshot()
    lsl.stats.reset()
    SkipList.search(lsl, 45)
    pu = lsl.stats.snapshot()
    print("learned search 45: early-exit", ee, "Pugh", pu)
    fig, ax = plt.subplots(figsize=(10, 3.9))
    hl = {KEYS.index(k) + 1: c for k, c in [(45, "#ffd8d8"), (12, "#ffe9c7"), (60, "#fff6c7")]}
    epath = early_exit_path(KEYS, llev, lsl.level, 45)
    # The last step only looks at x.forward[lv] and finds the key; it is not a move,
    # so draw it dashed like Pugh's final step in Ex. 2.
    draw_list(ax, KEYS, llev, max(llev), highlight=hl, path=epath[:-1], final_step=(epath[-2], epath[-1]))
    for i, k in enumerate(KEYS):
        ax.text(i + 1, -0.35, f"{FREQ_COUNTS[k]}%", ha="center", va="top", fontsize=7.5, color="#555555")
    ax.text(-0.75, -0.35, "f:", ha="right", va="top", fontsize=7.5, color="#555555")
    ax.set_ylim(-0.7, max(llev) + 0.8)
    ax.set_title(f"Ex. 6  Learning-augmented skip list [7], exact oracle (f = query share). 45 is guaranteed level {d[KEYS.index(45)] + 1};\n"
                 f"early-exit search(45) stops on L{lsl.level} after {ee['pointer_moves']} move(s) (dashed: 45 is seen ahead, not moved to); Pugh's search needs {pu['pointer_moves']}")
    save(fig, "ex6_learned.png")


def early_exit_path(keys, levels, level, target):
    """Path of the early-exit search of [7] as (x, level) pairs."""
    path = [(0, level)]
    x = 0
    for lv in range(level, 0, -1):
        while True:
            nxt = next((i + 1 for i in range(x, len(keys)) if levels[i] >= lv), len(keys) + 1)
            nxt_key = keys[nxt - 1] if nxt <= len(keys) else math.inf
            if nxt_key < target:
                x = nxt
                path.append((x, lv))
            elif nxt_key == target:
                path.append((nxt, lv))
                return path
            else:
                break
        if lv > 1:
            path.append((x, lv - 1))
    return path


def draw_234_tree(ax, keys, heights):
    """Draw the 2-3-4 tree corresponding to a 1-2-3 skip list ([3], Fig. 3).

    A tree node at depth t holds the keys of height exactly H - t lying
    between two consecutive keys of greater height (H = max height).
    """
    H = max(heights)
    rows = []
    for h in range(H, 0, -1):
        groups, cur = [], []
        for k, hk in zip(keys, heights):
            if hk > h:
                groups.append(cur)
                cur = []
            elif hk == h:
                cur.append(k)
        groups.append(cur)
        rows.append([g for g in groups if g] if h == H else groups)
    pos = {}
    for depth, groups in enumerate(rows):
        y = H - depth
        width = len(groups)
        for j, g in enumerate(groups):
            x = (j + 0.5) / width * (len(keys) + 1)
            label = "  ".join(str(k) for k in g)
            ax.text(x, y, label, ha="center", va="center", fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.35", facecolor="#eef5ee", edgecolor="#2ca02c"))
            pos[(depth, j)] = (x, y)
    for depth in range(1, len(rows)):
        child = 0
        for j, g in enumerate(rows[depth - 1]):
            for _ in range(len(g) + 1):
                if (depth, child) in pos:
                    x1, y1 = pos[(depth - 1, j)]
                    x2, y2 = pos[(depth, child)]
                    ax.plot([x1, x2], [y1 - 0.2, y2 + 0.2], color="#2ca02c", linewidth=1)
                child += 1
    ax.set_xlim(-0.5, len(keys) + 1.5)
    ax.set_ylim(0.4, H + 0.6)
    ax.axis("off")
    ax.set_title("... and the corresponding 2-3-4 tree (a node of height h with 1-3 keys per gap = a node with 2-4 children)", fontsize=9.5)


if __name__ == "__main__":
    main()
