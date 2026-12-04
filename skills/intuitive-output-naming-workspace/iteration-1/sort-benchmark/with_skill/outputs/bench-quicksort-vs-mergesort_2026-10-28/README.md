# Benchmark: quicksort vs mergesort (pure Python, random integer arrays)

This folder holds one benchmark run comparing hand-written pure-Python
implementations of **quicksort** (in-place, Hoare partition, middle-element
pivot) and **mergesort** (top-down recursive, allocates new lists) on random
integer arrays of 1,000 / 10,000 / 100,000 elements (values 0–10⁹, seeded
RNG). Each algorithm was timed with `time.perf_counter()` on a fresh copy of
the same unsorted data per repeat; every result was verified against
`sorted()` and no mismatches occurred.

## Results (median wall-clock seconds)

| Size    | Quicksort | Mergesort | Mergesort ÷ quicksort |
|--------:|----------:|----------:|----------------------:|
| 1,000   | 0.0011    | 0.0015    | 1.36×                 |
| 10,000  | 0.0131    | 0.0182    | 1.39×                 |
| 100,000 | 0.1650    | 0.1943    | 1.18×                 |

Quicksort was faster than this mergesort implementation at every size
(1.2–1.4× on medians), consistent with quicksort's lower constant factors
in-place vs. mergesort's allocations. Note the 100k mergesort *best* time
(0.1519s) was faster than its median — measurement noise from allocations/GC
is visible at that scale. These timings are for these specific Python
implementations, not the algorithms' asymptotic behavior (both O(n log n)).

## How to reproduce

```sh
python3 benchmark_quicksort_mergesort.py
```

Run from inside this folder; it rewrites `timing_results.csv` and
`timing_results.json` in place.

## Files

- `benchmark_quicksort_mergesort.py` — the benchmark script (contains both
  sort implementations, timing harness, correctness checks, CSV/JSON writers).
- `timing_results.csv` — raw per-repeat timings
  (columns: `algorithm,size,repeat,seconds,sorted_ok`; 140 rows).
- `timing_results.json` — metadata (seed, sizes, repeats, implementations,
  Python/platform versions, UTC timestamp), summary statistics
  (median/mean/best/stdev), raw times, and speedup ratios.

## Run details

- Date: 2026-10-28 (UTC timestamp inside the JSON)
- Seed: 20261028 (same data for both algorithms at each size)
- Repeats: 50 (1k), 15 (10k), 5 (100k)
- Python 3.12.13, x86_64, Linux (full platform string in the JSON)

## Related

- Sibling runs (if any) live next to this folder under
  `/tmp/opencode/evals/sort-benchmark/`; a `without_skill` counterpart may
  exist at `/tmp/opencode/evals/sort-benchmark/without_skill/work`.
