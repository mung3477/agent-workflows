---
name: python-env
description: Use before running any Python script, installing any Python package, or creating any Python environment — even if the user never mentions environments. First searches the workspace and the host for a reusable environment (uv virtualenvs such as .venv-*, project venvs, pyproject/uv.lock projects, and conda/CUDA environments), verifies that a candidate actually works (interpreter version, required imports, CUDA match), and only when nothing fits creates a new dedicated uv venv (.venv-<task-slug> at the workspace top level) and installs dependencies into it with uv. Also covers how to invoke the chosen interpreter correctly and how to label environments so future agents can find them. Trigger this skill whenever the task involves python, pip, uv, torch/CUDA, training scripts, or "run this file".
---

# Python Environment: search before create

## Why this matters

This is a shared, long-lived GPU host. Several agents and humans work on it, and environments accumulate. If you blindly run `python` or `pip install`:

- Packages land in the **system python or conda base**, silently breaking other people's work — the single most expensive mistake on this host.
- Two agents doing unrelated tasks share one venv and fight over package versions.
- A training script gets a torch built for the wrong CUDA and fails after an hour of debugging instead of ten seconds of checking.

So the rule is: **discover → verify → reuse; create only as a last resort — and then dedicated to the task.**

## Step 0 — Host facts

Host specifics (GPUs, driver/CUDA versions, available tooling) are documented in the user-level and workspace `AGENTS.md`. Read them if not already in context. Never assume this skill's host details; always defer to `AGENTS.md`.

## Step 1 — Discover existing environments

Do this **before the first python/pip/uv command of a task**. It is cheap — a handful of read-only commands.

```bash
# 1. Inherited environment
echo "VIRTUAL_ENV=$VIRTUAL_ENV"

# 2. Virtualenvs in the workspace (uv convention: .venv-<slug> at the top level)
ls -d .venv* */.venv* 2>/dev/null

# 3. Deeper search, if the workspace is large or unfamiliar
find . -maxdepth 3 -type d \( -name '.venv*' -o -name 'venv' \) \
  -not -path '*/node_modules/*' -not -path '*/.git/*' 2>/dev/null

# 4. Project-managed environments
ls pyproject.toml uv.lock requirements.txt setup.py 2>/dev/null

# 5. Conda environments (on this host they live in /opt/conda/envs;
#    several are CUDA/ML environments, e.g. CUDA12)
conda env list
```

For each candidate, read its label if present: `cat <venv>/purpose.md` (created by this skill) or `<venv>/pyvenv.cfg`. The name plus label usually tells you what the environment was built for.

## Step 2 — Verify before reuse

A venv that *exists* is not a venv that *works*. Before reusing any candidate, check the things the task actually needs:

```bash
# Interpreter runs and has the right version?
<env>/bin/python -V                      # uv/venv style
conda run -n <env> python -V             # conda style

# Key imports the task needs actually resolve?
<env>/bin/python -c "import numpy, pandas; print('ok')"

# For ML/GPU tasks, check the torch↔CUDA match, not just the import:
<env>/bin/python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
```

Interpretation: the driver's CUDA being **newer** than `torch.version.cuda` is fine (backward compatible); the reverse fails. `cuda.is_available()` returning False is a red flag — find out why before choosing that env for GPU work.

## Step 3 — Decide

| Situation | Action |
|---|---|
| `pyproject.toml` + `uv.lock` present | `uv sync`, then run via `uv run <script>` — uv manages the env |
| A verified env fits this task | Reuse it (go to Step 5) |
| A conda env fits, verified via `conda run` | Reuse it via `conda run -n <env>` |
| Nothing fits | Create a dedicated venv (Step 4) |
| Genuinely ambiguous (e.g. two plausible envs, or reuse would upgrade/downgrade a shared env) | Ask the user |

Prefer **dedicated** over "close enough": if reuse would require installing or changing packages in an env another task depends on, create a new one instead. Environments are cheap; breakage is not.

## Step 4 — Create a dedicated venv

Create it at the **workspace top level**, named after the task (slug style: 2–5 lowercase-hyphenated words describing the task, per the `intuitive-output-naming` skill):

```bash
uv venv .venv-<task-slug>            # add --python 3.11 to pin a version if needed
uv pip install --python .venv-<task-slug>/bin/python <packages>
# or from a file:
uv pip install --python .venv-<task-slug>/bin/python -r requirements.txt
```

Notes:
- Use `uv pip install --python <env>/bin/python` — uv only auto-detects a venv literally named `.venv`, so the flag (or `VIRTUAL_ENV=<abs path>`) is required for `.venv-<slug>` names.
- uv venvs are seedless: no `pip`, no `setuptools`. That's fine for most packages, but older ones import `pkg_resources` at runtime and die with `ModuleNotFoundError`. Fix it inside that env: `uv pip install --python <env>/bin/python setuptools` — never "fix" it by installing into base.
- Never `pip install` without an env target; never `conda install` into `base`.

**Label it** so the next agent (or you, next week) can discover it in Step 1:

```bash
printf 'task: <one line>\ncreated: <date>\nkey packages: <torch 2.x cu121, ...>\n' \
  > .venv-<task-slug>/purpose.md
```

## Step 5 — Use the environment correctly

- Invoke the interpreter **by path** — no activation needed:
  `.venv-<task-slug>/bin/python script.py`
- If a tool insists on an activated env, do it inside one shell command:
  `source .venv-<task-slug>/bin/activate && python script.py`
- For conda envs: `conda run --no-capture-output -n <env> python script.py`
  (`--no-capture-output` prevents conda from swallowing/buffering stdout).
- Subprocesses, notebook kernels, and `#!/usr/bin/env python` shebangs must point at the chosen interpreter too.

## Hard rules

- Never install into the system python, conda `base`, or another task's environment.
- Don't run task scripts with the system or conda-`base` python just because it happens to have the package. `base` is for tooling, not tasks — reuse a *project/task* env or create a dedicated one.
- Never `sudo pip`. Ever.
- Never delete or recreate an existing environment you did not create without asking.
- Never reuse an env for an unrelated task when that means changing its package versions.

## Worked example

> Task: "Fine-tune the NER model on the new dataset."

1. **Discover:** no `$VIRTUAL_ENV`; workspace has `pyproject.toml` (no lock) and `.venv-fscil-eval/`; conda lists `CUDA12`, `srgpt`, …
2. **Verify:** `.venv-fscil-eval/bin/python -c "import torch; ..."` → torch 2.1+cu121, `cuda.is_available()=True`; but the task needs `transformers>=4.40` and the env has 4.30.
3. **Decide:** upgrading a shared eval env could break its owner's work → create dedicated.
4. **Create:** `uv venv .venv-ner-finetune --python 3.11` → `uv pip install --python .venv-ner-finetune/bin/python torch transformers datasets` → write `purpose.md`.
5. **Run:** `.venv-ner-finetune/bin/python train.py --data data/ner_v2.jsonl`.

## Checklist

- [ ] Searched workspace venvs, project files, and conda envs before installing anything
- [ ] Verified interpreter version, required imports, and (for GPU) the torch↔CUDA match
- [ ] Reused only when nothing needed changing; otherwise created `.venv-<task-slug>` at workspace top level
- [ ] Installed with `uv pip install --python <env>/bin/python`, never bare pip
- [ ] Wrote `purpose.md` inside any venv created
- [ ] Invoked the interpreter by path (or `conda run`), never relied on ambient `python`
