# Quicksort vs Mergesort Benchmark (pure Python)

Generated: 2026-10-28T05:01:50+00:00

## Environment

- Python: 3.12.13 (main, Jun 11 2026, 04:03:26) [Clang 22.1.3 ]
- Platform: Linux-5.15.0-186-generic-x86_64-with-glibc2.31
- CPU: Intel(R) Xeon(R) Gold 6336Y CPU @ 2.40GHz
- Data: arrays of random ints in [0, 10,000,000], seed 20261028 (duplicates possible)
- Timing: `time.perf_counter()` around the sort call only; data generation, the input copy and GC are excluded; every result verified against `sorted()`.

## Results

Mean ± stdev over repeats, with best-of in parentheses.

| n | quicksort (ms) | mergesort (ms) | comparison (means) |
|---:|---|---|---|
| 1,000 | 1.8 ± 0.1 (min 1.7) | 1.5 ± 0.0 (min 1.5) | mergesort 1.18x faster |
| 10,000 | 23.7 ± 0.8 (min 23.0) | 18.5 ± 0.1 (min 18.5) | mergesort 1.28x faster |
| 100,000 | 307.8 ± 12.4 (min 294.3) | 211.3 ± 36.2 (min 169.5) | mergesort 1.46x faster |

## Notes

- Both implementations are pure Python, so absolute times are dominated by interpreter overhead rather than memory bandwidth.
- Quicksort here sorts in place with O(log n) stack; this mergesort allocates new sublists on every merge (O(n) auxiliary memory per level).
- On random data both are average-case O(n log n); the differences in the table come from constant factors, not asymptotics.
- Raw per-run timings: `sort_benchmark_results.json`; machine-readable summary: `sort_benchmark_results.csv`.
