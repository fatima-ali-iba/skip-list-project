# Report skeleton: Skip Lists (Pugh 1990) and follow-up work

> **A scaffold, not a report.** The section order follows §6 of
> `docs/proposal.pdf`. Each section lists the points to make (in note form),
> where the material is, which figures and numbers belong there, and what to
> watch out for. Write the actual text in the **✍️ Your text** boxes.
>
> Paper numbers [1]–[8] follow the proposal. All numbers come from
> `results/summary.md` (cited as *S§n*) or `results/exp3_p_table.md`.
> "notes §x" means `report/notes.md`, "RE Ex. n" means
> `report/running_example.md`, and "Fu reading" means
> `report/fu2025_reading.md`.

---

## 1. Introduction: the ordered dictionary problem, motivation, history and the main result

**Purpose:** say what problem is solved, why balanced trees are unsatisfying,
and state Pugh's result up front.

**Points to make**
- Ordered dictionary: search / insert / delete in O(log n), with sorted order
  kept for range queries and in-order traversal.
- Sorted linked list: easy updates, O(n) search. Balanced BSTs: O(log n), but
  rotations and many special cases.
- [1] and [3] both note that balanced trees are hard to implement and rarely
  used in practice.
- Skip list idea: random "express lanes", no rebalancing.
- Randomness is internal → expected bounds hold for every input. Caveat: the
  adversary must not see the levels [1].
- History: AVL 1962, red-black 1978, treaps (Aragon–Seidel), Pugh 1990.
- Main theorem stated (see §3): E[search] ≤ L(n)/p + 1/(1−p) + 1;
  1/(1−p) pointers per node.
- Roadmap of the report.

**Sources:** notes §1 "Introduction: the ordered dictionary problem" (incl.
"Why balanced trees are unattractive", "Why the skip list's expected bounds
hold for every input", "History"); [1] first paragraph, "Probabilistic
Philosophy"; [3] §1, §4; proposal §1–§3.

**Figures:** `figures/ex1_structure.png` (*"A skip list on the running
example's 10 keys, p = ½"*), if you want a picture early.

**Numbers to quote:** AVL rotations per insert: 0.70 random, 1.00 sorted
(S§4). Skip list: 0.

**Watch out**
- Insertion order: the *structure* is independent of order; the per-insert
  cost is not (S§4; coverage Flag 7).

✍️ **Your text**

> _(write here)_

---

## 2. The skip list structure and its search, insertion and deletion algorithms

**Purpose:** define the structure and walk through the three algorithms on
one running example.

**Points to make**
- Levels; a level-k node has k forward pointers; header and NIL [1].
- randomLevel: P(level = i) = p^(i−1)(1−p); MaxLevel = L(N) for a size bound
  N.
- Search: right while next < key, else drop; ends with an equality test.
- Update vector: the last node visited per level; insert splices in at
  levels 1..level(node); delete splices out; the list level grows/shrinks.
- Cost of an update = search + work proportional to the node's level.
- Range query / ordered iteration come for free from level 1.

**Sources:** notes §2 "Structure and algorithms [1]"; RE Ex. 1–4; [1] Figs.
2, 4, 5, "Initialization", "Choosing a Random Level"; `src/skipproj/skiplist.py`.

**Figures**
- `figures/ex1_structure.png`: *"Running example: 10 keys, levels from
  seeded coin flips"*
- `figures/ex2_search.png`: *"Search(45): 1 right move, 3 drops, 6
  comparisons"*
- `figures/ex3_insert.png`: *"Insert(28): the update vector and 4 pointer
  writes"*
- `figures/ex4_delete.png`: *"Delete(12): 2 pointer writes"*

**Numbers to quote:** from RE Ex. 2–4 (6 comparisons; 9 comparisons + 4
writes; 6 comparisons + 2 writes).

**Watch out**
- Our implementation is a *set*: a duplicate insert returns False (Pugh's
  overwrites the value). Mention it if you show code.
- Comparison counting: ours = path length + 2; Pugh says path length + 1
  (notes §3.1 item 8). Pick one convention and state it.

✍️ **Your text**

> _(write here)_

---

## 3. Probabilistic analysis: expected search cost, expected space, and the choice of p

**Purpose:** reprove Pugh's bound in full (backwards analysis), derive the
space, and explain the choice of p.

**Points to make**
- Backwards analysis: reverse the path; up with probability p, left with
  probability 1−p. Mark where the independence of levels is used
  (deferred decisions).
- Recurrence C(k) = (1−p)(1 + C(k)) + p(1 + C(k−1)) → C(k) = k/p.
- Climbing to L(n): (L(n)−1)/p; left moves above L(n): 1/p in expectation;
  extra levels above L(n): ≤ 1/(1−p).
- Total L(n)/p + 1/(1−p); comparisons +1.
- Distribution / tail: negative binomial view; Pugh's tail quotes.
- Space: E[level] = Σ p^(i−1) = 1/(1−p) → O(n) total.
- Choice of p: L(n)/p minimised at p = 1/e; Table 1; p = ¼ recommended
  unless variability matters → then p = ½.
- MaxLevel = L(N); start the search at the current top level.

**Sources:** notes §3.1 "Backwards analysis…" (steps 1–9), §3.2
"Distribution of the cost", §3.3 "Expected space", §3.4 "Choice of p and
MaxLevel"; [1] "Analysis of expected search cost" (Fig. 6), box
"Probabilistic analysis" (Fig. 8), "Choosing p" (Table 1), "Determining
MaxLevel"; RE Ex. 2 (the backwards walk on the example).

**Figures**
- `figures/exp1_search_cost.png`: *"Measured search cost vs n, below Pugh's
  bound"*
- `figures/exp2_space.png`: *"Pointers per node vs p, against 1/(1−p)"*
- `figures/exp3_p_table.png`: *"Reproduction of Pugh's Table 1"*
- `figures/exp6_variability.png`: *"Path-length distribution and tail for
  p = ½, ¼, ⅛"*

**Numbers to quote**
- n = 10⁶: 39.62 (p = ½), 38.05 (p = ¼) vs bound 42.86 / 42.20 (S§1).
- Pointers per node match 1/(1−p) within 0.1%; p = ½: 2.0011 (S§2–3).
- Table 1 measured: normalised 1.000 / 0.911 / 0.994 / 1.259 / 1.793 and
  pointers 2.001 / 1.582 / 1.334 / 1.143 / 1.067 (exp3_p_table.md).
- Spread at n = 2¹⁶: sd 4.86 / 8.54 / 13.70; P(> 2× mean) 0.0006% / 0.38% /
  1.59% (S§6).

**Watch out**
- The proposal says "at most L(n)/p" to climb to L(n); Pugh's is (L(n)−1)/p
  (consistent, looser; notes "disagree" item 4).
- Measured normalised costs for small p are below Pugh's column, because his
  table keeps only the L(n)/p term (S§2–3 note).
- The variance formula in [1] bounds an upper-bound variable, not the true
  variance (notes §3.2).

✍️ **Your text**

> _(write here)_

---

## 4. Follow-up work: deterministic skip lists and learning-augmented skip lists

**Purpose:** contrast the randomised approach with a worst-case one [3] and
with a recent prediction-based one [7].

### 4a. 1-2-3 deterministic skip list [3]

**Points to make**
- From a perfectly balanced skip list to the 1-2 rule (↔ 2-3 trees), then
  the 1-2-3 rule (↔ 2-3-4 trees).
- Gap = tree node; gap of 1–3 → 2–4 children.
- Top-down insert: split any gap of 3 on the way down.
- Top-down delete: merge or borrow so that gaps are not minimal.
- Θ(lg n) worst case; representation between a skip list and a BST.
- Not history-independent (shape depends on the order of operations).

**Sources:** notes §4.1; RE Ex. 5; [3] §2, §4 (Figs. 1, 3–7), §5;
`src/skipproj/det_skiplist.py`.

**Figures:** `figures/ex5_123_skiplist.png`: *"The running example's keys as
a 1-2-3 skip list and the matching 2-3-4 tree"*.

**Numbers to quote:** 29.78 comparisons at n = 10⁶ vs AVL 29.48 (S§1).

### 4b. Learning-augmented skip list [7]

**Points to make**
- Oracle gives predicted frequencies p_i.
- Algorithm 1: guaranteed levels d_i = max(0, 1 + ⌊log₂(n p_i)⌋), then fair
  coin flips above (the fallback = a standard p = ½ list).
- Early-exit search.
- Thm 2.1: ≤ 20 + 2 Σ f_i min(log 1/p_i, log n), with probability ≥ 0.99.
- Thm 2.2: lower bound H(f) → within ≈2× of optimal.
- Zipf: O(1) for s > 1 only.
- Noisy oracle, Lemma 2.5; robustness as a remark.
- Static construction only.

**Sources:** notes §4.2; Fu reading (all sections); RE Ex. 6; [7] §1, §1.1,
§2 (Algorithm 1), Lemma 2.3, Cor. 2.4, Lemma 2.5 and remark, App. B;
`src/skipproj/learned.py`.

**Figures:** `figures/ex6_learned.png`: *"Running example with given
frequencies: 45 is guaranteed level 4"*.

**Watch out**
- O(1) only for s > 1 (notes "disagree" item 1).
- Robustness is a remark, not a theorem; the noisy lemma limits only
  under-estimates (item 2).
- "Near-optimal" = ≈2× entropy + 20, with probability ≥ 0.99 (item 2).
- Gain depends on early-exit search (item 3).

✍️ **Your text**

> _(write here)_

---

## 5. Implementation and experimental results

**Purpose:** describe what was implemented and how it was measured, and
present the 8 experiments.

**Points to make**
- Python 3.15, numpy / pandas / matplotlib / pytest only.
- Instrumented counters (comparisons, pointer moves, pointer writes,
  rotations).
- 113 tests against Python's set and sorted list; the paper's figures
  reproduced for [3].
- Seeds 0–4; mean ± sd error bars.
- Sizes used and why (pure Python, ~10 min budget).
- One short paragraph per experiment: question → result → link to theory.

**Sources:** `README.md` (experiment table, "Where the sizes were reduced",
"Notes on fidelity to the papers"); `results/summary.md`; notes §5.

**Figures** (one per experiment)
- `figures/exp1_search_cost.png`: *"Search comparisons vs n: skip lists, AVL,
  1-2-3"*
- `figures/exp2_space.png`: *"Space: pointers per node and total pointers"*
- `figures/exp3_p_table.png`: *"Pugh's Table 1 reproduced"*
- `figures/exp4_insertion_order.png`: *"Effect of insertion order (n =
  10⁵)"*
- `figures/exp5_update_cost.png`: *"Insert/delete = search + pointer writes
  per level"*
- `figures/exp6_variability.png`: *"Variability of search path length"*
- `figures/exp7_learned.png`: *"Learning-augmented vs standard skip list on
  Zipf queries"*
- `figures/exp8_wallclock.png`: *"Wall-clock time per operation, three
  insertion orders"*

**Numbers to quote**
- Exp 1: skip lists 1.3–1.4× the comparisons of AVL; the 1-2-3 list is 1–12%
  above AVL (S§1).
- Exp 4: insert comparisons 31.06 / 33.20 / 17.05 (random / sorted /
  reverse); search afterwards 33.25 / 33.75 / 32.94; AVL rotations 0.70 /
  1.00 / 1.00 (S§4).
- Exp 5: insert 4.01 and delete 2.01 pointer writes for p = ½ (theory 4, 2)
  (S§5).
- Exp 7 (n = 10⁵, s = 2): exact 8.68 (0.19×), noisy 11.42 (0.25×), wrong
  51.52 (1.11×) vs standard 46.24; wrong stays within 1.07–1.12× at every s;
  flat in n (path 3.51 / 4.21 / 4.19) vs standard 14.68 / 23.25 / 29.91
  (S§7).
- Exp 8 (random order, µs, n = 10⁵): insert 2.65 vs 5.45, search 2.47
  vs 0.83, delete 2.77 vs 4.99 (skip vs AVL) (S§8).

**Watch out**
- Reduced sizes: say so (S "Sizes actually used").
- Exp 8 statistic: each seed is the median of repeated runs; figure and S§8
  both report the mean of those over seeds. Say so once.
- Early-exit search makes more comparisons on the standard list (~46) than
  Pugh's (~33); explain this before comparing exp 7 numbers with exp 1
  (S§7 note).
- 1-2-3: measured 1.49 lg n vs [3]'s "about 1.2 lg n" (coverage Flag 8).
- Pugh's "about as fast as optimised balanced trees" holds here for updates,
  not for search (coverage Flag 4).

✍️ **Your text**

> _(write here)_

---

## 6. Discussion: skip lists in real systems and open directions

**Purpose:** connect to practice and to current research, and say what is
still open.

**Points to make**
- Memtables: LevelDB, RocksDB and HBase use skip lists ([5] §1).
- Java ConcurrentSkipListMap ([8]).
- Redis sorted sets (needs an outside source).
- Concurrency: easier than trees ([1]); Jiffy [6] (lock-free, batch updates,
  snapshots); B-skiplist [8] (blocked nodes, 2–9× on 128 threads).
- S3 [5]: two-layer index for Alibaba's RocksDB.
- Cookbook [2]: fingers, merge, split, concatenate.
- Biased skip lists [4] (unverified).
- Open directions: **your own** (coverage suggests a dynamic version of [7];
  cache behaviour, cf. [8]).

**Sources:** notes §6 "Discussion-only summaries" (Cookbook, Biased, S3,
Jiffy, B-skiplist, real systems); [2] §3.1–3.5; [5] abstract, §1, §3, §5;
[6] abstract, §1, §3, §4.3; [8] abstract, §2.2–§5.

**Figures:** none planned.

**Watch out**
- Redis: not in any reference paper → cite docs or source (notes §6).
- [4]: paper missing → get it or keep it minimal and say it is unverified.
- Jiffy: our PDF is the arXiv version; the proposal cites PPoPP 2022.
- "Open directions" is not covered by any project file (coverage §6).

✍️ **Your text**

> _(write here)_

---

## References

1. W. Pugh. Skip lists: a probabilistic alternative to balanced trees.
   *CACM* 33(6):668–676, 1990. `papers/01_Pugh_1990_Skip_Lists.pdf`
2. W. Pugh. A skip list cookbook. Tech. Report UMIACS-TR-89-72.1, Univ. of
   Maryland, 1990. `papers/02_Pugh_1990_Skip_List_Cookbook.pdf` (the same
   report as CS-TR-2286.1)
3. J. I. Munro, T. Papadakis, R. Sedgewick. Deterministic skip lists. *SODA*
   1992, 367–375. `papers/03_Munro_1992_Deterministic_Skip_Lists.pdf`
4. A. Bagchi, A. L. Buchsbaum, M. T. Goodrich. Biased skip lists. *ISAAC*
   2002, LNCS 2518. **Missing**: see `papers/MISSING.txt`
5. J. Zhang et al. S3: a scalable in-memory skip-list index for key-value
   store. *PVLDB* 12(12), 2019. `papers/05_Zhang_2019_S3.pdf`
6. T. Kobus, M. Kokociński, P. T. Wojciechowski. Jiffy: a lock-free skip list
   with batch updates and snapshots. *PPoPP* 2022, 400–415.
   `papers/06_Kobus_2022_Jiffy.pdf` (arXiv version)
7. C. Fu et al. Learning-augmented search data structures. *ICLR* 2025.
   `papers/07_Fu_2025_Learning_Augmented_Search.pdf`
8. Y. Luo et al. Bridging cache-friendliness and concurrency: a
   locality-optimized in-memory B-skiplist. *ICPP* 2025.
   `papers/08_Luo_2025_B_Skiplist.pdf`

---

## Final checklist

- [ ] All 14 figures used or deliberately left out (ex1–ex6, exp1–exp8)
- [ ] Every paper-vs-proposal disagreement addressed (OVERVIEW §5; notes
      "Where the papers and the proposal disagree"; coverage Flags)
- [ ] [4] missing handled: paper obtained, or the claim kept minimal and
      marked unverified
- [ ] [7] claims stated precisely: s > 1 for O(1); robustness as a remark;
      "near-optimal" = ≈2× entropy + 20, w.p. ≥ 0.99; early-exit search
- [ ] Redis claim cited from an outside source, or removed
- [ ] Reduced experiment sizes stated
- [ ] One comparison-counting convention used throughout
- [ ] "Open directions" written
- [ ] Every claim cites its paper number and section
