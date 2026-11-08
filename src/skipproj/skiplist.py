"""Pugh's probabilistic skip list, following the pseudocode of [1].

References to [1] are to W. Pugh, "Skip lists: a probabilistic alternative to
balanced trees", CACM 33(6), 1990:

* Figure 2 - Search; Figure 4 - Insert and Delete; Figure 5 - randomLevel.
* "Determining MaxLevel": MaxLevel = L(N) = log_{1/p} N for an upper bound N
  on the number of elements (p = 1/2, N = 2^16 gives MaxLevel = 16).
* "Initialization": a NIL element with a key greater than any legal key
  terminates every level. We use ``math.inf`` as that key, so keys must be
  real numbers (ints or floats, not inf/nan).

The list stores a *set* of keys (no associated values): ``insert`` of a key
that is already present leaves the list unchanged and returns False. Pugh's
Insert would instead overwrite the stored value.

Levels are numbered 1..MaxLevel as in [1]; internally ``forward[i - 1]`` is
the level-i forward pointer.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator

from .stats import OpStats

#: Default upper bound N on the list size used when ``max_level`` is not
#: given; Pugh's own example in [1] ("Determining MaxLevel").
DEFAULT_EXPECTED_N = 2**16


def max_level_for(expected_n: int, p: float) -> int:
    """Return Pugh's MaxLevel = L(N) = ceil(log_{1/p} N) for N = ``expected_n`` [1].

    Always at least 1.
    """
    if not 0.0 < p < 1.0:
        raise ValueError("p must be in (0, 1)")
    if expected_n <= 1:
        return 1
    return max(1, math.ceil(math.log(expected_n) / math.log(1.0 / p)))


class _Node:
    """A skip list node of level ``len(forward)``."""

    __slots__ = ("key", "forward")

    def __init__(self, key: float, level: int, nil: "_Node | None") -> None:
        self.key = key
        self.forward: list[_Node | None] = [nil] * level


class SkipList:
    """A skip list over numeric keys with instrumentation (see ``stats``).

    Args:
        p: promotion probability; a fraction p of the nodes with level-i
           pointers also have level-(i+1) pointers [1].
        max_level: cap on node levels. ``None`` uses
           ``max_level_for(DEFAULT_EXPECTED_N, p)``.
        seed: seed for the private random number generator used by
           ``random_level``.
    """

    def __init__(self, p: float = 0.5, max_level: int | None = None, seed: int | None = None) -> None:
        if not 0.0 < p < 1.0:
            raise ValueError("p must be in (0, 1)")
        self.p = p
        self.max_level = max_level if max_level is not None else max_level_for(DEFAULT_EXPECTED_N, p)
        if self.max_level < 1:
            raise ValueError("max_level must be at least 1")
        self._rng = random.Random(seed)
        self._nil = _Node(math.inf, 0, None)
        self._header = _Node(-math.inf, self.max_level, self._nil)
        self.level = 1  # the level of the list: max level currently present (1 if empty)
        self._size = 0
        self.stats = OpStats()

    # ------------------------------------------------------------------ basics
    def __len__(self) -> int:
        """Number of keys stored."""
        return self._size

    def __iter__(self) -> Iterator[float]:
        """Yield the keys in increasing order (walks level 1)."""
        x = self._header.forward[0]
        while x is not self._nil:
            yield x.key
            x = x.forward[0]

    def random_level(self) -> int:
        """Return a random level as in Figure 5 of [1]: geometric with parameter p, capped at MaxLevel."""
        lvl = 1
        while self._rng.random() < self.p and lvl < self.max_level:
            lvl += 1
        return lvl

    # ------------------------------------------------------------------ search
    def search(self, key: float) -> bool:
        """Return True if ``key`` is present (Figure 2 of [1]).

        Counts one comparison per test ``x.forward[i].key < key`` (including
        the failing test that ends each level) plus the final equality test;
        one right move per pointer followed; one down move per level dropped.
        """
        x = self._header
        comparisons = 0
        right = 0
        for i in range(self.level - 1, -1, -1):
            nxt = x.forward[i]
            comparisons += 1
            while nxt.key < key:
                x = nxt
                right += 1
                nxt = x.forward[i]
                comparisons += 1
        # loop invariant from [1]: x.key < key <= x.forward[1].key
        x = x.forward[0]
        comparisons += 1
        st = self.stats
        st.comparisons += comparisons
        st.right_moves += right
        st.down_moves += self.level - 1
        return x.key == key

    def _find_update(self, key: float) -> tuple[list[_Node], _Node]:
        """Search for ``key`` recording the update vector (Figure 4 of [1]).

        Returns ``(update, candidate)`` where ``update[i]`` is the rightmost
        node of level >= i+1 to the left of ``key`` and ``candidate`` is the
        first level-1 node with key >= ``key``.
        """
        update: list[_Node] = [self._header] * self.max_level
        x = self._header
        comparisons = 0
        right = 0
        for i in range(self.level - 1, -1, -1):
            nxt = x.forward[i]
            comparisons += 1
            while nxt.key < key:
                x = nxt
                right += 1
                nxt = x.forward[i]
                comparisons += 1
            update[i] = x
        st = self.stats
        st.comparisons += comparisons + 1  # + the equality test done by the caller
        st.right_moves += right
        st.down_moves += self.level - 1
        return update, x.forward[0]

    # ------------------------------------------------------------------ update
    def insert(self, key: float) -> bool:
        """Insert ``key`` (Figure 4 of [1]). Return False if it was already present.

        Pointer updates counted: two per level of the new node
        (``x.forward[i] := update[i].forward[i]`` and ``update[i].forward[i] := x``).
        """
        update, x = self._find_update(key)
        if x.key == key:
            return False
        self._link_new_node(key, self.random_level(), update)
        return True

    def _link_new_node(self, key: float, lvl: int, update: list[_Node]) -> None:
        """Splice a new node of level ``lvl`` after the nodes in ``update`` [1, Figure 4]."""
        if lvl > self.level:
            for i in range(self.level, lvl):
                update[i] = self._header
            self.level = lvl
        node = _Node(key, lvl, self._nil)
        for i in range(lvl):
            node.forward[i] = update[i].forward[i]
            update[i].forward[i] = node
        self.stats.pointer_updates += 2 * lvl
        self._size += 1

    def delete(self, key: float) -> bool:
        """Delete ``key`` (Figure 4 of [1]). Return False if it was not present.

        Pointer updates counted: one per level of the removed node
        (``update[i].forward[i] := x.forward[i]``).
        """
        update, x = self._find_update(key)
        if x.key != key:
            return False
        updates = 0
        for i in range(self.level):
            if update[i].forward[i] is not x:
                break
            update[i].forward[i] = x.forward[i]
            updates += 1
        self.stats.pointer_updates += updates
        while self.level > 1 and self._header.forward[self.level - 1] is self._nil:
            self.level -= 1
        self._size -= 1
        return True

    # ------------------------------------------------------------------ extras
    def range_query(self, lo: float, hi: float) -> list[float]:
        """Return all keys k with lo <= k <= hi, in increasing order.

        Searches for ``lo`` as in Figure 2 of [1], then walks level 1.
        Comparisons made while walking are counted too.
        """
        x = self._header
        comparisons = 0
        right = 0
        for i in range(self.level - 1, -1, -1):
            nxt = x.forward[i]
            comparisons += 1
            while nxt.key < lo:
                x = nxt
                right += 1
                nxt = x.forward[i]
                comparisons += 1
        x = x.forward[0]
        result: list[float] = []
        comparisons += 1
        while x.key <= hi:
            result.append(x.key)
            x = x.forward[0]
            right += 1
            comparisons += 1
        st = self.stats
        st.comparisons += comparisons
        st.right_moves += right
        st.down_moves += self.level - 1
        return result

    def node_levels(self) -> list[int]:
        """Return the level of every node, in key order (for space measurements)."""
        levels = []
        x = self._header.forward[0]
        while x is not self._nil:
            levels.append(len(x.forward))
            x = x.forward[0]
        return levels
