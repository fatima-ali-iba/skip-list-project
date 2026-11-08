# Notes for the report (not report prose)

These are notes, derivations and pointers in the order of the planned report
structure (proposal §6). Each point names the paper and section it comes from.
Paper numbers match the proposal: [1] Pugh 1990, [2] Pugh's Cookbook,
[3] Munro–Papadakis–Sedgewick 1992, [4] Bagchi et al. 2002 (**not
available**), [5] S3, [6] Jiffy, [7] Fu et al. 2025, [8] B-skiplist.
Numbers measured by this project are in `results/summary.md`. The worked
example is in `report/running_example.md`.

---

## 1. Introduction: the ordered dictionary problem

**Problem.** Maintain a set of keys from an ordered universe under
search / insert / delete, keeping sorted order for range queries and ordered
traversal (proposal §1).

**Why balanced trees are unattractive**
- Binary trees degenerate on some input orders (e.g. sorted insertion), and
  randomly permuting the input is impractical because queries arrive on-line
  ([1], first paragraph).
- Balanced trees re-arrange themselves to keep a balance condition ([1],
  first paragraph). The algorithms are usually written recursively. Removing
  the recursion is "intimidating", which deters optimisation ([1],
  "Constant factors").
- [3] §1: AVL, B-trees, 2-3 trees and red-black trees "are rarely used for
  main memory applications … they seem too hard or complicated to
  implement". [3] §4: red-black implementations are "notoriously complicated
  because of the numerous cases that arise involving single and double
  rotations on the left and the right".
- Our AVL tree needs rotations (both single and double, left and right) to
  stay balanced. Experiment 4 counts them: about 1 rotation per insert for
  sorted input, about 0.7 for random input (see `results/summary.md`). A
  skip list does none.

**Why the skip list's expected bounds hold for every input**
- The levels come from the algorithm's own random number generator,
  "without regard for the number of elements" ([1], "Skip list
  algorithms"), and independently of the keys.
- [1], "Probabilistic Philosophy": "The structure of a skip list is
  determined only by the number of elements in the skip list and the results
  of consulting the random number generator. The sequence of operations that
  produced the current skip list does not matter."
- So the expectation is over the coin flips, not over inputs, much like
  quicksort with a random pivot ([1], first paragraph).
- Caveat in [1] (same section): this assumes "an adversarial user does not
  have access to the levels of nodes". Otherwise the user could delete every
  node that is not level 1.
- Also from [1]: successive operations are *not* independent. Searching
  twice for the same key costs exactly the same both times ([1],
  "Probabilistic Philosophy" and "Sequences of operations").

**History** (proposal §2; dates not from the reference papers). AVL trees
1962 ([3] ref. [1]); red-black trees, Guibas and Sedgewick 1978 ([3] ref.
[4]); treaps by Aragon and Seidel ([1], "Related work", ref. [AC89]).

---

## 2. Structure and algorithms [1]

- **Structure** ([1], "Skip lists"): a sorted linked list (level 1), where
  some nodes also carry pointers at higher levels. "A node that has k
  forward pointers is called a level k node." Its i-th forward pointer goes
  to the next node of level ≥ i (Fig. 1e).
- **Level distribution** ([1], "Choosing a Random Level", Fig. 5): a
  fraction p of the nodes with level-i pointers also have level-(i+1)
  pointers. `randomLevel` flips a p-coin until it fails, capped at
  MaxLevel, so P(level = i) = p^(i−1)(1 − p) (proposal §3.1). Levels are
  never changed after insertion.
- **Initialisation** ([1], "Initialization"): NIL has a key larger than any
  legal key and terminates every level. The list level starts at 1 and the
  header has MaxLevel pointers.
- **Search** ([1], Fig. 2): from the top level of the header, move right
  while the next key is < target, otherwise drop. Invariant:
  x.key < searchKey ≤ x.forward[1].key at the end. Example: running
  example, Ex. 2.
- **Insert / Delete** ([1], Fig. 3 and Fig. 4): the same search, recording
  update[i] = the rightmost node of level ≥ i to the left of the position.
  Then splice in or out at levels 1..level(node). Insert raises the list
  level if the new node is taller. Delete lowers it while the top header
  pointer is NIL. Examples: Ex. 3 and Ex. 4.
- **Implementation notes (ours):** keys are a set (a duplicate insert is a
  no-op returning False, where Pugh's version overwrites the value). NIL's
  key is +∞. Counters: see `src/skipproj/stats.py`.

---

## 3. Probabilistic analysis [1]

### 3.1 Backwards analysis of the expected search cost ([1], "Analysis of expected search cost", Fig. 6)

1. **Reverse the path.** Trace the search path backwards, from the node just
   before the target at level 1, going up and to the left until the header's
   top. Treat each node's level as revealed only when the backward walk
   first looks at it. This is the *principle of deferred decisions*. **Here
   the independence of the levels is used:** what is to the left has not
   been looked at, so it is still random.
2. **One step.** We are at the i-th pointer of a node x and know only that
   level(x) ≥ i (situation a). With probability 1 − p, level(x) = i: the
   path came from the left, so we move left (situation b). With probability
   p, level(x) > i: the path came from above, so we move up (situation c).
   The probability p is exactly P(level ≥ i+1 | level ≥ i).
3. **Recurrence.** Let C(k) be the expected path length needed to climb k
   levels in an infinite list. Then C(0) = 0 and
   C(k) = (1 − p)(1 + C(k)) + p(1 + C(k − 1)).
   Rearranging: p·C(k) = 1 + p·C(k − 1), so C(k) = 1/p + C(k − 1), and
   **C(k) = k/p**.
4. **Finite list.** Assuming the list continues infinitely to the left is
   pessimistic. When the walk reaches the header it only climbs. So climbing
   from level 1 to level L(n) costs at most (L(n) − 1)/p, with
   L(n) = log_{1/p} n ([1], "Defining L(n)": the level at which we expect
   1/p nodes).
5. **Above L(n).** Every left move above L(n) passes a node of level ≥ L(n).
   The expected number of such nodes is n·p^(L(n)−1) = 1/p.
6. **Up to the maximum level M.** P(M > k) = 1 − (1 − p^k)^n ≤ n·p^k.
   Summing P(M > L(n) + j) ≤ p^j over j ≥ 0 gives
   E[M] ≤ L(n) + 1/(1 − p). So at most 1/(1 − p) more up-moves are expected
   above L(n).
7. **Total:** (L(n) − 1)/p + 1/p + 1/(1 − p) = **L(n)/p + 1/(1 − p) =
   O(log n)**.
8. **Comparisons** ([1], "Number of comparisons"): "one plus the length of
   the search path". Elsewhere ([1], "Constant factors") the average is given
   as L(n)/p + 1/(1 − p) + 1. *Our* counters also count the final equality
   test separately, so our comparisons = path length + 2 (checked exactly in
   `tests/test_skiplist.py::test_instrumentation_counts`).
9. **Tightness:** Papadakis, Munro and Poblete's exact analysis shows the
   bound is within 2 comparisons of the exact expected cost for p = 1/2 and
   1/4 ([1], "Additional work on skip lists").

### 3.2 Distribution of the cost ([1], box "Probabilistic analysis", Fig. 8)

- Climbing one level costs 1 + NB(1, p) (negative binomial). Summing gives
  (L(n) − 1) + NB(L(n) − 1, p) up to L(n). Then B(n, 1/(np)) left moves
  and L(n) + NB(1, 1 − p) + 1 for the maximum level. The mean of this upper
  bound is again L(n)/p + 1/(1 − p).
- Its variance is < (1 − p)L(n)/p² + p/(1 − p)² + (2p − 1)/p². This is the
  variance of an *upper-bound* variable, not a bound on the true variance
  (we use it only for context in experiment 6).
- Quoted figures: for p = 1/2 and n = 4096, P(path > 3 × expected) < 1 in
  200 million (Fig. 8 caption). For n > 250, P(> 3 × expected) < 10⁻⁶
  (first paragraph). For 1000 elements, P(> 5 × expected) ≈ 10⁻¹⁸ ("Type of
  performance bound").

### 3.3 Expected space

- Pointers per node = level. E[level] = Σ_{i≥1} P(level ≥ i) =
  Σ_{i≥1} p^(i−1) = **1/(1 − p)**. This uses only that each promotion
  happens independently with probability p. With the MaxLevel cap it is
  slightly less. ([1], Table 1, "Avg. # of pointers per node
  (i.e., 1/(1 − p))".)
- Total expected pointers = n/(1 − p) = O(n), plus MaxLevel header
  pointers. For p = 1/4 that is 1⅓ pointers per element ([1], first
  paragraph).
- Insert and delete cost the search plus one splice per level of the node
  ([1], "Analysis of skip list algorithms"), i.e. 1/(1 − p) levels in
  expectation. Our implementation writes 2 pointers per level on insert and
  1 on delete, so 2/(1 − p) and 1/(1 − p).

### 3.4 Choice of p and MaxLevel

- Leading term L(n)/p = ln n / (p ln(1/p)), which is minimised at
  **p = 1/e**. Normalised to p = 1/2 this gives Pugh's Table 1:
  1/2 → 1, 1/e → 0.94, 1/4 → 1, 1/8 → 1.33, 1/16 → 2. Pointers per node:
  2, 1.58, 1.33, 1.14, 1.07 ([1], "Choosing p", Table 1).
- p = 1/4 has the same search time as p = 1/2 but uses 1.33 instead of 2
  pointers per node, and "slightly improves the constant factors". Pugh
  recommends **p = 1/4 unless the variability of running times is a
  primary concern, then p = 1/2**. Decreasing p increases variability
  ([1], "Choosing p"). Experiment 6 confirms the variability effect.
- If 1/p is a power of two, levels can be generated from random bits:
  (log₂ 1/p)/(1 − p) bits on average ([1], "Choosing p").
- **MaxLevel = L(N)** for an upper bound N on the size. p = 1/2 and
  N = 2¹⁶ gives MaxLevel = 16 ([1], "Determining MaxLevel"). Where to start
  a search: Pugh uses "Don't worry, be happy", i.e. start at the current
  maximum level, which adds only a small constant. "Use less than you are
  given" is not recommended. "Fix the dice" works in practice but cannot be
  analysed ([1], "At what level do we start a search?").

---

## 4. Follow-up work

### 4.1 Deterministic skip lists: the 1-2-3 skip list and 2-3-4 trees [3]

- **Starting point** ([3] §2): a perfectly balanced skip list (every k-th
  node of height ≥ h has height ≥ h+1) has logarithmic search but expensive
  updates. Relax it to: between any two nodes of height ≥ h there are 1 or
  2 nodes of height h−1. This is the **1-2 skip list**, and it is in
  one-to-one correspondence with **2-3 trees** ([3] Fig. 1). At most 2n
  pointers.
- **Plain-language picture.** Read each *gap* (the run of height-(h−1)
  nodes between two consecutive nodes of height ≥ h) as one tree node whose
  keys are those gap elements. A node with g keys has g + 1 children (the
  gaps below it). Gap sizes 1–3 therefore mean 2–4 children, which is a
  **2-3-4 tree** ([3] §4, Fig. 3). Raising a node's height splits a tree
  node, and lowering one merges or borrows. Every root-to-leaf path has the
  same length, which is the skip list's height ([3] §5).
- **Insertion, top-down** ([3] §4): on the way down, whenever the gap we are
  about to drop into has 3 nodes, raise the middle one (splitting the 2-3-4
  node), then drop. At the bottom, insert a node of height 1. Gaps on the
  path have size ≤ 2 before the insertion, so the result is valid. Example
  in [3]: inserting 20 into Fig. 3(a) raises 48 and 39, giving Fig. 4
  (reproduced exactly in `tests/test_det_skiplist.py`).
- **Deletion, top-down** ([3] §4): on the way down, make each gap we pass
  through larger than minimal by *merging* with a neighbouring gap (lower
  the separator) or *borrowing* (lower the separator, then raise one node of
  the neighbour). Use the right neighbour for the first gap and the left one
  otherwise. At the bottom, remove the height-1 node. If the key is taller,
  swap it with its height-1 neighbour first. Example: deleting 55 lowers 48
  and raises 39, giving Fig. 5 (also reproduced in our tests).
- **Representation** ([3] §4, Figs. 6–7): nodes with key, right and down
  pointers only, a dummy head and sentinels bottom and tail, and keys
  "pulled back" into the node where they are compared. In [3]'s words this
  is a representation "between what one might view as a skip list and a
  binary tree". Search can be written as a BST search (3-way branch) or skip
  list style (equality only at the bottom); we use the latter.
- **Costs** ([3] §1, §3, §5): Θ(lg n) worst-case search and update for the
  linked version (6n pointers worst case) or the exponential-array version
  (≤ 2.282n pointers). Worst-case comparisons are 2 lg n + Θ(1) for 1-2 and
  3 lg n + Θ(1) for 1-2-3. Expected comparisons are "about 1.2 lg n" against
  1.9 lg n for a tuned probabilistic skip list. The structure is not history
  independent ([3] §5).
- **Our implementation:** the insertion is a line-by-line translation of the
  C code in [3]. Deletion follows the prose (no code is given in [3]). One
  fix: [3]'s `Insert` returns before its "add a new top level" step when the
  key is a duplicate, but splits made on the way down can already have
  split the top level. We run that step in both cases (see the docstring of
  `det_skiplist.py` and the regression test).

### 4.2 Learning-augmented skip lists [7]

Full reading, with quotations, in `report/fu2025_reading.md`. Summary:

- **Setting** ([7] §1.1): an oracle gives predicted query proportions p_i
  (non-negative, summing to 1). The true proportions are f_i.
- **Construction** ([7] §2, Algorithm 1): every item is on level 0. For
  each level ℓ ≥ 1, item i goes to level ℓ if p_i ≥ 2^(ℓ−1)/n; otherwise,
  if it is on level ℓ−1, it is promoted with probability 1/2. Stop when a
  level is empty. Equivalently, item i is guaranteed levels up to
  d_i = max(0, 1 + ⌊log₂(n p_i)⌋) (Lemma B.3) plus a geometric(1/2) number
  of extra levels (proof of Lemma B.6). **Fallback:** items with
  p_i < 1/n (d_i = 0) behave exactly as in a standard p = 1/2 skip list.
- **Search** ([7] §1): stops as soon as the target is met on any level. This
  matters: with Pugh's search, which always descends to level 1, the
  construction gives no benefit (we measured ratio ≈ 1.02–1.08 even with an
  exact oracle).
- **Theorem 2.1 (consistency):** with probability ≥ 0.99, expected search
  time ≤ 20 + 2 Σ_i f_i min(log 1/p_i, log n). Proof idea (App. B.1): each
  level costs ≤ 2 expected steps, because every item is promoted with
  probability ≥ 1/2 (Lemmas B.1–B.2). Item i only needs the levels above
  d_i, and there are ≤ 10 + log n levels w.p. 0.99 (Lemma B.6).
- **Theorem 2.2 (lower bound):** any skip list has expected search time
  ≥ H(f). The search path is a binary codeword (right = 1, down = 0), and
  Shannon's source coding theorem applies (App. B.2). Together with 2.1:
  optimal "within nearly a factor of two" for a perfect oracle.
- **Zipf** (Lemma 2.3, Cor. 2.4): f_i ∝ i^(−s) gives H(f) = O(1) for
  s > 1, so expected search time O(1). For s ≤ 1 it is O(log n).
- **Noisy oracle** (Lemma 2.5): if p_i ≥ α f_i − β with β < α/(4n), the
  bound matches the perfect-oracle bound up to an additive 2 log(2/α).
- **Robustness to wrong predictions** (remark after Lemma 2.5, not a
  numbered theorem): the number of levels is O(log n) w.h.p. regardless of
  the predictions, so search stays O(log n), within a constant factor of an
  oblivious skip list.
- **Their experiments** ([7] §4, App. D.1): speed-ups of 1.33–7.76× on
  synthetic Zipf data, depending on skew. 1.45× on AOL and 1.63× on CAIDA.
  Insertion time is similar to a classic skip list.
- **Observation from implementing it:** with perfectly uniform predictions
  (p_i = 1/n) the threshold p_i ≥ 2⁰/n holds for every item, so every item
  is placed on level 1 deterministically. Levels 0 and 1 are then
  identical, which adds roughly one step per search. The paper does not
  discuss this.

---

## 5. Implementation and experimental results

See `README.md` (what each experiment does), `results/summary.md` (numbers
to quote) and `report/figures/` (exp1–exp8, ex1–ex6).

---

## 6. Discussion-only summaries

### Cookbook operations [2]
- [2] §1 and abstract: Pugh shows skip lists are "as versatile as balanced
  trees".
- **Search fingers** (§3.1, Fig. 6): keep, for each level, the rightmost
  node left of the last search. A search for an element k positions away
  takes O(log k) expected time.
- **Merge** (§3.2, Figs. 7–8): move as many elements as possible from one
  list in each merge step. Each step costs on average
  L(k) + L(k)/p + 2p/(1 − p) + 3 comparisons. It is "optimal for all inputs"
  and asymptotically better than any earlier balanced-tree merge (abstract).
  Concatenation in O(log n) expected time is a special case.
- **Split and concatenate** (§3.3, Fig. 9): O(log n) expected time and
  "very simple".
- **Linear list / rank operations** (§3.4, Figs. 10–11): store with each
  forward pointer the distance it skips (fDistance), which gives "find the
  k-th element" and "insert after the k-th element".
- Variations, e.g. avoiding repeated comparisons with the same node (§3.5).

### Biased skip lists [4] (paper not available)
- **The paper could not be downloaded** (Springer paywall, see
  `papers/MISSING.txt`), and none of the other reference papers mention it.
  The only description we have is the proposal's own sentence: "Biased skip
  lists [4] give frequently accessed items shorter search paths." That
  sentence is **unverified**. If it is used, cite it carefully or obtain the
  paper.
- Related context that *is* in our papers: Pugh notes that self-adjusting
  trees beat skip lists only for highly skewed query distributions, and
  suggests self-adjusting trees or "a skip list augmented by a cache" there
  ([1], "Non-uniform query distribution"). [7] §1.1 and App. A discuss
  skewed-access structures.

### S3 [5]
- An in-memory skip-list index for Alibaba Cloud's customised RocksDB
  (abstract). Motivation: LevelDB, RocksDB and HBase use an in-memory skip
  list (the MemTable) because it needs no rebalancing and can be flushed to
  disk easily ([5] §1).
- A two-layer structure ([5] §3): a cache-sensitive top layer (FAST) holding
  a few *guard entries* that route searches, over a *semi-ordered* skip list
  that supports highly concurrent inserts, lookups and range queries
  (§5.1). A neural model chooses the guard entries from the data and query
  distribution (§5.2).
- Result: performance comparable to newer in-memory indexes, and it can
  replace the skip list of LevelDB/RocksDB (abstract, §6).

### Jiffy [6]
- The "first lock-free, linearizable ordered key-value index" that offers
  both atomic **batch updates** and **consistent snapshots**, used e.g. for
  range scans (abstract, §1).
- A multiversioned lock-free skip list. Version numbers come from the CPU's
  Time Stamp Counter. Entries are grouped into immutable *revisions*, whose
  size adapts to contention through lock-free node split and merge (§3).
- Performance comparable to or better than state-of-the-art lock-free
  ordered indices with linearizable range scans. Large batch updates are up
  to 7.4× more efficient than lock-based rivals (abstract, §4.3).
- Note: the PDF in `papers/` is the arXiv version (2102.01044). The proposal
  cites the PPoPP 2022 version, pp. 400–415.

### B-skiplist [8]
- A "blocked" skip list with several keys per node: promotion probability
  p = Θ(1/B) for node size B = Θ(cache line) ([8] §2.2). Finds and inserts
  take Θ(log_Z n) cache-line transfers in expectation, matching B-trees.
- Contributions: a top-down single-pass insertion algorithm (§3) and a
  simple top-down concurrency control scheme (§4).
- On 128 threads: **2–9× higher throughput** than state-of-the-art
  concurrent skip lists (Folly's, Java's ConcurrentSkipListMap). 0.9–1.7×
  the throughput of cache-optimised trees such as Masstree on point
  workloads. 3.5–103× lower 99th-percentile latency than other concurrent
  skip lists (abstract, §5). **Matches the proposal's "2–9×" claim**, which
  holds on 128 threads.

### Skip lists in real systems
- LevelDB, RocksDB and HBase keep an in-memory skip list as their MemTable
  ([5] §1, §2). Java's ConcurrentSkipListMap is named as a state-of-the-art
  concurrent skip list in [8] (abstract, §5.1).
- **Redis sorted sets** are not mentioned in any of the reference papers.
  Cite Redis documentation or source for this claim.
- Pugh already noted that skip lists make concurrent updates simpler than
  balanced trees ([1], "Additional work on skip lists", ref. [Pug89a]),
  which is the theme of [6] and [8].

---

## Where the papers and the proposal disagree (papers win)

1. **Fu et al. [7], "O(1) expected search for Zipfian queries" (proposal
   §4).** [7] proves O(1) only for Zipf exponent **s > 1**. For s ≤ 1 it is
   O(log n) (Lemma 2.3, Corollary 2.4).
2. **Fu et al. [7], robustness (proposal §4 and §5).** [7] states this as a
   remark after Lemma 2.5, not a theorem: the guarantee is O(log n) levels
   w.h.p., hence O(log n) search. The formal noisy-oracle result (Lemma 2.5)
   needs p_i ≥ α f_i − β with β < α/(4n). It limits *under*-estimates
   only, so it is not a symmetric "within a constant factor" condition.
   "Near-optimal" in [7] means within about 2× the entropy plus an additive
   constant (20), holding with probability ≥ 0.99 over the construction
   (Theorems 2.1–2.2).
3. **Fu et al. [7], how search works.** The proposal says predictions "set
   each node's level". That is correct, but the gain also depends on [7]'s
   search stopping at the first level where the key is found ([7] §1).
   Pugh's search [1] would gain nothing (our experiment 7, Pugh columns).
4. **Pugh's theorem constants (proposal §3).** The proposal's "at most
   L(n)/p + 1/(1 − p) + O(1)" is consistent with [1]: Pugh's bound on the
   path length is exactly L(n)/p + 1/(1 − p), and the comparisons are that
   plus 1. The proposal's §3.3 says climbing to L(n) costs "at most L(n)/p".
   Pugh's sharper statement is (L(n) − 1)/p ([1], "Analysis of expected
   search cost"). This is consistent, just looser.
5. **Pugh's Table 1 (proposal §3.4):** matches [1] exactly (1, 0.94, 1,
   1.33, 2 / 2, 1.58, 1.33, 1.14, 1.07).
6. **1-2-3 skip list and 2-3-4 trees (proposal §4):** matches [3] §4. Note
   that [3] pairs 1-2 skip lists with 2-3 trees (§2) and 1-2-3 skip lists
   with 2-3-4 trees (§4).
7. **B-skiplist "2–9×" (proposal §4):** matches [8], which measures it on
   128 threads.
8. **S3 / Jiffy (proposal §4):** match [5] and [6].
9. **Biased skip lists [4]:** cannot be checked (paper missing).
