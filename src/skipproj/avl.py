"""AVL tree: the balanced binary search tree baseline.

A textbook AVL tree (Adel'son-Vel'skii and Landis 1962; cited as [1] in [3]):
every node stores its height, and after each insert/delete the heights of the
two subtrees of every node differ by at most one, restored with single and
double rotations. Pugh compares skip lists with non-recursive AVL trees in
Table 2 of [1]; this implementation is recursive for readability.

Instrumentation uses the same ``OpStats`` counters as the skip lists:

* ``comparisons``: each ``<`` or ``==`` between the search key and a node key.
  A search does ``key < node.key`` and, if false, ``node.key < key``, so a
  node costs one or two comparisons.
* ``right_moves``: each child pointer followed.
* ``rotations``: each single rotation (a double rotation counts as two).
* ``pointer_updates``: child-pointer writes made by rotations and by linking
  or unlinking a node.
"""

from __future__ import annotations

from collections.abc import Iterator

from .stats import OpStats


class _AVLNode:
    """A tree node holding one key."""

    __slots__ = ("key", "left", "right", "height")

    def __init__(self, key: float) -> None:
        self.key = key
        self.left: _AVLNode | None = None
        self.right: _AVLNode | None = None
        self.height = 1


def _h(node: _AVLNode | None) -> int:
    """Height of a possibly empty subtree."""
    return node.height if node is not None else 0


class AVLTree:
    """An AVL tree storing a set of comparable keys, with operation counters."""

    def __init__(self) -> None:
        self._root: _AVLNode | None = None
        self._size = 0
        self.stats = OpStats()

    def __len__(self) -> int:
        """Number of keys stored."""
        return self._size

    def __iter__(self) -> Iterator[float]:
        """Yield the keys in increasing order (iterative in-order traversal)."""
        stack: list[_AVLNode] = []
        node = self._root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key
            node = node.right

    def height(self) -> int:
        """Height of the tree (0 if empty)."""
        return _h(self._root)

    # ------------------------------------------------------------------ search
    def search(self, key: float) -> bool:
        """Return True if ``key`` is in the tree."""
        node = self._root
        comparisons = 0
        moves = 0
        found = False
        while node is not None:
            comparisons += 1
            if key < node.key:
                node = node.left
                moves += 1
                continue
            comparisons += 1
            if node.key < key:
                node = node.right
                moves += 1
                continue
            found = True
            break
        self.stats.comparisons += comparisons
        self.stats.right_moves += moves
        return found

    # --------------------------------------------------------------- balancing
    def _update_height(self, node: _AVLNode) -> None:
        node.height = 1 + max(_h(node.left), _h(node.right))

    def _rotate_right(self, y: _AVLNode) -> _AVLNode:
        x = y.left
        assert x is not None
        y.left = x.right
        x.right = y
        self._update_height(y)
        self._update_height(x)
        self.stats.rotations += 1
        self.stats.pointer_updates += 2
        return x

    def _rotate_left(self, x: _AVLNode) -> _AVLNode:
        y = x.right
        assert y is not None
        x.right = y.left
        y.left = x
        self._update_height(x)
        self._update_height(y)
        self.stats.rotations += 1
        self.stats.pointer_updates += 2
        return y

    def _rebalance(self, node: _AVLNode) -> _AVLNode:
        """Restore the AVL condition at ``node``; return the new subtree root."""
        self._update_height(node)
        balance = _h(node.left) - _h(node.right)
        if balance > 1:
            assert node.left is not None
            if _h(node.left.left) < _h(node.left.right):
                node.left = self._rotate_left(node.left)  # left-right case
            return self._rotate_right(node)
        if balance < -1:
            assert node.right is not None
            if _h(node.right.right) < _h(node.right.left):
                node.right = self._rotate_right(node.right)  # right-left case
            return self._rotate_left(node)
        return node

    # ------------------------------------------------------------------ insert
    def insert(self, key: float) -> bool:
        """Insert ``key``. Return False if it was already present."""
        self._changed = False
        self._root = self._insert(self._root, key)
        if self._changed:
            self._size += 1
        return self._changed

    def _insert(self, node: _AVLNode | None, key: float) -> _AVLNode:
        if node is None:
            self._changed = True
            self.stats.pointer_updates += 1
            return _AVLNode(key)
        st = self.stats
        st.comparisons += 1
        if key < node.key:
            st.right_moves += 1
            node.left = self._insert(node.left, key)
        else:
            st.comparisons += 1
            if node.key < key:
                st.right_moves += 1
                node.right = self._insert(node.right, key)
            else:
                return node  # duplicate
        if not self._changed:
            return node
        return self._rebalance(node)

    # ------------------------------------------------------------------ delete
    def delete(self, key: float) -> bool:
        """Delete ``key``. Return False if it was not present."""
        self._changed = False
        self._root = self._delete(self._root, key)
        if self._changed:
            self._size -= 1
        return self._changed

    def _delete(self, node: _AVLNode | None, key: float) -> _AVLNode | None:
        if node is None:
            return None
        st = self.stats
        st.comparisons += 1
        if key < node.key:
            st.right_moves += 1
            node.left = self._delete(node.left, key)
        else:
            st.comparisons += 1
            if node.key < key:
                st.right_moves += 1
                node.right = self._delete(node.right, key)
            else:
                self._changed = True
                if node.left is None or node.right is None:
                    st.pointer_updates += 1
                    return node.left if node.left is not None else node.right
                # two children: replace by the in-order successor, then delete it
                succ = node.right
                while succ.left is not None:
                    succ = succ.left
                    st.right_moves += 1
                node.key = succ.key
                node.right = self._delete_min(node.right)
        if not self._changed:
            return node
        return self._rebalance(node)

    def _delete_min(self, node: _AVLNode) -> _AVLNode | None:
        """Remove the smallest key of the subtree rooted at ``node``."""
        if node.left is None:
            self.stats.pointer_updates += 1
            return node.right
        node.left = self._delete_min(node.left)
        return self._rebalance(node)

    # ------------------------------------------------------------------ checks
    def check_invariant(self) -> None:
        """Raise AssertionError if the BST order or AVL balance condition is violated."""

        def walk(node: _AVLNode | None, lo: float | None, hi: float | None) -> int:
            """Check the subtree at ``node`` with keys in (lo, hi); return its height."""
            if node is None:
                return 0
            assert lo is None or lo < node.key, "BST order violated"
            assert hi is None or node.key < hi, "BST order violated"
            hl = walk(node.left, lo, node.key)
            hr = walk(node.right, node.key, hi)
            assert abs(hl - hr) <= 1, "AVL balance violated"
            assert node.height == 1 + max(hl, hr), "stored height wrong"
            return node.height

        walk(self._root, None, None)
