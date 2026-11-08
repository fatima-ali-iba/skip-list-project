"""Run every experiment in order and report the total time.

Usage (from the project root):  python experiments/run_all.py
Each experiment writes results/<name>.csv and results/<name>.png, and copies
the figure to report/figures/.
"""

from __future__ import annotations

import time

import exp1_search_cost
import exp2_space
import exp3_p_table
import exp4_insertion_order
import exp5_update_cost
import exp6_variability
import exp7_learned
import exp8_wallclock

EXPERIMENTS = [
    exp1_search_cost,
    exp2_space,
    exp3_p_table,
    exp4_insertion_order,
    exp5_update_cost,
    exp6_variability,
    exp7_learned,
    exp8_wallclock,
]


def main() -> None:
    """Run all experiments sequentially."""
    start = time.perf_counter()
    for module in EXPERIMENTS:
        print(f"=== {module.__name__} ===", flush=True)
        module.main()
    print(f"All experiments finished in {(time.perf_counter() - start) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
