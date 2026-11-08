# Coverage check against `docs/proposal.pdf`

Legend: ✅ covered (file given) · ⚠️ covered, but the paper or the
experiment qualifies or contradicts the claim (see the flags at the end) ·
❌ not covered.

## Summary (abstract)

| Claim / promise | Status | Where |
|---|---|---|
| Balanced trees give O(log n) but need complex rotation rules | ✅ | notes.md §1; exp4 (AVL rotations per insert) |
| Skip list = sorted linked list with randomly promoted "express lanes" | ✅ | notes.md §2; running_example.md Ex. 1 |
| Same expected bounds as balanced trees | ✅ | notes.md §3.1; exp1 (search comparisons vs n, all structures O(log n)) |
| "with much simpler code" | ✅ | notes.md §1 (quotes from [1], [3]); compare `src/skipproj/skiplist.py` with `avl.py` |
| Exposition of structure, search/insert/delete, backwards analysis | ✅ | notes.md §2–§3; running_example.md Ex. 1–4 |
| Follow-up work, focusing on deterministic skip lists and the learning-augmented skip list | ✅ | notes.md §4.1–4.2; `det_skiplist.py`, `learned.py`; fu2025_reading.md |
| Implement and compare them in Python | ✅ | `src/skipproj/`; exp1, exp4, exp7, exp8 |

## §1 Problem statement

| Claim | Status | Where |
|---|---|---|
| search/insert/delete in O(log n) with sorted order, range queries, ordered traversal | ✅ | `SkipList.range_query`, `__iter__`; tests; notes.md §1 |
| Plain sorted list: O(n) search; balanced trees: rotations and special cases | ✅ | notes.md §1 |
| Goal: logarithmic cost with no explicit rebalancing | ✅ | exp4 (0 rotations for skip lists), notes.md §2 |
| Bounds are expected, hold for every input, and an adversary cannot force bad behaviour through insertion order | ⚠️ | notes.md §1; exp4(d): search cost of the built list is about 33 comparisons for random, sorted and reverse alike. But the per-insert cost does depend on order (reverse 17 vs random 31), in the harmless direction. Pugh adds the caveat that the adversary must not see the levels |

## §2 Background and significance

| Claim | Status | Where |
|---|---|---|
| AVL 1962, red-black 1978, treaps (Seidel and Aragon) | ✅ | notes.md §1 "History" (from the reference lists of [1], [3]) |
| Balancing "probabilistically" by consulting an RNG; algorithms are a few lines | ✅ | notes.md §2; `skiplist.py` |
| Memtables in LevelDB/RocksDB/HBase | ✅ | notes.md §6 ([5] §1) |
| Redis sorted sets | ⚠️ | notes.md §6: not stated in any reference paper; needs an outside citation |
| Java ConcurrentSkipListMap | ✅ | notes.md §6 ([8] abstract, §5.1) |
| Easier to make concurrent than balanced trees, motivating [6], [8] | ✅ | notes.md §6 ([1] "Additional work", [6], [8]) |
| Analysis uses geometric random variables and linearity of expectation | ✅ | notes.md §3.1, §3.3 |

## §3 Main result and proof strategy

| Claim | Status | Where |
|---|---|---|
| Theorem: E[search cost] ≤ L(n)/p + 1/(1−p) + O(1) | ✅ | notes.md §3.1; exp1 (measured below the bound for all n, both p) |
| Expected pointers per node 1/(1−p) | ✅ | notes.md §3.3; exp2, exp3 (matches to 3 decimals) |
| Insert/delete = search + O(1) pointer updates per level | ✅ | notes.md §3.3; exp5 |
| §3.1 level i with probability p^(i−1)(1−p); p = 1/2 gives halves, quarters, … | ✅ | notes.md §2; `test_random_level_distribution`; exp2 |
| §3.1 Figure 1 (own figure) | ✅ | running_example.md Ex. 1–2 (our own keys and drawing) |
| §3.2 Search, insert, delete with the update vector, worked examples | ✅ | running_example.md Ex. 2–4; `skiplist.py` |
| §3.3 Backwards analysis reproved in full | ✅ | notes.md §3.1 (steps 1–9) |
| §3.3 "climbing to level L(n) costs at most L(n)/p" | ⚠️ | Pugh's sharper bound is (L(n)−1)/p (consistent, just looser) |
| §3.4 Choice of p and Pugh's table; recommend 1/4 unless variability matters | ✅ | notes.md §3.4; exp3 (table reproduced); exp6 (variability grows as p shrinks) |

## §4 Follow-up work

| Claim | Status | Where |
|---|---|---|
| Cookbook [2]: fingers, merge, split, concatenate | ✅ | notes.md §6 (discussion only, as planned) |
| Munro et al. [3]: deterministic 1-2-3 skip list, O(log n) worst case, ↔ 2-3-4 trees | ✅ | `det_skiplist.py`; notes.md §4.1; running_example.md Ex. 5; tests reproduce [3] Figs. 3→4→5 |
| Biased skip lists [4] | ⚠️ | paper missing; notes.md §6 marks the claim unverified |
| S3 [5], Jiffy [6], B-skiplist [8] (2–9×) | ✅ | notes.md §6 (the 2–9× is on 128 threads) |
| Fu et al. [7]: predictions set levels | ✅ | `learned.py`, fu2025_reading.md, notes.md §4.2 |
| [7] near-optimal expected search time | ⚠️ | holds within about 2× entropy + 20, w.p. ≥ 0.99 (Thm 2.1–2.2). exp7: exact oracle lies between H(f) and the Thm 2.1 bound |
| [7] O(1) expected search for Zipfian queries | ⚠️ | only for s > 1 (Cor. 2.4); exp7(c): flat in n at s = 2, grows with n at s = 0.5 |
| [7] within a constant factor of a normal skip list when predictions are wrong | ⚠️ | a remark in [7], not a theorem; exp7(b): wrong oracle stays ≤ about 1.13× the standard list |
| Focus: implement [7] and [3]; systems work [5, 6, 8] discussion only | ✅ | as planned |

## §5 Scope and planned contributions

| Contribution | Status | Where |
|---|---|---|
| Problem, motivation from balanced trees, structure | ✅ | notes.md §1–2 |
| Algorithms with a running example used throughout | ✅ | running_example.md (one key set across Ex. 1–6) |
| Reprove the expected search cost (backwards analysis); derive expected space | ✅ | notes.md §3.1, §3.3 |
| Explain the 1-2-3 skip list and its link to 2-3-4 trees | ✅ | notes.md §4.1; running_example.md Ex. 5 |
| Explain the learning-augmented skip list: levels from predictions, O(1) for Zipf, robustness | ✅ | notes.md §4.2; fu2025_reading.md; running_example.md Ex. 6 |
| Implement Pugh's skip list; compare with a balanced BST for different sizes and insertion orders | ✅ | exp1, exp4, exp8 |
| Compare with a learning-augmented skip list on Zipfian workloads | ✅ | exp7 |

## §6 Planned structure of the report

| Section | Status | Where |
|---|---|---|
| Introduction: ordered dictionary problem, motivation, history, main result | ✅ | notes.md §1, §3 |
| Structure and its search/insert/delete algorithms | ✅ | notes.md §2; running_example.md Ex. 1–4 |
| Probabilistic analysis: search cost, space, choice of p | ✅ | notes.md §3; exp1, exp2, exp3, exp6 |
| Follow-up: deterministic and learning-augmented skip lists | ✅ | notes.md §4; exp1, exp7, exp8 |
| Implementation and experimental results | ✅ | README.md, results/summary.md, report/figures/ |
| Discussion: skip lists in real systems and open directions | ⚠️ | real systems: notes.md §6. **"Open directions" is not covered**; it needs your own discussion (candidates: a dynamic learned skip list, since [7] is static; cache behaviour, cf. [8]) |

## Flags: paper vs proposal, and experiments that qualify a claim

See also notes.md, "Where the papers and the proposal disagree".

1. **[7] O(1) for Zipf** only for s > 1 (paper). The experiment agrees: at
   s = 0.5 the learned list gains nothing.
2. **[7] gain needs early-exit search.** With Pugh's search, which always
   descends to level 1, the learned levels gave no improvement in our
   measurements (exp7 `pugh_*` columns). The proposal does not mention this.
3. **[7] robustness** is a remark, not a theorem, and the noisy-oracle lemma
   bounds only under-estimates.
4. **Wall-clock (exp8, pure Python):** the skip list inserts about
   1.8–2.4× and deletes about 1.6–2.2× faster than the AVL tree, but AVL
   search is about 2–3× faster (e.g. n = 10⁵, random order: 2.47 vs
   0.83 µs). Pugh's Table 2 ([1], C on a Sun-3) had AVL search at 0.91×
   the skip list. His claim that skip lists are "about as fast as highly
   optimized balanced tree algorithms" ([1] "Conclusions") holds here for
   updates, not for search.
7. **Insertion order (exp4):** the spec asked to show that "the skip list's
   cost doesn't depend on the input order". That is true of the structure
   (and so of the search cost afterwards), but **not of the per-insert
   cost**: reverse-sorted inserts cost 17 comparisons against 31–33,
   because every new key goes to the front.
8. **1-2-3 expected comparisons:** [3] §5 says "about 1.2 lg n". We measure
   1.49 lg n at n = 10⁶ (random order). [3] does not say how it counts, so
   this is not reproduced, rather than contradicted.
5. **Skip lists make more comparisons than AVL/1-2-3** (exp1), as Pugh
   himself notes ([1] "Constant factors"). This is not a contradiction, but
   it is worth stating.
6. **Redis sorted sets** and **biased skip lists [4]** cannot be supported
   from the reference papers.
