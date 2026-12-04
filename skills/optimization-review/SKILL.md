---
name: Optimization Review
description: Review just-written or just-edited code for performance problems and suggest concrete fixes. Run it after finishing any non-trivial coding change — a new function, module, loop, query, or data/ML pipeline — before reporting the task done. Skip trivial edits (renames, comments, config values).
---

## Goal
Run this review on the code you just produced, before considering a coding task done. Report findings even when the code is otherwise correct — correctness and performance are separate passes.

## When to run
- After writing a new function, module, loop, query, or data/ML pipeline.
- After editing an existing hot path or allocation-heavy code.
- Skip only for trivial edits (renames, comments, config values, one-line glue with no loop/allocation/IO).

## Scope of review
Review only the code you added or changed in this task, plus its immediate callers/callees when a problem clearly crosses that boundary. Do not audit the whole repository.

## What to look for

### 1. Redundant work
- Repeated computation that could be hoisted out of a loop or memoized.
- Duplicate IO / network / DB calls that could be batched or cached.
- Recomputing derived values already available.
- Unnecessary copies, serialization round-trips, or conversions.
- Dead code and unreachable branches on the changed path.
- N+1 query patterns; work inside a loop that is constant across iterations.

### 2. Memory leaks & unbounded growth
- Collections, caches, or buffers that grow without eviction or a size bound.
- Listeners, subscriptions, timers, watchers, file handles, sockets, or DB connections that are registered/opened but never removed or closed.
- Long-lived references (module-level globals, closures, static maps) that pin objects and prevent GC.
- In managed runtimes: retained references defeating GC. In manual/RAII (C/C++/Rust): missing free/delete, ownership/lifetime issues, leaked handles.
- ML/GPU: tensors/graphs kept alive across iterations (e.g. accumulating loss tensors instead of scalars, holding autograd graph), unreleased device memory, growing lists of tensors.

### 3. CPU/GPU utilization & bottlenecks
- Blocking/synchronous calls on a hot or request path; serial work that could be parallelized or made async.
- Sync points that stall the device: host<->device transfers in a loop, `.item()`/`.cpu()`/`.numpy()` inside training loops, forced `synchronize()`.
- Small-batch or per-element work where vectorized/batched ops apply (numpy/pandas/tensor ops instead of Python loops).
- Data pipeline starving the compute: single-worker loading, no prefetch, transforms on the critical path, uncached decode.
- Poor complexity: accidental O(n^2) (nested membership tests, list `in` on hot path), wrong data structure (list where set/dict fits), sorting inside a loop.
- Under-used parallelism: no batching, missing mixed precision where appropriate, ignored vectorization/SIMD, GIL-bound CPU work that fits a process pool.
- Cache-hostile access patterns and excessive allocation in tight loops.

## How to report
After the review, output a section titled **Optimization Review**. Keep it tight and specific to the code just written.

- Order findings by impact: **High / Medium / Low**.
- For each finding give: what and where (`file:line` or function), why it costs (redundancy / leak / under-utilization + rough cost), and a concrete fix — ideally a code snippet or one-line diff.
- Separate **measured/certain** issues from **suspected** ones; say what would confirm a suspicion (a benchmark, profiler, or `nvidia-smi`/memory watch).
- If nothing meaningful is found, say so in one line — do not invent issues.
- Do not apply changes automatically. List recommendations; apply only what the user approves, unless they've asked you to fix as you go.

## Verifying before you claim a win
Prefer evidence over assertion. When practical, note the check that proves it: complexity argument, a micro-benchmark, a profiler run, peak-memory watch, or GPU utilization/`nvidia-smi`. Flag guesses as guesses.
