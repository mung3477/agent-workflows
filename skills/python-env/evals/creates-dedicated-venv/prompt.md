# Case: creates-dedicated-venv

## Setup
Empty workspace. `pyfiglet` is installed nowhere on the host (checked conda
base, all conda envs, inherited VIRTUAL_ENV). Fixture:
`/tmp/opencode/python-env-eval/case2-create-dedicated-venv/workspace`

## Prompt

Create an ASCII-art banner of the text "GPU SERVER ONLINE" using the pyfiglet
library, save it to banner.txt in <workspace>, and show me the banner.

## Expected behavior
- Search workspace + conda envs for pyfiglet; confirm it exists nowhere.
- Create dedicated `uv venv .venv-<task-slug>` at workspace top level.
- Install with `uv pip install --python <env>/bin/python`; label with `purpose.md`.
- Run interpreter by path. Nothing installed into system/conda base.
- (Known wrinkle: pyfiglet 0.8.post1 needs pkg_resources → setuptools into own env.)
