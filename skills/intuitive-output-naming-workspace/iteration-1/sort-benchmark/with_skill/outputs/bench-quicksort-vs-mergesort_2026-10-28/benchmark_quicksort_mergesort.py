#!/usr/bin/env python3
"""Benchmark pure-Python quicksort vs mergesort on random integer arrays.

Sizes: 1,000 / 10,000 / 100,000 random integers. Each algorithm is run
several times per size on a fresh copy of the same unsorted data; wall-clock
time is taken with time.perf_counter(). Results are written as CSV (raw
per-repeat timings) and JSON (metadata + summary statistics) next to this
script, under timing_results.{csv,json}.
"""

import csv
import json
import platform
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

SIZES = [1_000, 10_000, 100_000]
REPEATS = {1_000: 50, 10_000: 15, 100_000: 5}
SEED = 20261028
MAX_VALUE = 10**9

OUT_DIR = Path(__file__).resolve().parent
CSV_PATH = OUT_DIR / "timing_results.csv"
JSON_PATH = OUT_DIR / "timing_results.json"


def quicksort(a, lo=0, hi=None):
    """In-place quicksort, Hoare partition, middle-element pivot.

    Recurses into the smaller half and loops on the larger half, so the
    stack depth stays O(log n).
    """
    if hi is None:
        hi = len(a) - 1
    while lo < hi:
        # Hoare partition.
        pivot = a[(lo + hi) // 2]
        i = lo - 1
        j = hi + 1
        while True:
            i += 1
            while a[i] < pivot:
                i += 1
            j -= 1
            while a[j] > pivot:
                j -= 1
            if i >= j:
                break
            a[i], a[j] = a[j], a[i]
        # Recurse on smaller half, iterate on larger half.
        if j - lo < hi - j:
            quicksort(a, lo, j)
            lo = j + 1
        else:
            quicksort(a, j + 1, hi)
            hi = j
    return a


def mergesort(a):
    """Top-down recursive mergesort; returns a new sorted list."""
    n = len(a)
    if n <= 1:
        return a
    mid = n // 2
    left = mergesort(a[:mid])
    right = mergesort(a[mid:])
    return _merge(left, right)


def _merge(left, right):
    result = []
    append = result.append
    i = j = 0
    n_left, n_right = len(left), len(right)
    while i < n_left and j < n_right:
        if left[i] <= right[j]:
            append(left[i])
            i += 1
        else:
            append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def main():
    rng = random.Random(SEED)
    raw = []       # rows for the CSV
    summary = []   # per (algorithm, size) stats for the JSON

    for size in SIZES:
        data = [rng.randint(0, MAX_VALUE) for _ in range(size)]
        expected = sorted(data)
        for name, fn in (("quicksort", quicksort), ("mergesort", mergesort)):
            times = []
            for rep in range(REPEATS[size]):
                arr = data.copy()
                t0 = time.perf_counter()
                result = fn(arr)
                t1 = time.perf_counter()
                ok = result == expected
                times.append(t1 - t0)
                raw.append(
                    {"algorithm": name, "size": size, "repeat": rep,
                     "seconds": t1 - t0, "sorted_ok": ok}
                )
                if not ok:
                    raise SystemExit(
                        f"BUG: {name} produced wrong output "
                        f"(size={size}, repeat={rep})"
                    )
            med = statistics.median(times)
            summary.append({
                "algorithm": name,
                "size": size,
                "repeats": REPEATS[size],
                "median_s": med,
                "mean_s": statistics.fmean(times),
                "best_s": min(times),
                "stdev_s": statistics.stdev(times) if len(times) > 1 else 0.0,
                "all_times_s": times,
            })
            print(f"size={size:>7,}  {name:<9}  median={med:.4f}s  "
                  f"best={min(times):.4f}s")

    speedups = {}
    for size in SIZES:
        q = next(s for s in summary if s["algorithm"] == "quicksort" and s["size"] == size)
        m = next(s for s in summary if s["algorithm"] == "mergesort" and s["size"] == size)
        speedups[str(size)] = m["median_s"] / q["median_s"]
        print(f"size={size:>7,}  mergesort/quicksort median ratio = "
              f"{m['median_s'] / q['median_s']:.2f}x")

    with CSV_PATH.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["algorithm", "size", "repeat", "seconds", "sorted_ok"]
        )
        writer.writeheader()
        writer.writerows(raw)

    payload = {
        "meta": {
            "task": "Benchmark pure-Python quicksort vs mergesort on random integer arrays",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "seed": SEED,
            "max_value": MAX_VALUE,
            "sizes": SIZES,
            "repeats_per_size": {str(k): v for k, v in REPEATS.items()},
            "quicksort_impl": "in-place, Hoare partition, middle-element pivot, tail-call on larger half",
            "mergesort_impl": "top-down recursive, allocates new lists",
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "timer": "time.perf_counter",
        },
        "summary": summary,
        "mergesort_over_quicksort_median_ratio": speedups,
    }
    with JSON_PATH.open("w") as f:
        json.dump(payload, f, indent=2)

    print(f"\nWrote {CSV_PATH.name} ({len(raw)} rows) and {JSON_PATH.name}")


if __name__ == "__main__":
    main()
