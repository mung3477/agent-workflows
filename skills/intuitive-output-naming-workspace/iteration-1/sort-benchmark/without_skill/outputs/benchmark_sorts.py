#!/usr/bin/env python3
"""Benchmark quicksort vs mergesort on random integer arrays.

Sizes: 1,000 / 10,000 / 100,000 random integers. Each algorithm is timed
several times per size (smaller arrays get more repeats). Only the sort
call itself is timed; data generation and the defensive input copy are
excluded from the measurement.

Every produced ordering is verified against Python's built-in sorted().

Outputs are written to results/ next to this script:
  sort_benchmark_results.json  raw per-run timings + summary + environment
  sort_benchmark_results.csv   one summary row per (size, algorithm)
  report.md                    human-readable report with a results table

Stdlib only; data is fully seeded so the benchmark is reproducible.
"""

from __future__ import annotations

import csv
import gc
import json
import platform
import random
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS_DIR = HERE / "results"

SIZES = [1_000, 10_000, 100_000]
REPEATS = {1_000: 10, 10_000: 5, 100_000: 3}
BASE_SEED = 20261028
MIN_VALUE, MAX_VALUE = 0, 10_000_000  # duplicates will occur, on purpose


# ---------------------------------------------------------------------------
# Sorting algorithms (both pure Python, so the comparison is apples-to-apples)
# ---------------------------------------------------------------------------

def quicksort(arr):
    """Sort `arr` in place (and return it) using a 3-way quicksort.

    - Random pivot: no adversarial worst case on this data.
    - 3-way (Dutch flag) partition: handles duplicate values efficiently.
    - Recurse into the smaller side, loop on the larger: O(log n) stack depth.
    """
    _quicksort(arr, 0, len(arr) - 1)
    return arr


def _quicksort(arr, lo, hi):
    while lo < hi:
        pivot = arr[random.randint(lo, hi)]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            v = arr[i]
            if v < pivot:
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif v > pivot:
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1
        # Invariant: arr[lo:lt] < pivot, arr[lt:gt+1] == pivot, arr[gt+1:hi+1] > pivot
        if (lt - lo) < (hi - gt):
            _quicksort(arr, lo, lt - 1)
            lo = gt + 1
        else:
            _quicksort(arr, gt + 1, hi)
            hi = lt - 1


def mergesort(arr):
    """Top-down recursive mergesort; returns a new sorted list."""
    if len(arr) <= 1:
        return list(arr)
    mid = len(arr) // 2
    return _merge(mergesort(arr[:mid]), mergesort(arr[mid:]))


def _merge(left, right):
    merged = []
    append = merged.append
    i = j = 0
    len_left, len_right = len(left), len(right)
    while i < len_left and j < len_right:
        if left[i] <= right[j]:
            append(left[i])
            i += 1
        else:
            append(right[j])
            j += 1
    if i < len_left:
        merged.extend(left[i:])
    else:
        merged.extend(right[j:])
    return merged


ALGORITHMS = [("quicksort", quicksort), ("mergesort", mergesort)]


# ---------------------------------------------------------------------------
# Environment / helpers
# ---------------------------------------------------------------------------

def cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def run_benchmark():
    """Time both algorithms on every size; returns (runs, summary)."""
    runs = []
    summary = []
    for size in SIZES:
        repeats = REPEATS[size]
        times = {name: [] for name, _ in ALGORITHMS}
        print(f"\n=== n = {size:,}  ({repeats} repeats per algorithm) ===")
        for run_idx in range(1, repeats + 1):
            rng = random.Random(BASE_SEED + size + run_idx)
            data = [rng.randint(MIN_VALUE, MAX_VALUE) for _ in range(size)]
            expected = sorted(data)  # reference result
            for name, sort_fn in ALGORITHMS:
                arr = list(data)  # defensive copy, deliberately not timed
                start = time.perf_counter()
                out = sort_fn(arr)
                elapsed = time.perf_counter() - start
                if out != expected:
                    raise AssertionError(
                        f"{name} produced an incorrectly sorted result (n={size}, run={run_idx})"
                    )
                times[name].append(elapsed)
                runs.append(
                    {"size": size, "algorithm": name, "run": run_idx, "seconds": elapsed}
                )
                print(f"  {name:<10} run {run_idx:>2}/{repeats}: {elapsed:9.4f} s")
        for name, _ in ALGORITHMS:
            ts = times[name]
            summary.append(
                {
                    "algorithm": name,
                    "size": size,
                    "repeats": repeats,
                    "mean_seconds": statistics.mean(ts),
                    "median_seconds": statistics.median(ts),
                    "min_seconds": min(ts),
                    "max_seconds": max(ts),
                    "stdev_seconds": statistics.stdev(ts) if repeats > 1 else 0.0,
                }
            )
    return runs, summary


# ---------------------------------------------------------------------------
# Output writers
# ---------------------------------------------------------------------------

def write_json(meta, runs, summary, path):
    payload = {"meta": meta, "runs": runs, "summary": summary}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_csv(summary, path):
    fieldnames = [
        "algorithm",
        "size",
        "repeats",
        "mean_seconds",
        "median_seconds",
        "min_seconds",
        "max_seconds",
        "stdev_seconds",
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary)


def write_report(meta, summary, path):
    by_size = {}
    for row in summary:
        by_size.setdefault(row["size"], {})[row["algorithm"]] = row

    lines = [
        "# Quicksort vs Mergesort Benchmark (pure Python)",
        "",
        f"Generated: {meta['timestamp']}",
        "",
        "## Environment",
        "",
        f"- Python: {meta['python']}",
        f"- Platform: {meta['platform']}",
        f"- CPU: {meta['cpu']}",
        f"- Data: arrays of random ints in [{MIN_VALUE:,}, {MAX_VALUE:,}], "
        f"seed {BASE_SEED} (duplicates possible)",
        "- Timing: `time.perf_counter()` around the sort call only; data generation, "
        "the input copy and GC are excluded; every result verified against `sorted()`.",
        "",
        "## Results",
        "",
        "Mean ± stdev over repeats, with best-of in parentheses.",
        "",
        "| n | quicksort (ms) | mergesort (ms) | comparison (means) |",
        "|---:|---|---|---|",
    ]
    for size in SIZES:
        q = by_size[size]["quicksort"]
        m = by_size[size]["mergesort"]
        ratio = m["mean_seconds"] / q["mean_seconds"]
        if ratio >= 1.0:
            comparison = f"quicksort {ratio:.2f}x faster"
        else:
            comparison = f"mergesort {1.0 / ratio:.2f}x faster"
        q_txt = (
            f"{q['mean_seconds'] * 1e3:.1f} ± {q['stdev_seconds'] * 1e3:.1f} "
            f"(min {q['min_seconds'] * 1e3:.1f})"
        )
        m_txt = (
            f"{m['mean_seconds'] * 1e3:.1f} ± {m['stdev_seconds'] * 1e3:.1f} "
            f"(min {m['min_seconds'] * 1e3:.1f})"
        )
        lines.append(f"| {size:,} | {q_txt} | {m_txt} | {comparison} |")

    lines += [
        "",
        "## Notes",
        "",
        "- Both implementations are pure Python, so absolute times are dominated by "
        "interpreter overhead rather than memory bandwidth.",
        "- Quicksort here sorts in place with O(log n) stack; this mergesort allocates "
        "new sublists on every merge (O(n) auxiliary memory per level).",
        "- On random data both are average-case O(n log n); the differences in the "
        "table come from constant factors, not asymptotics.",
        "- Raw per-run timings: `sort_benchmark_results.json`; "
        "machine-readable summary: `sort_benchmark_results.csv`.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "timezone": "UTC",
        "python": sys.version.replace("\n", " "),
        "platform": platform.platform(),
        "cpu": cpu_model(),
        "seed": BASE_SEED,
        "sizes": SIZES,
        "repeats": {str(k): v for k, v in REPEATS.items()},
        "value_range": [MIN_VALUE, MAX_VALUE],
    }

    print("Benchmark: quicksort vs mergesort (pure Python)")
    print(f"Python {platform.python_version()} on {platform.platform()}")
    print(f"CPU: {cpu_model()}")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    gc_was_enabled = gc.isenabled()
    gc.disable()  # keep the timed sections free of collector pauses
    try:
        runs, summary = run_benchmark()
    finally:
        if gc_was_enabled:
            gc.enable()

    write_json(meta, runs, summary, RESULTS_DIR / "sort_benchmark_results.json")
    write_csv(summary, RESULTS_DIR / "sort_benchmark_results.csv")
    write_report(meta, summary, RESULTS_DIR / "report.md")

    print("\n=== Summary (mean seconds) ===")
    print(f"{'n':>8}  {'quicksort':>10}  {'mergesort':>10}")
    for size in SIZES:
        q = next(r for r in summary if r["size"] == size and r["algorithm"] == "quicksort")
        m = next(r for r in summary if r["size"] == size and r["algorithm"] == "mergesort")
        print(f"{size:>8,}  {q['mean_seconds']:>10.4f}  {m['mean_seconds']:>10.4f}")
    print(f"\nResults written to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
