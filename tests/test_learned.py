"""Tests for the learning-augmented skip list of Fu et al. [7]."""

from __future__ import annotations

import math
import random

import pytest
from skipproj import ExactOracle, LearnedSkipList, NoisyOracle, ShuffledOracle
from skipproj.learned import learned_levels
from skipproj.workloads import make_keys, zipf_frequencies


def build(n: int, s: float, oracle_kind: str, seed: int) -> tuple[LearnedSkipList, dict[int, float]]:
    keys = make_keys(n, seed)
    freq = zipf_frequencies(keys, s, seed)
    oracle = {
        "exact": ExactOracle(freq),
        "noisy": NoisyOracle(freq, c=4.0, seed=seed),
        "wrong": ShuffledOracle(freq, seed=seed),
    }[oracle_kind]
    return LearnedSkipList(keys, oracle.predict(keys), seed=seed), freq


@pytest.mark.parametrize("oracle_kind", ["exact", "noisy", "wrong"])
@pytest.mark.parametrize("seed", range(3))
def test_correct_against_sorted_set(oracle_kind: str, seed: int) -> None:
    sl, freq = build(2000, 1.2, oracle_kind, seed)
    keys = sorted(freq)
    assert list(sl) == keys and len(sl) == len(keys)
    key_set = set(keys)
    for k in range(-1, keys[-1] + 2):
        assert sl.search(k) == (k in key_set)
    assert sl.range_query(keys[10], keys[50]) == keys[10:51]
    # inherited Pugh deletion keeps working after construction
    for k in keys[::3]:
        assert sl.delete(k)
    assert list(sl) == [k for i, k in enumerate(keys) if i % 3]


def test_deterministic_levels_match_lemma_b3() -> None:
    # [7] Lemma B.3: item i reaches level max(0, 1 + floor(log2(n p_i))).
    rng = random.Random(0)
    n = 5000
    keys = make_keys(n, 0)
    freq = zipf_frequencies(keys, 1.5, 0)
    preds = ExactOracle(freq).predict(keys)
    tops = learned_levels(preds, rng)
    for p, top in zip(preds, tops):
        d = max(0, 1 + math.floor(math.log2(n * p))) if p > 0 else 0
        assert top >= d


def test_frequent_items_are_higher_with_exact_oracle() -> None:
    sl, freq = build(5000, 1.5, "exact", 1)
    level_of = dict(zip(list(sl), sl.node_levels()))
    by_freq = sorted(freq, key=freq.get, reverse=True)
    top10 = [level_of[k] for k in by_freq[:10]]
    rest = [level_of[k] for k in by_freq[100:]]
    assert min(top10) > max(sum(rest) / len(rest), 2)
    # Lemma B.3 of [7]: the most frequent item is on at least 1 + floor(log2(n f_1))
    # paper levels, i.e. Pugh level >= 2 + floor(log2(n f_1)).
    n = len(freq)
    assert level_of[by_freq[0]] >= 2 + math.floor(math.log2(n * freq[by_freq[0]]))


def test_low_predictions_fall_back_to_coin_flips() -> None:
    # Items with p_i < 1/n are never placed deterministically; their extra
    # levels are geometric with parameter 1/2 ([7], Algorithm 1 line 10).
    n = 200_000
    preds = [0.0] * n
    preds[0] = 1.0  # one item gets all the predicted mass
    tops = learned_levels(preds, random.Random(5))
    others = tops[1:]
    assert abs(sum(others) / len(others) - 1.0) < 0.02  # mean of Geometric(1/2) failures = 1
    assert tops[0] >= 1 + math.floor(math.log2(n))


def test_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        LearnedSkipList([1, 2], [0.5])
    with pytest.raises(ValueError):
        LearnedSkipList([1, 1], [0.5, 0.5])


def test_early_exit_search_is_cheap_for_frequent_items() -> None:
    # With an exact oracle and s = 2, the most frequent key sits near the top,
    # so [7]'s early-exit search finds it in a few steps, while Pugh's search
    # always drops to level 1.
    from skipproj import SkipList

    sl, freq = build(20_000, 2.0, "exact", 3)
    top = max(freq, key=freq.get)
    sl.stats.reset()
    assert sl.search(top)
    early_steps = sl.stats.pointer_moves
    sl.stats.reset()
    assert SkipList.search(sl, top)
    pugh_steps = sl.stats.pointer_moves
    assert early_steps < pugh_steps
    assert early_steps <= 6
