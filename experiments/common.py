"""Helpers shared by the experiment scripts: paths, seeds, plotting, timing."""

from __future__ import annotations

import gc
import math
import os
import shutil
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RESULTS = ROOT / "results"
FIGURES = ROOT / "report" / "figures"
RESULTS.mkdir(exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

#: Every experiment repeats over these seeds unless its docstring says otherwise.
SEEDS = [0, 1, 2, 3, 4]

#: One colour per structure, used in every figure.
COLORS = {
    "skip list p=1/2": "#1f77b4",
    "skip list p=1/4": "#17becf",
    "AVL tree": "#ff7f0e",
    "1-2-3 skip list": "#2ca02c",
    "standard": "#1f77b4",
    "exact oracle": "#2ca02c",
    "noisy oracle": "#9467bd",
    "wrong oracle": "#d62728",
}


def setup_style() -> None:
    """Apply one consistent matplotlib style to all figures."""
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "legend.fontsize": 8.5,
            "legend.framealpha": 0.9,
        }
    )


def save_csv(df: pd.DataFrame, name: str) -> Path:
    """Write ``df`` to results/<name>.csv and return the path."""
    path = RESULTS / f"{name}.csv"
    df.to_csv(path, index=False)
    return path


def save_figure(fig: plt.Figure, name: str) -> Path:
    """Save ``fig`` as results/<name>.png and copy it to report/figures/."""
    path = RESULTS / f"{name}.png"
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    shutil.copyfile(path, FIGURES / path.name)
    return path


def mean_std(df: pd.DataFrame, by: list[str], value: str) -> pd.DataFrame:
    """Group ``df`` by ``by`` and return mean and standard deviation of ``value`` (over seeds)."""
    g = df.groupby(by, sort=True)[value].agg(["mean", "std", "count"]).reset_index()
    g["std"] = g["std"].fillna(0.0)
    return g


def pugh_L(n: float, p: float) -> float:
    """L(n) = log_{1/p} n [1]."""
    return math.log(n) / math.log(1.0 / p)


def pugh_path_bound(n: float, p: float) -> float:
    """Pugh's bound on the expected search path length, L(n)/p + 1/(1-p) [1]."""
    return pugh_L(n, p) / p + 1.0 / (1.0 - p)


def pugh_comparison_bound(n: float, p: float) -> float:
    """Pugh's expected number of comparisons, L(n)/p + 1/(1-p) + 1 ([1], 'Constant factors')."""
    return pugh_path_bound(n, p) + 1.0


def timed(fn: Callable[[], object]) -> float:
    """Run ``fn`` once with the garbage collector paused; return elapsed seconds (perf_counter)."""
    gc.collect()
    gc.disable()
    try:
        start = time.perf_counter()
        fn()
        return time.perf_counter() - start
    finally:
        gc.enable()


class Stopwatch:
    """Prints how long an experiment took."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.start = time.perf_counter()

    def done(self) -> float:
        """Print and return the elapsed time in seconds."""
        elapsed = time.perf_counter() - self.start
        print(f"[{self.name}] finished in {elapsed:.1f} s")
        return elapsed
