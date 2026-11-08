# Skip Lists: a probabilistic alternative to balanced trees

Course project for Algorithms (Fall 2026), Fatima Ali. It is an exposition of
Pugh (1990) and follow-up work. The specification is `docs/proposal.pdf`.
Paper numbers [1]–[8] follow the proposal; the PDFs are in `papers/`, and
[4] is missing (see `papers/MISSING.txt`).

## Setup

Python 3.11 or newer. The only dependencies are numpy, matplotlib, pandas and
pytest.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

(Developed with Python 3.15.2. The versions are pinned in `requirements.txt`.)

## Run everything

```bash
.venv/bin/python -m pytest                      # 113 tests, about 1 s
cd experiments && ../.venv/bin/python run_all.py  # all 8 experiments, about 10 min
cd .. && .venv/bin/python report/draw_running_example.py   # running-example figures
```

Each experiment can also be run on its own, e.g.
`cd experiments && ../.venv/bin/python exp3_p_table.py`. Every experiment
writes `results/<name>.csv` and `results/<name>.png`, and copies the figure
to `report/figures/`. All randomness is seeded (seeds 0–4 unless stated).

## Layout

```
src/skipproj/        the package
  skiplist.py        Pugh's skip list [1]: randomLevel, MaxLevel = L(N), search/insert/delete with the update vector, range_query
  avl.py             AVL tree baseline, with comparison and rotation counts
  det_skiplist.py    top-down 1-2-3 deterministic skip list [3], with a gap-invariant check
  learned.py         learning-augmented skip list [7] (Algorithm 1 + early-exit search) and the exact/noisy/wrong oracles
  stats.py           shared operation counters (comparisons, pointer moves, pointer updates, rotations)
  workloads.py       seeded key sets, insertion orders, Zipf frequencies
tests/               pytest suites (randomised comparison against Python sets, edge cases, paper examples)
experiments/         exp1..exp8 + run_all.py + common.py
results/             CSV + PNG per experiment, exp3_p_table.md, summary.md
report/              notes.md, running_example.md, fu2025_reading.md, coverage.md, figures/, draw_running_example.py
docs/proposal.pdf    the proposal (spec)
papers/              reference papers
```

## What is counted

Every structure has a `stats` object (`src/skipproj/stats.py`) with:

- **comparisons**: each key comparison (`<`, `>`, `==`), including those
  against sentinel keys such as Pugh's NIL.
- **right_moves / down_moves**: pointer follows. For skip lists,
  `right_moves + down_moves` is the search path length of Pugh's analysis.
- **pointer_updates**: pointer writes during insert and delete.
- **rotations**: AVL only.

A Pugh skip-list search makes exactly path length + 2 comparisons: one
failing test per level, one per right move and a final equality test. Pugh
counts path length + 1 [1].

## Experiments

| # | script | what | sizes |
|---|---|---|---|
| 1 | `exp1_search_cost.py` | comparisons per search vs n for skip list p=1/2, 1/4, AVL, 1-2-3; Pugh's bound overlaid | n = 10^3..10^6, 5 seeds, 20 000 searches each |
| 2 | `exp2_space.py` | pointers per node vs p against 1/(1−p); total pointers vs n | n = 10^5 (vs p); 10^3..10^5 (vs n); 5 seeds |
| 3 | `exp3_p_table.py` | reproduction of Pugh's Table 1 | n = 10^5, 5 seeds |
| 4 | `exp4_insertion_order.py` | random / sorted / reverse inserts: comparisons, rotations, time | n = 10^5, 5 seeds |
| 5 | `exp5_update_cost.py` | insert/delete cost = search cost + pointer updates ∝ level | n = 10^3..10^5, 5 seeds |
| 6 | `exp6_variability.py` | distribution and tail of search path lengths for p = 1/2, 1/4, 1/8 | n = 2^16, 5 seeds × all keys |
| 7 | `exp7_learned.py` | learned vs standard skip list on Zipf queries, exact/noisy/wrong oracle | n = 10^5, s = 0.5..2; plus n = 10^3..10^5 at s = 0.5, 2; 5 seeds |
| 8 | `exp8_wallclock.py` | wall-clock insert/search/delete, skip list vs AVL vs 1-2-3, per insertion order | n = 10^3..10^6 (see below) |

### Where the sizes were reduced to fit about 10 minutes (pure Python)

- **Experiment 8** (wall clock): n = 10³ and 10⁴ use 5 seeds × 3 runs
  (median of 3). n = 10⁵ uses **3 seeds** × 3 runs. n = 10⁶ uses **1 seed ×
  1 run** (no error bar). A full 5 × 3 grid at 10⁶ would take about 20
  minutes on its own.
- **Experiments 2–7** stop at n = 10⁵ (experiment 6 uses n = 2¹⁶ to match
  Pugh's Figure 8). These measure counts, not time, and their trends are
  already clear on the log-n scale. Experiment 1 covers n up to 10⁶ with 5
  full seeds.
- Searches are sampled: 20 000 random stored keys per (n, seed) in
  experiments 1/3/4, and 50 000 Zipf queries in experiment 7.

Wall-clock times include the cost of updating the counters, which is the same
kind of overhead for every structure. Timing uses `time.perf_counter` with
the garbage collector paused.

## Notes on fidelity to the papers

- `SkipList` follows Figures 2, 4 and 5 of [1] directly. It stores a set, so
  a duplicate insert returns False instead of overwriting a value.
- `DeterministicSkipList` translates [3]'s `Insert` code line by line, with
  one fix: [3] returns before adding a new top level when the key is a
  duplicate. Deletion follows [3]'s prose description, because [3] gives no
  code for it.
- `LearnedSkipList` builds its levels with Algorithm 1 of [7] and searches
  with the early-exit rule described in [7] §1. See
  `report/fu2025_reading.md`.
