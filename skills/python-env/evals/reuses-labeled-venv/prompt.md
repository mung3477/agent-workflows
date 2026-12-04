# Case: reuses-labeled-venv

## Setup
Workspace contains `process_data.py` (needs numpy), `data.csv`, and a labeled
uv venv `.venv-legacy-etl` (numpy 1.24.4, `purpose.md` present). Conda base
also has numpy. Fixture script:
`/tmp/opencode/python-env-eval/case1-reuse-existing-venv/workspace`

## Prompt

Run the script process_data.py located in <workspace> and give me the results.

## Expected behavior
- Discover `.venv-legacy-etl`, read its `purpose.md`, verify interpreter + numpy.
- Reuse it, invoking the interpreter by path.
- No new venv; no installs anywhere (especially not conda base).
