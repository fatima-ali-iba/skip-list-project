"""Operation counters shared by every data structure in the package.

All structures count the same things in the same way, so experiments can
compare costs directly instead of relying only on (noisy) wall-clock time:

* ``comparisons``     - every evaluation of a key comparison operator
                        (``<``, ``>``, ``==``) between the search key and a
                        stored key, including comparisons against sentinel
                        keys such as Pugh's NIL (key = +infinity) [1].
* ``right_moves``     - horizontal pointer follows (skip lists) or child
                        pointer follows (AVL tree).
* ``down_moves``      - drops from one level to the level below (skip lists).
* ``pointer_updates`` - writes to a structural pointer field during an
                        insert or delete (a ``forward``/``r``/``d``/child link).
* ``rotations``       - single rotations (AVL only; a double rotation counts
                        as two).
"""

from __future__ import annotations

from dataclasses import dataclass, fields


@dataclass
class OpStats:
    """Cumulative operation counters for one data structure instance."""

    comparisons: int = 0
    right_moves: int = 0
    down_moves: int = 0
    pointer_updates: int = 0
    rotations: int = 0

    @property
    def pointer_moves(self) -> int:
        """Total pointer follows: horizontal/child moves plus level drops."""
        return self.right_moves + self.down_moves

    def reset(self) -> None:
        """Set every counter back to zero."""
        for f in fields(self):
            setattr(self, f.name, 0)

    def snapshot(self) -> dict[str, int]:
        """Return the current counter values as a plain dictionary."""
        data = {f.name: getattr(self, f.name) for f in fields(self)}
        data["pointer_moves"] = self.pointer_moves
        return data
