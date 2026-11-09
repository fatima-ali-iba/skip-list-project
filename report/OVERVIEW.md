# Project overview: Skip lists (Pugh 1990) and follow-up work

> **This is a guide to the project, not report text.** It explains what was
> built, what the experiments found and what is still left to do, so that
> anyone can get oriented in about 15 minutes. Do not copy it into the
> report. Fatima writes the report herself; `report/REPORT_SKELETON.md` shows
> where each piece of material belongs.

Paper numbers [1]–[8] follow the proposal's reference list and match the
files in `papers/`. Every number below comes from `results/summary.md` or the
CSV files in `results/`, and the source is named each time.

---

## 1. What the project is about

**The problem (the "ordered dictionary").** Keep a set of keys in sorted
order so you can search, insert and delete in O(log n) time, and also walk
the keys in order or ask for every key between two values. A plain sorted
linked list is easy to update but needs O(n) time to search. Balanced
binary search trees (AVL, red-black) get O(log n), but only by *rebalancing*
with rotations, which comes with many special cases and is hard to code
correctly.

**Pugh's idea [1].** Start from a sorted linked list (level 1). Give each
node extra "express lane" pointers at random: with probability p a node also
gets a level-2 pointer, with probability p² a level-3 pointer, and so on.
Searching starts in the top lane, runs right while the next key is smaller,
and drops down a lane otherwise. No rebalancing is ever needed. Because the
randomness comes from the algorithm's own coin flips, not from the input,
the expected O(log n) cost holds for *every* input order.

**The main result [1].** Expected search cost ≤ L(n)/p + 1/(1−p) + 1
comparisons, where L(n) = log_{1/p} n, and on average 1/(1−p) pointers per
node. Pugh proves the search bound with an elegant "backwards" argument:
walk the search path in reverse, and at each step it goes up with
probability p or left with probability 1−p.

**Follow-up work covered by the project.**
- **Deterministic skip lists [3]** (Munro, Papadakis, Sedgewick 1992): no
  coin flips, guaranteed O(log n) worst case. They correspond exactly to
  2-3-4 trees.
- **Learning-augmented skip lists [7]** (Fu et al., ICLR 2025): use
  predictions of how often each key will be searched to put popular keys
  higher, so they're found sooner.
- Discussion only: Pugh's Cookbook [2], biased skip lists [4] (paper
  missing), S3 [5], Jiffy [6] and the B-skiplist [8].

---

## 2. What was built

All the code is in `src/skipproj/`. Every structure counts its own work
(comparisons, pointer moves, pointer writes and, for AVL, rotations) through
`stats.py`, so the experiments measure cost directly, not just time.

- **Pugh's skip list** (`skiplist.py`, paper [1]). A direct translation of
  Pugh's pseudocode (his Figs. 2, 4, 5): `random_level`, MaxLevel = L(N),
  and search, insert and delete using the *update vector* (the last node
  visited on each level, where the new node gets spliced in). Also gives
  sorted iteration and `range_query(lo, hi)`. One difference: it stores a
  set, so inserting an existing key returns False instead of overwriting it.

- **AVL tree** (`avl.py`). The balanced-tree baseline. It has the same
  operations and counters, and also counts rotations, which is exactly the
  rebalancing work skip lists avoid.

- **1-2-3 deterministic skip list** (`det_skiplist.py`, paper [3]). Rule:
  between two consecutive nodes of height ≥ h there must be 1 to 3 nodes of
  height h−1. Insertion is a line-by-line translation of the paper's C code,
  splitting any gap of 3 on the way down. Deletion follows the paper's
  prose, because [3] gives no code for it. `check_invariant()` verifies the
  gap rule, and the tests reproduce the paper's own Figures 3 → 4 → 5
  exactly. The build also fixed one bug in [3]'s code: inserting a key that
  is already present skipped the "add a new top level" step.

- **Learning-augmented skip list and oracles** (`learned.py`, paper [7]).
  The levels are built with [7]'s Algorithm 1: a key predicted to be popular
  is *guaranteed* to reach certain levels (one more level for each doubling
  of its predicted frequency), and above that it flips a fair coin like an
  ordinary skip list. Search uses [7]'s *early-exit* rule: stop as soon as
  the key is seen on any level. There are three oracles: **exact** (true
  frequencies), **noisy** (each frequency multiplied by a random factor
  between ¼ and 4) and **wrong** (frequencies shuffled across keys). The
  build wrote its reading of the paper in `report/fu2025_reading.md`
  *before* coding.

There are 113 tests in `tests/`. They compare every structure with Python's
own set and sorted list on random operation sequences, check edge cases, and
reproduce figures from the papers.

---

## 3. How to run it and where the output goes

Full instructions are in [`README.md`](../README.md). In short, from the
project folder:

```bash
.venv/bin/python -m pytest                           # 113 tests, ~1 s
cd experiments && ../.venv/bin/python run_all.py     # all 8 experiments, ~9 min
cd .. && .venv/bin/python report/draw_running_example.py
```

- `results/`: one CSV and one PNG per experiment, plus `summary.md` (the
  numbers to quote).
- `report/figures/`: final copies of the experiment figures (`exp1`–`exp8`)
  and the running-example drawings (`ex1`–`ex6`).
- `report/`: `notes.md` (derivations and citations), `running_example.md`,
  `fu2025_reading.md` and `coverage.md`.

---

## 4. What the experiments found

All are averaged over 5 seeds unless stated. "Comparisons" means key
comparisons per operation.

### Exp 1: Does search cost grow like log n, and stay under Pugh's bound?

**Yes.** At n = 10⁶ a skip list search takes 39.62 comparisons (p = ½) and
38.05 (p = ¼), below Pugh's bound of 42.86 and 42.20. AVL takes 29.48 and
the 1-2-3 list 29.78. Skip lists make 1.3–1.4× as many comparisons as AVL,
which Pugh himself notes. *(results/summary.md §1)*

![exp1](figures/exp1_search_cost.png)

### Exp 2: Is the space linear, with 1/(1−p) pointers per node?

**Yes, very precisely.** Measured pointers per node match 1/(1−p) to within
0.1% for every p from 0.05 to 0.8 (p = ½: 2.0011; p = ¼: 1.3340), and they
don't change with n. *(results/summary.md §2–3)*

![exp2](figures/exp2_space.png)

### Exp 3: Does Pugh's table of p values reproduce?

**Yes.** Pointers per node: 2.001, 1.582, 1.334, 1.143, 1.067 for p = ½, 1/e,
¼, ⅛, 1/16 (Pugh: 2, 1.58, 1.33, 1.14, 1.07). Normalised search cost: 1.000,
0.911, 0.994, 1.259, 1.793 (Pugh: 1, 0.94, 1, 1.33, 2). p = 1/e is the
cheapest, as Pugh says. For small p the measured cost is a bit lower than
Pugh's column, because his table keeps only the leading L(n)/p term.
*(results/exp3_p_table.md)*

![exp3](figures/exp3_p_table.png)

### Exp 4: Does insertion order matter?

**For the finished structure, no. For each insert, yes.** At n = 10⁵,
searching afterwards costs about 33 comparisons whether keys were inserted
in random (33.25), sorted (33.75) or reverse (32.94) order. But each
*insert* costs 31.06 (random), 33.20 (sorted) or only 17.05 (reverse),
because reverse-sorted keys always land at the front. The skip list does 0
rotations. AVL does 0.70 per insert on random input and 1.00 on sorted or
reverse input. *(results/summary.md §4)*

![exp4](figures/exp4_insertion_order.png)

### Exp 5: Is an update "a search plus a little work per level"?

**Yes.** At n = 10⁵ (p = ½): search 33.26, insert 33.22 and delete 33.22
comparisons, i.e. the same path. Pointer writes per insert/delete are 4.01 /
2.01 for p = ½ (theory 4 / 2) and 2.66 / 1.33 for p = ¼ (theory 2.67 /
1.33), and don't grow with n. *(results/summary.md §5)*

![exp5](figures/exp5_update_cost.png)

### Exp 6: How much does search cost vary?

**Smaller p means much more spread.** At n = 2¹⁶ the standard deviation of
the search path is 4.86 (p = ½), 8.54 (p = ¼) and 13.70 (p = ⅛). Paths longer
than twice the mean occur 0.0006%, 0.38% and 1.59% of the time. This is why
Pugh suggests p = ½ when variability matters. *(results/summary.md §6)*

![exp6](figures/exp6_variability.png)

### Exp 7: Does the learning-augmented skip list [7] help on skewed queries?

**Yes when queries are very skewed, no when they aren't, and wrong
predictions cost little.** At n = 10⁵ and Zipf skew s = 2, the exact oracle
needs 8.68 comparisons vs 46.24 for the standard list (0.19×), and the noisy
oracle 11.42 (0.25×). The wrong oracle needs 51.52 (1.11×), and stays within
1.07–1.12× of standard at every skew. At s = 0.5 the oracle gives no
benefit. At s = 2 the exact oracle's cost stays flat as n grows (path length
3.51, 4.21, 4.19 for n = 10³, 10⁴, 10⁵), while the standard list's grows
(14.68, 23.25, 29.91). *(results/summary.md §7)*

**Important catch:** the gain only appears with [7]'s *early-exit* search.
With Pugh's search, which always goes down to level 1, the learned levels
give nothing (34.55 vs 34.12 comparisons at s = 2). The standard list makes
more comparisons with early exit (~46) than with Pugh's search (~33),
because of the extra equality test at each step.

![exp7](figures/exp7_learned.png)

### Exp 8: Which is faster in practice, skip list or AVL?

**Skip list for updates, AVL for search** (pure Python, random order, µs per
operation; each seed is the median of repeated runs, averaged over seeds as in
the figure, *results/summary.md §8*):

| n | insert: skip / AVL | search: skip / AVL | delete: skip / AVL |
|---|---|---|---|
| 10³ | 1.41 / 3.13 | 0.90 / 0.45 | 1.23 / 2.72 |
| 10⁵ | 2.65 / 5.45 | 2.47 / 0.83 | 2.77 / 4.99 |
| 10⁶ (1 seed) | 3.89 / 6.83 | 4.08 / 1.40 | 4.21 / 6.58 |

Skip lists insert and delete about 1.6–2.4× faster because there's no
rebalancing. AVL searches 2–3× faster because it makes ~25% fewer
comparisons and each step costs less. Sorted and reverse orders give the
same picture.

![exp8](figures/exp8_wallclock.png)

---

## 5. Where the papers disagree with the proposal

The papers take priority. Each item says what to change in the report.

1. **"O(1) expected search for Zipfian queries" [7].** [7] proves this only
   for skew **s > 1** (Lemma 2.3, Cor. 2.4); for s ≤ 1 it is O(log n). Exp 7
   agrees. → *State the s > 1 condition.*
2. **"Within a constant factor when predictions are wrong" [7].** In [7]
   this is a *remark* after Lemma 2.5, not a theorem, and the formal
   noisy-oracle lemma only limits *under*-estimates. → *Call it a remark,
   and describe the noisy-oracle condition accurately.*
3. **"Near-optimal" [7].** Means roughly 2× the entropy plus 20, with
   probability ≥ 0.99 (Theorems 2.1–2.2). → *Give the precise form.*
4. **[7] needs early-exit search.** The proposal says predictions set the
   levels; that's true, but the speed-up also depends on stopping as soon as
   the key is found. With Pugh's search there is no gain. → *Add one
   sentence; the proposal doesn't mention this.*
5. **Insertion order (proposal §1).** The finished structure, and so the
   search cost, doesn't depend on order, but the cost of each insert does
   (reverse 17 vs random 31 comparisons). → *Say "the structure" rather than
   "the cost" doesn't depend on order.*
6. **1-2-3 skip list comparisons [3].** The paper says about 1.2 lg n; we
   measure 1.49 lg n at n = 10⁶. [3] doesn't say how it counts comparisons,
   so this is unreproduced, not wrong. → *Mention it carefully, or leave the
   1.2 out.*
7. **Proposal §3.3 "climbing to L(n) costs at most L(n)/p".** Pugh's
   sharper bound is (L(n)−1)/p. It's consistent, just looser. → *Optional
   fix.*
8. **Redis sorted sets.** None of the reference papers mention Redis. →
   *Cite Redis documentation or source code, or drop it.*
9. **Biased skip lists [4].** The paper couldn't be downloaded, and no other
   paper describes it. → *Get the paper through the IBA library, or keep the
   sentence very short and say it is unverified.*

Confirmed as written: Pugh's theorem constants and Table 1, 1-2-3 ↔ 2-3-4
trees, the B-skiplist's 2–9× (measured on 128 threads), and the S3 and Jiffy
descriptions. Details are in `report/notes.md` ("Where the papers and the
proposal disagree") and `report/coverage.md` (Flags).

---

## 6. Where the build deviated from the spec

- **Smaller sizes to fit ~10 minutes.** Experiments 2–7 stop at n = 10⁵
  (exp 6 uses n = 2¹⁶ to match Pugh's Figure 8). Exp 8 uses 3 seeds at
  n = 10⁵ and a single seed and run at n = 10⁶. Exp 1 runs the full
  10³–10⁶ with 5 seeds. *(README.md, results/summary.md "Sizes actually
  used")*
- **Set semantics:** a duplicate insert returns False rather than
  overwriting.
- **[3] fixes:** the duplicate-key bug fix, and deletion from prose (see
  §2).
- **[7] is static:** Algorithm 1 builds the list in one go. Keys inserted
  later get ordinary random levels; that's the build's choice, not the
  paper's.

---

## 7. What's still left

- **Write the report.** On purpose, nothing here is report prose. Use
  `report/REPORT_SKELETON.md`.
- **"Open directions"** (proposal §6, Discussion) is not covered; it needs
  Fatima's own thinking. `coverage.md` suggests a dynamic learned skip list
  (since [7] is static) and cache behaviour (cf. [8]).
- **[4] Biased skip lists** is missing (`papers/MISSING.txt`). Get it from
  the library or keep the claim minimal.
- **Redis sorted sets** needs an outside citation.
- **Fix the proposal's wording** in the places listed in §5 above.
