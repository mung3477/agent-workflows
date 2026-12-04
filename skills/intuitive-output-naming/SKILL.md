---
name: intuitive-output-naming
description: Use this skill whenever you create a directory to hold generated outputs — run outputs, experiment results, artifacts, logs, reports, exports, downloads, screenshots, benchmarks, checkpoints, or any folder a script or agent will write files into. It names folders so humans and other agents can understand them at a glance (task slug first, then date, then run id) instead of opaque timestamp+run-id names. Use it even when the user didn't mention naming, even when a tool auto-generates the output path, and especially when outputs will be revisited later or shared with other people or agents.
---

# Intuitive Output Naming

## Why this matters

Output folders named `20251028_143201_9f3a2b` or `run_4f9d2c` are unique but semantically empty. Weeks later, nobody — human or agent — can tell what any of them contain without opening each one. When several agents work on the same project, they also cannot find each other's outputs by name, so they duplicate work or ask the user things the filesystem could have answered.

A folder name is free documentation. The goal: **keep the uniqueness that timestamps and run ids provide, and add the meaning they lack.** Do not discard the timestamp or run id — make it the tail of the name, not the whole name.

## The convention

    <task-slug>_<YYYY-MM-DD>[_<run-id>]

Example: `train-bert-ner_2025-10-28_9f3a2b`

Three segments, underscore-separated, always in this order.

### 1. Task slug (first — this is the part that carries meaning)

- 2–5 words describing **what was produced**, lowercase, hyphen-separated: `sales-forecast-prophet`, `extract-invoices-tesseract`, `user-auth-tests`.
- Derive it from the actual task, not generic vocabulary. A reader should know which run to open without looking inside.
- Keep it ≤ ~32 characters; abbreviate the less-important words, never the important ones.
- Avoid slugs that could describe anything: `output`, `results`, `temp`, `data`, `final`, `new`, `test`, `run`. These defeat the purpose.
- If two runs differ in a meaningful way (hyperparameters, input file, variant), put that difference in the slug — `train-bert-lr2e-5_...` vs `train-bert-lr3e-5_...`. A readable differentiator beats a second counter.

### 2. Date, as `YYYY-MM-DD`

- Sorts correctly, is unambiguous across locales, and answers "what happened last Tuesday" with a simple glob.
- Use the current local date at the time you create the folder.

### 3. Run id (keep it, at the end)

- If a framework or workflow already generates a run id or timestamp token, keep it as the last segment so existing tooling that expects it still works.
- If nothing provides an id, omit this segment; add a short suffix (`-2`, `-3`, or 4 random hex characters) only when needed to avoid a collision.

## Before creating the folder

1. Check the target directory for an existing folder with the same name. If one exists, do **not** overwrite or silently reuse it — append `-2`, `-3`, ... or extend the id suffix.
2. If the user specified a folder name, their choice wins. This convention applies when you choose the name, not to override the user.
3. If a tool or script hardcodes its output path (many CLIs and libraries do), don't fight it: create an intuitively named parent folder and point the tool's output inside it — e.g. `train-bert-ner_2025-10-28_9f3a2b/wandb/run_20251028_143201/` — or use the tool's `--output-dir` / config option if it has one.

## Pair every output folder with a README.md

The name answers "what is this"; a small `README.md` (or `run_info.json` for machine readers) answers everything else. Write one whenever the folder holds nontrivial results, containing:

- A one-paragraph description of the task and what the outputs are.
- The command, prompt, or config used to produce them.
- Timestamps, run id, model or tool versions.
- Pointers to related folders (inputs, previous runs, follow-up work).

This file is what actually enables agent-to-agent collaboration: the next agent reads it instead of reverse-engineering your files.

## Worked examples

| Context | Bad | Good |
|---|---|---|
| Fine-tuning run | `20251028_143201_9f3a2b` | `train-bert-ner_2025-10-28_9f3a2b` |
| Data extraction | `output_2` | `extract-invoices-tesseract_2025-10-28` |
| Repeated runs, same task, same day | `run2`, `run2_final` | `train-bert-lr2e-5_2025-10-28_9f3a2b`, `train-bert-lr3e-5_2025-10-28_c81e7c` |
| Benchmark | `bench` | `bench-qwen-coder-hotpotqa_2025-10-28` |
| Tool that fixes its own path | (fighting the tool) | `eval-mmlu_2025-10-28_7d1f/<tool's own folder>` |

## Checklist

- [ ] Slug first: 2–5 words, lowercase-hyphenated, says what was produced
- [ ] Date second: `YYYY-MM-DD`
- [ ] Run id last (kept from the framework, if any)
- [ ] No collision with an existing folder
- [ ] `README.md` written for nontrivial outputs
