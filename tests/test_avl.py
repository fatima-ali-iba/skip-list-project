"""Tests for the AVL tree baseline."""

from __future__ import annotations

import pytest
from helpers import run_random_ops

from skipproj import AVLTree


@pytest.mark.parametrize("seed", range(8))
def test_matches_python_set_with_invariant(seed: int) -> None:
    tree = AVLTree()
    run_random_ops(tree, seed=seed, steps=1500, universe=200, check=tree.check_invariant)


@pytest.mark.parametrize("seed", range(4))
def test_matches_python_set_large(seed: int) -> None:
    tree = AVLTree()
    run_random_ops(tree, seed=100 + seed, steps=6000, universe=3000)
    tree.check_invariant()


def test_edge_cases() -> None:
    tree = AVLTree()
    assert not tree.search(1) and not tree.delete(1) and list(tree) == []
    assert tree.insert(1) and not tree.insert(1)
    assert len(tree) == 1 and not tree.delete(2)
    assert tree.delete(1) and len(tree) == 0 and tree.height() == 0


def test_sorted_inserts_rotate_and_stay_balanced() -> None:
    tree = AVLTree()
    n = 1023
    for k in range(n):
        tree.insert(k)
    tree.check_invariant()
    assert tree.height() <= 1.45 * 10 + 1  # AVL height bound ~1.44 log2 n
    assert tree.stats.rotations > 0


def test_search_counts_comparisons() -> None:
    tree = AVLTree()
    for k in (2, 1, 3):
        tree.insert(k)
    tree.stats.reset()
    assert tree.search(3)  # root 2: (3<2)? no, (2<3)? yes -> right; node 3: (3<3)? no, (3<3)? no
    assert tree.stats.comparisons == 4
    assert tree.stats.right_moves == 1
