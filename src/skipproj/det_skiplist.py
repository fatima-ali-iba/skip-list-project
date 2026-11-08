"""Top-down 1-2-3 deterministic skip list of Munro, Papadakis and Sedgewick [3].

Representation ([3], Section 4, Figures 6 and 7)
------------------------------------------------
[3] implements the top-down 1-2-3 skip list with *linked lists of pointers*:
every node has only a key, a right pointer ``r`` and a down pointer ``d``
("struct node {int key; node *r, *d;}"). An element of height h appears as h
nodes, one per level. There is a dummy ``head`` node and two sentinels,
``bottom`` and ``tail`` ("To avoid having special cases in our code, we
introduce a dummy head node and two sentinel nodes bottom and tail"), and the
keys are "pulled back into the nodes in which the comparisons are actually
made": a node at level h >= 2 holds the key of the *last* level-(h-1) node of
the gap it bounds, and its ``d`` pointer leads to the *first* node of that gap.
Every level ends in a node with key ``MAXKEY`` (the (n+1)st node of [3],
Section 2, taller than every element), followed by ``tail``.

In this representation the run of level-(h-1) nodes reached from a level-h
node ``x`` (from ``x.d`` up to the node whose key equals ``x.key``) is the gap
before ``x`` plus ``x`` itself, so

    gap invariant of [3] ("between any two nodes of height h or higher there
    exist 1, 2 or 3 nodes of height h-1")  <=>  every such run has 2..4 nodes,

exactly as every internal node of a 2-3-4 tree has 2..4 children ([3], Fig. 3).

Insertion ([3], Section 4, code for ``Insert``)
-----------------------------------------------
Translated line by line from the C code in [3]: on the way down, any gap of
size 3 is split into two gaps of size 1 by raising its middle node; at the
bottom a new node of height 1 is added; if the top level has been split, a new
top level is added.

Deletion ([3], Section 4, prose)
--------------------------------
[3] gives no code for deletion, only this description (quoted):

    "we start our search at the header and at level h equal to the height of
    the skip list. If we are going to drop down in the first gap and there is
    only 1 node of height h-1 there, then we lower the node of height h that
    we see ahead of us, and if there exist at least 2 nodes of height h-1 in
    the second gap, we raise the first of them. If we are not going to drop in
    the first gap, we find the (i+1)st (for some i >= 1) gap that we are going
    to drop, and we also keep track of the ith gap. If there is only one node
    of height h-1 in the (i+1)st gap, then we lower the separator node of the
    ith and (i+1)st gaps, and if there exist at least 2 nodes of height h-1 in
    the ith gap, we raise the last of them. We then drop to level h-1. We
    continue in this way, until we reach the bottom level, where we remove the
    node of height 1 (if the key to be deleted is not in a node of height 1,
    we swap it with its neighbour of height 1, and we remove its neighbour)."

``delete`` below implements exactly these steps in the linked representation.
"Lower, then raise" is carried out as a single *borrow* when the neighbouring
gap has >= 2 nodes and as a *merge* otherwise; the resulting structure is the
same. When the top level is left with a single gap of size 0 it is removed
(the reverse of the extra level added by ``Insert``).

Keys must be real numbers below ``MAXKEY`` (= +infinity).
"""

from __future__ import annotations

import math
from collections.abc import Iterator

from .stats import OpStats

MAXKEY = math.inf


class _DNode:
    """A node of the linked representation: key, right pointer, down pointer."""

    __slots__ = ("key", "r", "d")

    def __init__(self, key: object, r: "_DNode | None" = None, d: "_DNode | None" = None) -> None:
        self.key = key
        self.r = r
        self.d = d


class DeterministicSkipList:
    """Top-down 1-2-3 skip list [3] with the same interface as ``SkipList``."""

    def __init__(self) -> None:
        # bottom: its r and d point to itself ([3], Fig. 6).
        self._bottom = _DNode(None)
        self._bottom.r = self._bottom
        self._bottom.d = self._bottom
        # tail: key "max + 1" in [3]; here a unique object that is never equal to
        # a real key or to MAXKEY. Its r points to itself.
        self._tail = _DNode(_TailKey())
        self._tail.r = self._tail
        # Empty list: head has key MAXKEY, r = tail, d = bottom ([3], Fig. 6).
        self._head = _DNode(MAXKEY, self._tail, self._bottom)
        self._size = 0
        self.stats = OpStats()

    # ------------------------------------------------------------------ basics
    def __len__(self) -> int:
        """Number of keys stored."""
        return self._size

    def _leftmost_bottom_node(self) -> _DNode:
        x = self._head
        while x.d is not self._bottom:
            x = x.d
        return x

    def __iter__(self) -> Iterator[float]:
        """Yield the keys in increasing order (walks the lowest level)."""
        x = self._leftmost_bottom_node()
        while x.key != MAXKEY:
            yield x.key  # type: ignore[misc]
            x = x.r

    def height(self) -> int:
        """Number of levels of the head (1 for the empty list)."""
        h = 1
        x = self._head
        while x.d is not self._bottom:
            x = x.d
            h += 1
        return h

    # ------------------------------------------------------------------ search
    def search(self, key: float) -> bool:
        """Return True if ``key`` is present.

        The second ``Search`` of [3], Section 4 ("tests for equality only at
        the lowest level, and it is skip list in flavour"):

            x = head;
            while (x != bottom) {
                while (v > x->key) x = x->r;
                if (x->d == bottom) return (v == x->key) ? x : bottom;
                x = x->d;
            }
        """
        bottom = self._bottom
        x = self._head
        comparisons = 0
        right = 0
        down = 0
        found = False
        while x is not bottom:
            comparisons += 1
            while key > x.key:
                x = x.r
                right += 1
                comparisons += 1
            if x.d is bottom:
                comparisons += 1
                found = key == x.key
                break
            x = x.d
            down += 1
        st = self.stats
        st.comparisons += comparisons
        st.right_moves += right
        st.down_moves += down
        return found

    # ------------------------------------------------------------------ insert
    def insert(self, key: float) -> bool:
        """Insert ``key`` top-down; return False if it was already present.

        Line-by-line translation of ``Insert`` in [3], Section 4.
        """
        bottom = self._bottom
        st = self.stats
        x = self._head
        bottom.key = key  # [3]: "bottom->key = v"
        while x is not bottom:
            st.comparisons += 1
            while key > x.key:
                x = x.r
                st.right_moves += 1
                st.comparisons += 1
            if x.d is bottom:
                st.comparisons += 1
                if key == x.key:
                    # [3] returns 0 here. Splits made higher up may already have
                    # split the top level, so (unlike the C code in [3]) we still
                    # add the new top level before returning.
                    bottom.key = None
                    self._grow_top()
                    return False
            # [3]: if ((x->d == bottom) || (x->key == x->d->r->r->r->key))
            # i.e. at the bottom, or the gap below x has 3 nodes: split it by
            # raising its middle node (the new node t takes the right half).
            split = x.d is bottom
            if not split:
                st.comparisons += 1
                split = x.key == x.d.r.r.r.key
            if split:
                t = _DNode(x.key, x.r, x.d.r.r)  # t->r = x->r; t->d = x->d->r->r; t->key = x->key
                x.r = t
                x.key = x.d.r.key  # at the bottom this is bottom->key = v
                st.pointer_updates += 3
            x = x.d
            st.down_moves += 1
        bottom.key = None
        self._grow_top()
        self._size += 1
        return True

    def _grow_top(self) -> None:
        """[3]: ``if (head->r != tail)`` the top level was split, so add a new top level."""
        if self._head.r is not self._tail:
            self._head = _DNode(MAXKEY, self._tail, self._head)
            self.stats.pointer_updates += 2

    # ------------------------------------------------------------------ delete
    def _run_length(self, x: _DNode) -> int:
        """Number of nodes in the run below ``x`` (= gap size + 1)."""
        count = 1
        y = x.d
        while y.key != x.key:
            y = y.r
            count += 1
        return count

    def delete(self, key: float) -> bool:
        """Delete ``key`` top-down as described in [3], Section 4. Return False if absent."""
        bottom = self._bottom
        st = self.stats
        x = self._head
        if x.d is bottom:  # empty list
            return False
        nodes_with_key: list[_DNode] = []  # the tower of ``key`` above level 1
        while True:
            # x is a node of level >= 2; scan the gaps at the level below.
            prev: _DNode | None = None  # separator of the ith gap (None = we are in the first gap)
            y = x.d
            st.down_moves += 1
            st.comparisons += 1
            while key > y.key:
                prev = y
                y = y.r
                st.right_moves += 1
                st.comparisons += 1
            if y.d is bottom:
                break  # y is on the bottom level; x is its parent
            if self._run_length(y) == 2:  # only 1 node of height h-1 in the gap we drop into
                if prev is None:
                    # first gap: lower the node ahead (y), and if the second gap
                    # has >= 2 nodes, raise the first of them.
                    z = y.r
                    if self._run_length(z) >= 3:
                        y.key = z.d.key  # borrow: z's first node is raised to separate y and z
                        z.d = z.d.r
                        st.pointer_updates += 1
                    else:
                        y.key = z.key  # merge: y absorbs z's gap (node z disappears)
                        y.r = z.r
                        st.pointer_updates += 1
                else:
                    # (i+1)st gap: lower the separator of the ith and (i+1)st gaps
                    # (prev), and if the ith gap has >= 2 nodes, raise its last one.
                    w = prev
                    if self._run_length(w) >= 3:
                        s = w.d
                        while s.r.key != w.key:  # s = second-to-last node of w's run
                            s = s.r
                        y.d = s.r  # borrow: w's last gap node is raised to separate w and y
                        w.key = s.key
                        st.pointer_updates += 1
                    else:
                        w.key = y.key  # merge: w now covers both gaps (node y disappears)
                        w.r = y.r
                        st.pointer_updates += 1
                        y = w
            if y.key == key:
                nodes_with_key.append(y)
            x = y
        # Bottom level: x's run contains y = first node with key >= key.
        st.comparisons += 1
        if y.key != key:
            self._shrink_top()
            return False
        st.comparisons += 1
        if y.key != x.key:
            # y has height 1 and is not the last node of the run: remove it by
            # copying its successor into it (the successor is in the same run).
            nxt = y.r
            y.key = nxt.key
            y.r = nxt.r
            st.pointer_updates += 1
        else:
            # key is not in a node of height 1: swap it with its neighbour of
            # height 1 (prev, which exists because x's run has >= 3 nodes) and
            # remove the neighbour's old position.
            assert prev is not None
            prev.r = y.r
            st.pointer_updates += 1
            for node in nodes_with_key:
                node.key = prev.key
        self._size -= 1
        self._shrink_top()
        return True

    def _shrink_top(self) -> None:
        """Remove top levels whose run below has a single node (gap of size 0)."""
        while self._head.d is not self._bottom and self._head.d.key == MAXKEY:
            self._head = self._head.d

    # ------------------------------------------------------------------ extras
    def range_query(self, lo: float, hi: float) -> list[float]:
        """Return all keys k with lo <= k <= hi in increasing order."""
        bottom = self._bottom
        x = self._head
        st = self.stats
        while True:
            st.comparisons += 1
            while lo > x.key:
                x = x.r
                st.right_moves += 1
                st.comparisons += 1
            if x.d is bottom:
                break
            x = x.d
            st.down_moves += 1
        result: list[float] = []
        st.comparisons += 1
        while x.key <= hi:
            result.append(x.key)  # type: ignore[arg-type]
            x = x.r
            st.right_moves += 1
            st.comparisons += 1
        return result

    def element_heights(self) -> dict[float, int]:
        """Return the height (number of levels it appears on) of every key."""
        heights: dict[float, int] = {}
        level_start = self._head
        while level_start is not self._bottom:
            x = level_start
            while x is not self._tail:
                if x.key != MAXKEY:
                    heights[x.key] = heights.get(x.key, 0) + 1  # type: ignore[index]
                x = x.r
            level_start = level_start.d
        return heights

    def check_invariant(self) -> None:
        """Raise AssertionError unless the structure is a valid 1-2-3 skip list.

        Checks, level by level: keys strictly increase and every level ends
        with MAXKEY then tail; the runs below consecutive nodes partition the
        level below; and the gap invariant of [3] - between any two
        consecutive nodes of height >= h there are 1 to 3 nodes of height h-1
        (each run has 2..4 nodes, the run's last node being the bounding
        node itself one level down). Also checks the stored size.
        """
        tail, bottom = self._tail, self._bottom
        assert self._head.r is tail and self._head.key == MAXKEY, "top level must be a single MAXKEY node"
        level_start = self._head
        while True:
            # keys increase along the level and it ends with MAXKEY -> tail
            x = level_start
            keys = []
            while x is not tail:
                keys.append(x.key)
                last = x
                x = x.r
            assert keys[-1] == MAXKEY and last.r is tail, "level must end with MAXKEY then tail"
            assert all(a < b for a, b in zip(keys, keys[1:])), "keys must strictly increase along a level"
            if level_start.d is bottom:
                assert len(keys) - 1 == self._size, "size mismatch"
                assert all(n.d is bottom for n in _iter_level(level_start, tail)), "bottom level mixed"
                break
            # each node's run partitions the level below, with 2..4 nodes
            expected_next = level_start.d
            for node in _iter_level(level_start, tail):
                assert node.d is expected_next, "runs must be contiguous"
                run = 1
                y = node.d
                while y.key != node.key:
                    y = y.r
                    run += 1
                    assert y is not tail, "run never reaches the bounding key"
                gap = run - 1
                assert 1 <= gap <= 3, f"gap invariant violated: gap of {gap} below key {node.key}"
                expected_next = y.r
            assert expected_next is tail, "runs must cover the whole level below"
            level_start = level_start.d


class _TailKey:
    """Key of the ``tail`` sentinel: equal only to itself."""

    def __repr__(self) -> str:
        return "TAIL"


def _iter_level(start: _DNode, tail: _DNode) -> Iterator[_DNode]:
    x = start
    while x is not tail:
        yield x
        x = x.r
