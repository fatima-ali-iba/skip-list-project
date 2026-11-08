# Reading of Fu et al. [7] before implementing it

Source: `papers/07_Fu_2025_Learning_Augmented_Search.pdf` (arXiv 2402.10457v2,
ICLR 2025). Section 2 ("Learning-Augmented Skip Lists"), Algorithm 1, and the
proofs in Appendix B.

## What the paper says (quoted)

Section 2, p. 5:

> "Whereas traditional skip lists promote each item in a level to a higher
> level randomly with a fixed probability p ∈ (0, 1), we automatically promote
> the item i to a level ℓ if its predicted frequency p_i satisfies
> p_i ≥ 2^(ℓ−1)/n. Otherwise, we promote the item with probability 1/2."

Algorithm 1 (Learning-augmented skip list), p. 6:

```
Require: Predicted frequencies p_1, ..., p_n for each item in [n]
1: Insert all items at level 0
2: for each ℓ do
3:   if there are no items at level ℓ − 1 then
4:     return the skip list
5:   else
6:     for each i ∈ [n] do
7:       if predicted frequency p_i ≥ 2^(ℓ−1)/n then
8:         Insert i into level ℓ
9:       else if i is in level ℓ − 1 then
10:        Insert i into level ℓ with probability 1/2
```

Lemma B.3: "Each item i is included in level max(0, 1 + ⌊log(n p_i)⌋)."
Lemma B.6 (proof): "for each fixed i ∈ [n], the highest level it remains is a
geometric random variable with parameter 1/2, beyond the highest level at
which it is deterministically placed."

The oracle (Section 1.1): predictions p_i ∈ [0, 1] with p_1 + … + p_n = 1
("these constraints can be easily enforced upon the oracle as a pre-processing
step"). n is the number of items in the skip list.

## My reading

1. **Levels are numbered from 0** (the bottom list holds every item). Pugh [1]
   numbers from 1, so a node at paper level ℓ has Pugh level ℓ + 1.
2. **Deterministic part.** Item i is put on every level ℓ ≥ 1 with
   p_i ≥ 2^(ℓ−1)/n, i.e. on levels 1, …, d_i where
   d_i = max(0, 1 + ⌊log₂(n p_i)⌋). An item predicted to be queried at least
   twice as often as average (p_i ≥ 2/n) is guaranteed to reach level 2, and so
   on: each doubling of the predicted frequency buys one guaranteed level.
3. **Fallback to normal random levels.** Above d_i the item is promoted level
   by level with probability exactly 1/2 (line 10), the same coin as a standard
   skip list with p = 1/2. So an item with p_i < 1/n (d_i = 0) gets an
   ordinary random level, and every item's height is d_i plus an independent
   geometric(1/2) number of extra levels. The promotion probability is fixed
   at 1/2 in [7]; it is not a parameter.
4. **Termination.** Levels are built bottom-up until a level ends up empty.
   There is no MaxLevel cap.
5. **Line 7 needs no membership test**: if p_i ≥ 2^(ℓ−1)/n then also
   p_i ≥ 2^(ℓ−2)/n, so i is already in level ℓ − 1. Scanning only the items
   of level ℓ − 1 therefore gives the same result as scanning all of [n].
6. **Search stops as soon as the target is met on any level.** Section 1:
   querying "continues by searching along the linked list in the highest
   level until finding an item whose value is at least that of the target
   element. If the found item is greater than the target element, the
   process is repeated after returning to the previous element and dropping
   to a lower list." The analysis depends on this: Lemma B.4 charges only
   the levels *above* item i's guaranteed level. Pugh's search [1, Fig. 2]
   always drops to level 1 before testing equality, so a tall node never
   shortens it. *I first implemented the construction with Pugh's search and
   measured no benefit at all (ratio ≈ 1.02–1.08 even with an exact oracle at
   s = 2). Switching to the early-exit search described in [7] gives the
   predicted behaviour.* "Search time" in the analysis counts steps: moving to
   the next item on a level or moving down (Theorem 2.2 proof, Appendix B.2).
   Experiment 7 uses the early-exit search for every variant, including the
   standard list, so only the levels differ.
7. **What is static.** Algorithm 1 builds the list for a given item set and
   prediction vector in one go. The paper gives no separate dynamic-insert
   procedure, so I implement the construction exactly as Algorithm 1 and do
   not invent one. Deleting or searching after construction uses Pugh's
   algorithms unchanged. A key inserted later with the inherited `insert`
   gets a random level with p = 1/2, which is what Algorithm 1 does for an item
   with p_i = 0 (no prediction). I state this in the code; it is not a claim
   of the paper.

## Guarantees, as stated (for the notes and experiment 7)

* **Theorem 2.1** (consistency): with probability ≥ 0.99 over the
  construction, expected search time ≤ 20 + 2 Σ_i f_i · min(log 1/p_i, log n),
  where f_i are the true query frequencies.
* **Theorem 2.2** (lower bound): any skip list has expected search time
  ≥ H(f), the entropy of f. Together these give "optimal within nearly a
  factor of two" (plus an additive constant) for a perfect oracle (p = f).
* **Lemma 2.3 / Corollary 2.4** (Zipf): if f_i ∝ 1/i^s then expected search
  time is O(1) **only for s > 1**; for s ≤ 1 it is O(log n).
* **Lemma 2.5** (noisy oracle): an (α, β)-noisy oracle — p_i ≥ α f_i − β
  for all i, with β < α/(4n) — matches the perfect-oracle bound up to an
  additive 2 log(2/α). The condition only limits *under*-estimates.
* **Robustness to arbitrarily wrong predictions** is a remark after
  Lemma 2.5, not a numbered theorem: the number of levels is ≤ 10 + log n with
  probability ≥ 0.99 (Lemma B.6), so search time stays O(log n), within a
  constant factor of an oblivious skip list.

## How the experiment oracles map onto this

* exact oracle: p = f.
* noisy oracle: each f_i multiplied by a factor c^U, U uniform on [−1, 1]
  (so the factor lies in [1/c, c], c = 4), then renormalised to sum to 1. This
  is (α, 0)-noisy with α ≥ 1/c² because renormalising divides by at most c.
* wrong oracle: the vector f randomly permuted across the keys, so the
  predictions are confidently wrong for almost every key.
