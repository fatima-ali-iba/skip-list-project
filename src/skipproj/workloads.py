"""Workload generators shared by tests and experiments (all seeded)."""

from __future__ import annotations

import random

import numpy as np

ORDERS = ("random", "sorted", "reverse")


def make_keys(n: int, seed: int) -> list[int]:
    """Return ``n`` distinct integer keys drawn from [0, 10n), in sorted order."""
    rng = random.Random(seed)
    return sorted(rng.sample(range(10 * n), n))


def insertion_order(keys: list[int], order: str, seed: int) -> list[int]:
    """Return ``keys`` arranged in the given order: "random", "sorted" or "reverse"."""
    if order == "sorted":
        return sorted(keys)
    if order == "reverse":
        return sorted(keys, reverse=True)
    if order == "random":
        shuffled = list(keys)
        random.Random(seed).shuffle(shuffled)
        return shuffled
    raise ValueError(f"unknown order {order!r}; expected one of {ORDERS}")


def zipf_frequencies(keys: list[int], s: float, seed: int) -> dict[int, float]:
    """Zipf query frequencies f(rank r) = r^(-s) / sum_j j^(-s) over ``keys``.

    Ranks are assigned to keys by a random permutation, so popular keys are
    spread over the key range rather than all being the smallest keys.
    """
    n = len(keys)
    weights = 1.0 / np.arange(1, n + 1, dtype=float) ** s
    weights /= weights.sum()
    ranked = list(keys)
    random.Random(seed).shuffle(ranked)
    return {k: float(w) for k, w in zip(ranked, weights)}


def sample_queries(freq: dict[int, float], m: int, seed: int) -> list[int]:
    """Draw ``m`` query keys independently from the distribution ``freq``."""
    keys = np.fromiter(freq.keys(), dtype=np.int64, count=len(freq))
    probs = np.fromiter(freq.values(), dtype=float, count=len(freq))
    probs /= probs.sum()
    rng = np.random.default_rng(seed)
    return keys[rng.choice(len(keys), size=m, p=probs)].tolist()


def entropy_bits(freq: dict[int, float]) -> float:
    """Shannon entropy H(f) = sum_i f_i log2(1/f_i), in bits."""
    f = np.fromiter(freq.values(), dtype=float, count=len(freq))
    f = f[f > 0]
    return float(-(f * np.log2(f)).sum())
