"""Tests for the top-down 1-2-3 deterministic skip list [3]."""

from __future__ import annotations

import random

import pytest
from helpers import run_random_ops

from skipproj import DeterministicSkipList

# Keys of Fig. 3(a) in [3], inserted in an order (found by search) that
# produces exactly that skip list: 13, 48 and 53 have height 2, the rest 1.
FIG3_KEYS = [51, 9, 13, 41, 48, 55, 39, 30, 53, 60]


def heights(dsl: DeterministicSkipList) -> dict[float, int]:
    return dsl.element_heights()


@pytest.mark.parametrize("seed", range(40))
def test_invariant_after_every_operation_small(seed: int) -> None:
    dsl = DeterministicSkipList()
    run_random_ops(dsl, seed=seed, steps=400, universe=random.Random(seed).choice([8, 40, 200]), check=dsl.check_invariant)


@pytest.mark.parametrize("seed", range(4))
def test_matches_python_set_large(seed: int) -> None:
    dsl = DeterministicSkipList()
    run_random_ops(dsl, seed=1000 + seed, steps=8000, universe=4000)
    dsl.check_invariant()


def test_edge_cases() -> None:
    dsl = DeterministicSkipList()
    assert len(dsl) == 0 and list(dsl) == [] and not dsl.search(3) and not dsl.delete(3)
    assert dsl.range_query(0, 10) == []
    dsl.check_invariant()
    assert dsl.insert(3) and not dsl.insert(3) and len(dsl) == 1
    assert not dsl.delete(4)
    assert dsl.delete(3) and len(dsl) == 0
    dsl.check_invariant()
    assert dsl.height() == 1


def test_duplicate_insert_after_top_split_keeps_structure_valid() -> None:
    # [3]'s Insert returns before adding a new top level when the key is a
    # duplicate; our version still adds it (see det_skiplist.py).
    for n in range(1, 60):
        dsl = DeterministicSkipList()
        for k in range(n):
            dsl.insert(k)
        for k in range(n):
            assert not dsl.insert(k)
            dsl.check_invariant()


def test_figure_3a_insert_20_gives_figure_4() -> None:
    dsl = DeterministicSkipList()
    for k in FIG3_KEYS:
        dsl.insert(k)
    assert heights(dsl) == {9: 1, 13: 2, 30: 1, 39: 1, 41: 1, 48: 2, 51: 1, 53: 2, 55: 1, 60: 1}
    # [3], Section 4: inserting 20 raises 48 (to 3) and 39 (to 2) -> Fig. 4.
    dsl.insert(20)
    assert heights(dsl) == {9: 1, 13: 2, 20: 1, 30: 1, 39: 2, 41: 1, 48: 3, 51: 1, 53: 2, 55: 1, 60: 1}
    dsl.check_invariant()
    # [3], Section 4: deleting 55 lowers 48 and raises 39 -> Fig. 5.
    dsl.delete(55)
    assert heights(dsl) == {9: 1, 13: 2, 20: 1, 30: 1, 39: 3, 41: 1, 48: 2, 51: 1, 53: 2, 60: 1}
    dsl.check_invariant()


def test_sorted_inserts_logarithmic_height() -> None:
    dsl = DeterministicSkipList()
    n = 4096
    for k in range(n):
        dsl.insert(k)
    dsl.check_invariant()
    # every gap has >= 1 node, so the height is at most log2(n + 1) + 2 (incl. head)
    assert dsl.height() <= 12 + 2


def test_search_cost_worst_case_bound() -> None:
    # [3], Section 5: worst-case comparisons for the 1-2-3 skip list are 3 lg n + O(1).
    dsl = DeterministicSkipList()
    n = 2000
    keys = list(range(n))
    random.Random(3).shuffle(keys)
    for k in keys:
        dsl.insert(k)
    worst = 0
    for k in range(n):
        dsl.stats.reset()
        dsl.search(k)
        worst = max(worst, dsl.stats.comparisons)
    assert worst <= 3 * 11 + 6
