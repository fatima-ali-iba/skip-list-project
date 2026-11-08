"""Learning-augmented skip list of Fu et al. [7] and the oracles used to feed it.

Construction: Algorithm 1 of [7] (Section 2, p. 6), quoted verbatim:

    Require: Predicted frequencies p_1, ..., p_n for each item in [n]
    Ensure: Learning-augmented skip list
    1: Insert all items at level 0
    2: for each l do
    3:   if there are no items at level l - 1 then
    4:     return the skip list
    5:   else
    6:     for each i in [n] do
    7:       if predicted frequency p_i >= 2^(l-1) / n then
    8:         Insert i into level l
    9:       else if i is in level l - 1 then
    10:        Insert i into level l with probability 1/2

and the accompanying text: "we automatically promote the item i to a level l
if its predicted frequency p_i satisfies p_i >= 2^(l-1)/n. Otherwise, we
promote the item with probability 1/2."

So item i is placed deterministically on levels 1..d_i with
d_i = max(0, 1 + floor(log2(n p_i))) ([7], Lemma B.3) and above that it falls
back to ordinary random promotion with probability 1/2. Levels in [7] start
at 0; a node on paper levels 0..l has Pugh level l + 1 [1]. See
``report/fu2025_reading.md`` for the full reading.

Search: [7], Section 1 describes the query as "begins at the first element
in the highest level and continues by searching along the linked list in the
highest level until finding an item whose value is at least that of the
target element. If the found item is greater than the target element, the
process is repeated after returning to the previous element and dropping to a
lower list." So a query stops as soon as it meets the target on any level;
the analysis relies on this (Lemma B.4 charges only the levels above the
item's own level). Pugh's search [1, Figure 2] instead always drops to level
1, so a tall node does not shorten it. ``LearnedSkipList.search`` therefore
uses ``early_exit_search``; delete, iteration and range queries are Pugh's
algorithms [1]. [7] gives no dynamic
insertion procedure; a key added later with ``insert`` gets a random level
with p = 1/2, which is what Algorithm 1 does for an item with p_i = 0.
"""

from __future__ import annotations

import random
from collections.abc import Sequence

import numpy as np

from .skiplist import SkipList, _Node


class Oracle:
    """Interface: predicts the fraction of queries that will go to each key."""

    def predict(self, keys: Sequence[float]) -> list[float]:
        """Return predicted query frequencies for ``keys`` (non-negative, summing to 1)."""
        raise NotImplementedError


class ExactOracle(Oracle):
    """Returns the true query frequencies."""

    def __init__(self, true_freq: dict[float, float]) -> None:
        self.true_freq = true_freq

    def predict(self, keys: Sequence[float]) -> list[float]:
        """Return the true frequency of every key."""
        return _normalise([self.true_freq.get(k, 0.0) for k in keys])


class NoisyOracle(Oracle):
    """True frequencies times random factors in [1/c, c], renormalised.

    Each factor is ``c ** U`` with U uniform on [-1, 1]. After renormalising,
    every prediction is at least f_i / c^2, so this is an (alpha, 0)-noisy
    oracle in the sense of [7], Lemma 2.5, with alpha = 1/c^2.
    """

    def __init__(self, true_freq: dict[float, float], c: float = 4.0, seed: int | None = None) -> None:
        if c < 1.0:
            raise ValueError("c must be at least 1")
        self.true_freq = true_freq
        self.c = c
        self.seed = seed

    def predict(self, keys: Sequence[float]) -> list[float]:
        """Return the noisy predictions for ``keys``."""
        rng = np.random.default_rng(self.seed)
        factors = self.c ** rng.uniform(-1.0, 1.0, size=len(keys))
        return _normalise([self.true_freq.get(k, 0.0) * float(f) for k, f in zip(keys, factors)])


class ShuffledOracle(Oracle):
    """Adversarial/wrong oracle: the true frequency vector randomly permuted across keys."""

    def __init__(self, true_freq: dict[float, float], seed: int | None = None) -> None:
        self.true_freq = true_freq
        self.seed = seed

    def predict(self, keys: Sequence[float]) -> list[float]:
        """Return the true frequencies of ``keys`` in a random order."""
        values = [self.true_freq.get(k, 0.0) for k in keys]
        random.Random(self.seed).shuffle(values)
        return _normalise(values)


def _normalise(values: list[float]) -> list[float]:
    """Scale non-negative values to sum to 1 (the pre-processing step of [7], Section 1.1)."""
    total = float(sum(values))
    if total <= 0.0:
        return [1.0 / len(values)] * len(values) if values else []
    return [v / total for v in values]


def learned_levels(predictions: Sequence[float], rng: random.Random) -> list[int]:
    """Run Algorithm 1 of [7] and return each item's top level (paper numbering, from 0).

    ``predictions[i]`` is p_i for the i-th item. Following line 7, an item
    with p_i >= 2^(l-1)/n is always put on level l; otherwise (lines 9-10) an
    item already on level l-1 is promoted with probability 1/2. Scanning only
    the items of level l-1 is equivalent to scanning all of [n], because
    p_i >= 2^(l-1)/n implies p_i >= 2^(l-2)/n, i.e. i is already on level l-1.
    """
    n = len(predictions)
    top = [0] * n  # line 1: all items at level 0
    current = list(range(n))  # items on level l-1
    level = 1
    while current:  # lines 2-4: stop when level l-1 is empty
        threshold = 2 ** (level - 1) / n
        promoted = []
        for i in current:  # lines 6-10
            if predictions[i] >= threshold or rng.random() < 0.5:
                promoted.append(i)
                top[i] = level
        current = promoted
        level += 1
    return top


def early_exit_search(sl: SkipList, key: float) -> bool:
    """Search ``sl`` for ``key`` the way [7] (Section 1) describes, stopping at the first level where it is found.

    Counted like ``SkipList.search``: one comparison per ``next.key < key``
    test, plus one ``next.key == key`` test whenever the first test fails;
    right moves and level drops as usual. Works on any ``SkipList``, so the
    standard list can be measured with the same search procedure.
    """
    x = sl._header
    comparisons = 0
    right = 0
    down = 0
    found = False
    for i in range(sl.level - 1, -1, -1):
        nxt = x.forward[i]
        comparisons += 1
        while nxt.key < key:
            x = nxt
            right += 1
            nxt = x.forward[i]
            comparisons += 1
        comparisons += 1
        if nxt.key == key:
            found = True
            break
        if i > 0:
            down += 1
    st = sl.stats
    st.comparisons += comparisons
    st.right_moves += right
    st.down_moves += down
    return found


class LearnedSkipList(SkipList):
    """Learning-augmented skip list [7]: a Pugh skip list (p = 1/2) whose levels come from Algorithm 1."""

    def __init__(self, keys: Sequence[float], predictions: Sequence[float], seed: int | None = None) -> None:
        """Build the list over ``keys`` using ``predictions[i]`` as p_i for ``keys[i]``.

        ``predictions`` are renormalised to sum to 1 ([7], Section 1.1).
        Keys must be distinct.
        """
        if len(keys) != len(predictions):
            raise ValueError("keys and predictions must have the same length")
        if len(set(keys)) != len(keys):
            raise ValueError("keys must be distinct")
        rng = random.Random(seed)
        preds = _normalise([float(p) for p in predictions])
        tops = learned_levels(preds, rng)
        heights = [t + 1 for t in tops]  # Pugh levels start at 1
        # No MaxLevel cap in [7]: make the header tall enough for the tallest node.
        super().__init__(p=0.5, max_level=max(heights, default=1), seed=seed)
        self._rng = rng
        self._build(keys, heights)

    def search(self, key: float) -> bool:
        """Return True if ``key`` is present, using the early-exit search of [7] (see ``early_exit_search``)."""
        return early_exit_search(self, key)

    def _build(self, keys: Sequence[float], heights: Sequence[int]) -> None:
        """Link nodes of the given heights in key order (one left-to-right pass)."""
        order = sorted(range(len(keys)), key=lambda i: keys[i])
        last = [self._header] * self.max_level  # rightmost node so far on each level
        for i in order:
            h = heights[i]
            node = _Node(keys[i], h, self._nil)
            for lvl in range(h):
                last[lvl].forward[lvl] = node
                last[lvl] = node
        self.level = max(heights, default=1)
        self._size = len(keys)
