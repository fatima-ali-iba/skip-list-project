# Key numbers to quote

All numbers come from the CSVs in `results/` (produced by `experiments/run_all.py`).
"Comparisons" are key comparisons per operation, counted by the instrumented structures.
Means are over 5 seeds unless stated otherwise; ± is the standard deviation across seeds.
Paper numbers in brackets follow the proposal's reference list [1]–[8].

## Sizes actually used (deviations from the spec)

| Experiment | Spec | Used | Why |
|---|---|---|---|
| 1 search cost vs n | 10^3 – 10^6, 5 seeds | 10^3 – 10^6, 5 seeds | as specified |
| 2–7 | up to 10^6 | up to 10^5 (exp 6: n = 2^16) | pure-Python build time; keeps run_all.py under ~10 min |
| 8 wall clock | 10^3 – 10^6, 5 seeds | 5 seeds up to 10^4, 3 seeds at 10^5, 1 seed at 10^6 | same; each measurement is the median of several runs |

## 1. Search cost vs n (exp1_search_cost.csv)

| n | skip list p=1/2 | skip list p=1/4 | AVL tree | 1-2-3 skip list [3] | Pugh bound p=1/2 | Pugh bound p=1/4 |
|---|---|---|---|---|---|---|
| 10^3 | 20.17 ± 1.35 | 19.60 ± 1.47 | 14.26 ± 0.15 | 15.90 ± 0.10 | 22.93 | 22.26 |
| 10^4 | 27.00 ± 0.77 | 25.28 ± 0.85 | 19.34 ± 0.07 | 20.64 ± 0.11 | — | — |
| 10^5 | 33.25 ± 1.04 | 33.06 ± 2.80 | 24.37 ± 0.15 | 24.96 ± 0.34 | — | — |
| 10^6 | 39.62 ± 1.46 | 38.05 ± 0.84 | 29.48 ± 0.14 | 29.78 ± 0.07 | 42.86 | 42.20 |

Pugh bound = L(n)/p + 1/(1−p) + 1 with L(n) = log_{1/p} n [1]. Every skip-list mean is below it.
Skip lists make 1.3–1.4× the comparisons of AVL; the 1-2-3 list is 1–12 % above AVL (gap shrinks with n).

## 2–3. Space and Pugh's p table (exp2_space.csv, exp3_p_table.csv)

Pointers per node match 1/(1−p) to within 0.1 % at n = 10^5 for every p from 0.05 to 0.8
(e.g. p = 1/2: 2.0011; p = 1/4: 1.3340; p = 0.8: 5.0009), and are flat in n (p = 1/2: 1.979 at 10^3 → 2.001 at 10^5).

| p | Pugh: normalised search | measured normalised comparisons | Pugh: pointers/node | measured pointers/node |
|---|---|---|---|---|
| 1/2 | 1.00 | 1.000 | 2.00 | 2.001 ± 0.004 |
| 1/e | 0.94 | 0.911 | 1.58 | 1.582 ± 0.003 |
| 1/4 | 1.00 | 0.994 | 1.33 | 1.334 ± 0.001 |
| 1/8 | 1.33 | 1.259 | 1.14 | 1.143 ± 0.001 |
| 1/16 | 2.00 | 1.793 | 1.07 | 1.067 ± 0.001 |

n = 10^5. Pugh's column is (L(n)/p) normalised; measured costs include the +1/(1−p) term, which
narrows the gap for small p — see `theory_normalised_full` in the CSV (1/16 → 1.891).

## 4. Insertion order, n = 10^5 (exp4_insertion_order.csv)

| structure | order | insert comparisons | rotations / insert | insert time (µs) | search comparisons afterwards |
|---|---|---|---|---|---|
| skip list p=1/2 | random | 31.06 | 0 | 2.39 | 33.25 |
| skip list p=1/2 | sorted | 33.20 | 0 | 1.97 | 33.75 |
| skip list p=1/2 | reverse | 17.05 | 0 | 1.23 | 32.94 |
| AVL tree | random | 23.18 | 0.70 | 5.34 | 24.37 |
| AVL tree | sorted | 31.38 | 1.00 | 5.58 | 23.91 |
| AVL tree | reverse | 15.69 | 1.00 | 4.94 | 24.16 |

The finished structure does not depend on order (search ≈ 33 in all three). Per-insert cost does:
reverse-sorted inserts always land at the front, so they are cheaper. AVL does one rotation per
insert on sorted input vs 0.7 on random.

## 5. Update cost (exp5_update_cost.csv)

Insert and delete comparisons equal search comparisons (p = 1/2, n = 10^5: search 33.26, insert 33.22, delete 33.22).
Pointer writes per operation are constant in n and match 2/(1−p) for insert and 1/(1−p) for delete:

| p | insert pointer updates | delete pointer updates | theory |
|---|---|---|---|
| 1/2 | 4.01 | 2.01 | 4, 2 |
| 1/4 | 2.66 | 1.33 | 2.67, 1.33 |

## 6. Variability, n = 2^16, 327,680 searches (exp6_variability.csv)

| p | mean path | sd | Pugh expected bound | p99 | max | P(path > 2× mean) |
|---|---|---|---|---|---|---|
| 1/2 | 29.33 | 4.86 | 34.00 | 42 | 60 | 0.0006 % |
| 1/4 | 28.50 | 8.54 | 33.33 | 53 | 77 | 0.38 % |
| 1/8 | 35.72 | 13.70 | 43.81 | 76 | 125 | 1.59 % |

Smaller p ⇒ much larger spread, which is Pugh's reason to prefer p = 1/2 when variability matters [1].

## 7. Learning-augmented skip list [7], Zipf queries, n = 10^5 (exp7_learned.csv, part A)

Mean key comparisons (early-exit search for all variants — see note):

| s | standard | exact oracle | noisy oracle | wrong oracle |
|---|---|---|---|---|
| 0.5 | 45.88 | 47.19 | 46.73 | 49.00 |
| 1.0 | 46.05 | 33.27 | 33.48 | 49.82 |
| 1.5 | 46.36 | 14.48 | 15.66 | 50.55 |
| 2.0 | 46.24 | 8.68 (0.19×) | 11.42 (0.25×) | 51.52 (1.11×) |

Cost vs n at s = 2 (part B, path length): exact oracle 3.51 / 4.21 / 4.19 for n = 10^3 / 10^4 / 10^5
(flat), standard 14.68 / 23.25 / 29.91 (grows like log n). At s = 0.5 the oracle gives no benefit.
The wrong oracle stays within 1.07–1.12× of standard across all s.

Note: [7]'s analysis uses a search that stops as soon as it meets the key. With Pugh's search, which
always descends to level 1, the learned levels give no benefit (`pugh_mean_comparisons` column:
34.55 vs 34.12 at s = 2). Early-exit search does more comparisons than Pugh's on the standard list
(≈46 vs ≈33) because of the extra equality test per step.

## 8. Wall clock (exp8_wallclock.csv), random order, µs per operation

Each seed's value is the median of its repeated runs; the table gives the mean of those over seeds,
the same statistic the figure plots.

| n | insert: skip / AVL / 1-2-3 | search: skip / AVL / 1-2-3 | delete: skip / AVL / 1-2-3 |
|---|---|---|---|
| 10^3 | 1.41 / 3.13 / 1.90 | 0.90 / 0.45 / 0.66 | 1.23 / 2.72 / 2.09 |
| 10^4 | 1.78 / 4.21 / 2.62 | 1.28 / 0.59 / 0.87 | 1.59 / 3.80 / 2.77 |
| 10^5 | 2.65 / 5.45 / 3.29 | 2.47 / 0.83 / 1.22 | 2.77 / 4.99 / 3.57 |
| 10^6 (1 seed) | 3.89 / 6.83 / 4.76 | 4.08 / 1.40 / 2.11 | 4.21 / 6.58 / 5.09 |

In Python the skip list inserts and deletes faster than AVL (no rebalancing work), but AVL searches
2–3× faster, matching its ~25 % fewer comparisons plus cheaper per-step work. Sorted and reverse
orders give the same picture (see CSV); the skip list's search time is order-independent.
