# Running example

One small example used throughout. All figures are drawn in our own notation
by `report/draw_running_example.py`. That script builds every structure with
the project's own code (`src/skipproj`) and checks the numbers below against
the instrumentation. Rerun it with `python report/draw_running_example.py`.

**Keys (10):** 3, 7, 12, 19, 24, 31, 38, 45, 52, 60.

**Notation.** Levels are L1 (the bottom list holding every key) up to L4,
following Pugh [1] ("A level i node has i forward pointers"). `head` is the
header, and `NIL` holds a key larger than every legal key [1,
"Initialization"]. A *right move* follows a forward pointer. A *drop* moves
down one level at the same node. *Path length* = right moves + drops (the
quantity in Pugh's backwards analysis, [1] "Analysis of expected search
cost"). A *comparison* is one test of a stored key against the search key,
including tests against NIL.

---

## Ex. 1: The structure

![structure](figures/ex1_structure.png)

Skip list with p = 1/2 and MaxLevel = 4. The levels come from Pugh's
`randomLevel` [1, Fig. 5] with seed 859:

| key   | 3 | 7 | 12 | 19 | 24 | 31 | 38 | 45 | 52 | 60 |
|-------|---|---|----|----|----|----|----|----|----|----|
| level | 1 | 3 | 2  | 1  | 1  | 1  | 4  | 1  | 1  | 2  |

6 of the 10 nodes have level 1, 4 reach level ≥ 2 and 2 reach level ≥ 3
(p = 1/2 predicts 5, 5 and 2.5). There are 17 forward pointers in total, 1.7
per node (theory: 1/(1−p) = 2; small samples vary).

## Ex. 2: Searching for 45

![search](figures/ex2_search.png)

Pugh's `Search` [1, Fig. 2] starts at the top level of the header:

| level | test(s) made | action |
|---|---|---|
| L4 | 38 < 45 ✓, NIL < 45 ✗ | move right to 38, then drop |
| L3 | NIL < 45 ✗ | drop |
| L2 | 60 < 45 ✗ | drop |
| L1 | 45 < 45 ✗ | stop. Then `x := x.forward[1]` and the test 45 = 45 ✓ |

So the search makes **1 right move, 3 drops and 6 comparisons**. In
backwards order the path climbs from 38's level-1 pointer up 38's tower and
then left along L4 to the header. This is the "up and to the left" walk of
Pugh's analysis [1, Fig. 6].

## Ex. 3: Inserting 28 (the update vector)

![insert](figures/ex3_insert.png)

`Insert(28)` [1, Fig. 4] runs the same search and records `update[i]`, the
rightmost node of level ≥ i to the left of 28, at each level. Here
update[4] = head, update[3] = 7, update[2] = 12 and update[1] = 24 (the
figure labels the two that are used). `randomLevel` returns **2**, so only
update[1] and update[2] are spliced:

* `28.forward[i] := update[i].forward[i]`, then
  `update[i].forward[i] := 28`, for i = 1, 2.

Cost: **9 comparisons** (the search path) plus **4 pointer writes**
(2 per level of the new node). This is Pugh's "search plus a cost
proportional to the level of the node" [1, "Analysis of skip list
algorithms"].

## Ex. 4: Deleting 12

![delete](figures/ex4_delete.png)

`Delete(12)` [1, Fig. 4]: the search gives update[1] = update[2] = 7. Each
level on which 12 appears is re-pointed past it,
`update[i].forward[i] := 12.forward[i]` (green). Cost: **6 comparisons**
and **2 pointer writes** (one per level of the removed node). No other node
changes level. The list level stays 4, because 38 still reaches L4.

## Ex. 5: The same keys in a 1-2-3 deterministic skip list [3]

![1-2-3](figures/ex5_123_skiplist.png)

Inserting the 10 keys in increasing order with the top-down algorithm of
[3, Section 4] gives the heights 19 → 3, 7, 31, 45 → 2, and all others → 1.
Every gap holds 1–3 nodes of the height just below, which is the gap
invariant of [3] (checked by `DeterministicSkipList.check_invariant`):

* L3: one gap on each side of 19, holding {7} and {31, 45} at height 2.
* L2: {3}, {12}, {24}, {38}, {52, 60}.

Reading each gap as a tree node gives the 2-3-4 tree drawn below the list
([3], Fig. 3 and Section 4). For example, 19's two gaps at L2 are the root's
two children, and the gap {31, 45} is a node with 3 children. Unlike Ex. 1,
there are no coin flips here: the shape depends only on the keys and the
order of operations (no history independence, [3, Section 5]).

## Ex. 6: Learning-augmented skip list [7] with given frequencies

![learned](figures/ex6_learned.png)

Query frequencies (out of 100 queries): 45 → 40 %, 12 → 20 %, 60 → 10 %,
3 → 6 %, and each other key → 4 %. With an exact oracle, Algorithm 1 of [7]
puts item i deterministically on paper levels 1 … d_i, where
d_i = max(0, 1 + ⌊log₂(n p_i)⌋) and n = 10 ([7], Lemma B.3):

| key | 45 | 12 | 60 | 3 | others |
|---|---|---|---|---|---|
| n·p_i | 4 | 2 | 1 | 0.6 | 0.4 |
| d_i (paper level) | 3 | 2 | 1 | 0 | 0 |
| guaranteed Pugh level d_i + 1 | 4 | 3 | 2 | 1 | 1 |

Above d_i every item falls back to a fair coin ([7], Algorithm 1 line 10).
With construction seed 24 the coins raised 31 to L4 and 19 and 52 to L2. A
low-frequency item can still end up tall, which is what keeps the structure
balanced when the predictions are wrong.

Search uses the early-exit rule of [7, Section 1]: stop as soon as the
target is met on any level. **Search(45) moves once (head → 31 on L4), then
meets 45 on L4 and stops: 1 move, 3 comparisons.** Pugh's search on the
same list must drop to L1: 5 moves and 7 comparisons.
