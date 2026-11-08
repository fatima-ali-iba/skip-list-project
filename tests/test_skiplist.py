"""Tests for Pugh's skip list [1]."""

from __future__ import annotations

import math
import random

import pytest
from helpers import run_random_ops

from skipproj import SkipList, max_level_for


@pytest.mark.parametrize("p", [0.5, 0.25, 1 / math.e])
@pytest.mark.parametrize("seed", range(8))
def test_matches_python_set(p: float, seed: int) -> None:
    run_random_ops(SkipList(p=p, seed=seed), seed=seed, steps=3000, universe=300)


def test_large_random_sequence_matches_sorted_list() -> None:
    rng = random.Random(7)
    sl = SkipList(p=0.5, max_level=max_level_for(20_000, 0.5), seed=7)
    keys = rng.sample(range(1_000_000), 20_000)
    for k in keys:
        assert sl.insert(k)
    assert list(sl) == sorted(keys)
    for k in keys[::2]:
        assert sl.delete(k)
    assert list(sl) == sorted(keys[1::2])


def test_empty_list() -> None:
    sl = SkipList(seed=1)
    assert len(sl) == 0
    assert list(sl) == []
    assert not sl.search(5)
    assert not sl.delete(5)
    assert sl.range_query(0, 100) == []
    assert sl.level == 1


def test_duplicate_insert_is_ignored() -> None:
    sl = SkipList(seed=1)
    assert sl.insert(3)
    assert not sl.insert(3)
    assert len(sl) == 1
    assert list(sl) == [3]


def test_delete_missing_key() -> None:
    sl = SkipList(seed=1)
    for k in (1, 5, 9):
        sl.insert(k)
    assert not sl.delete(4)
    assert not sl.delete(10)
    assert list(sl) == [1, 5, 9]


def test_delete_everything_resets_level() -> None:
    sl = SkipList(seed=3)
    for k in range(200):
        sl.insert(k)
    assert sl.level > 1
    for k in range(200):
        assert sl.delete(k)
    assert len(sl) == 0 and sl.level == 1


def test_float_and_negative_keys() -> None:
    sl = SkipList(seed=2)
    for k in (-3.5, 2.25, -100, 0):
        sl.insert(k)
    assert list(sl) == [-100, -3.5, 0, 2.25]
    assert sl.range_query(-4, 1) == [-3.5, 0]


def test_max_level_formula() -> None:
    # Pugh [1]: p = 1/2 and N = 2^16 gives MaxLevel = 16.
    assert max_level_for(2**16, 0.5) == 16
    assert max_level_for(2**16, 0.25) == 8
    assert max_level_for(1, 0.5) == 1
    assert SkipList(p=0.5).max_level == 16


def test_random_level_distribution() -> None:
    # P(level >= i) = p^(i-1) [1]; mean level = 1/(1-p) when uncapped.
    sl = SkipList(p=0.25, max_level=30, seed=11)
    levels = [sl.random_level() for _ in range(100_000)]
    assert abs(sum(levels) / len(levels) - 1 / (1 - 0.25)) < 0.01
    frac_ge2 = sum(lv >= 2 for lv in levels) / len(levels)
    assert abs(frac_ge2 - 0.25) < 0.01


def test_levels_capped_at_max_level() -> None:
    sl = SkipList(p=0.9, max_level=3, seed=5)
    for k in range(500):
        sl.insert(k)
    assert max(sl.node_levels()) <= 3


def test_instrumentation_counts() -> None:
    sl = SkipList(p=0.5, seed=4)
    for k in range(100):
        sl.insert(k)
    # Each insert writes exactly two pointers per level of the new node.
    assert sl.stats.pointer_updates == 2 * sum(sl.node_levels())
    sl.stats.reset()
    sl.search(57)
    s = sl.stats
    # comparisons = right moves + one failing test per level + final equality test
    assert s.comparisons == s.right_moves + sl.level + 1
    assert s.down_moves == sl.level - 1
    sl.stats.reset()
    levels_before = dict(zip(list(sl), sl.node_levels()))
    sl.delete(57)
    assert sl.stats.pointer_updates == levels_before[57]


def test_same_seed_same_structure() -> None:
    a, b = SkipList(seed=9), SkipList(seed=9)
    for k in range(300):
        a.insert(k)
        b.insert(k)
    assert a.node_levels() == b.node_levels()
