"""Shared randomized test driver: compare a structure with a Python set."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any


def run_random_ops(
    structure: Any,
    seed: int,
    steps: int,
    universe: int,
    check: Callable[[], None] | None = None,
) -> None:
    """Apply a seeded random mix of insert/delete/search/range operations to
    ``structure`` and a reference ``set``, asserting identical results after
    each step. ``check`` (e.g. an invariant check) runs after every step."""
    rng = random.Random(seed)
    ref: set[int] = set()
    for _ in range(steps):
        key = rng.randrange(universe)
        op = rng.random()
        if op < 0.45:
            assert structure.insert(key) == (key not in ref)
            ref.add(key)
        elif op < 0.8:
            assert structure.delete(key) == (key in ref)
            ref.discard(key)
        else:
            assert structure.search(key) == (key in ref)
        if check is not None:
            check()
        assert len(structure) == len(ref)
    assert list(structure) == sorted(ref)
    for key in range(-1, universe + 1):
        assert structure.search(key) == (key in ref)
    if hasattr(structure, "range_query"):
        for _ in range(20):
            lo, hi = sorted((rng.randrange(universe), rng.randrange(universe)))
            assert structure.range_query(lo, hi) == [k for k in sorted(ref) if lo <= k <= hi]
