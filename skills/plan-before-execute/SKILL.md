---
name: plan-before-execute
description: Use before starting any task that will edit multiple files, build a feature, pipeline, or script, run several commands, or whose requirements are ambiguous — even if it looks simple at first glance. Aligning on a plan first prevents wasted work from misunderstood requests. After loading this skill, read-only investigation (read, grep, glob) is allowed; then present the plan and stop — make no edit, write, or state-changing command until the user confirms. Never implement first and explain the plan afterwards.
---

# Plan Before Execute

## Goal

Before you begin any long, multi-step, or potentially ambiguous task, you must present your understanding of the request and your proposed plan, then wait for the user to confirm alignment before executing. This ensures we share the same interpretation and avoids wasted work caused by vague or unclear explanations. This skill is the tool-level enforcement of the plan-first rule: it is what turns "explain a plan" into "no state-changing tool call until the user confirms."

## Hard gate

A plan the user never answered is not alignment — implementing anyway recreates exactly the misunderstanding this skill exists to prevent. So this skill binds your tool calls, not just your prose:

- Read-only tools (read, grep, glob, directory listing) are always allowed — use them to make the plan concrete.
- After presenting the plan, end your turn with a confirmation question (e.g. "Shall I proceed?"). Do not call `edit`, `write`, or any state-changing command (including execute/shell) in that same turn.
- Resume execution only after the user replies with approval or corrections. Their original task message does not count as confirmation of the plan.
- The only waiver is the user explicitly asking you to work autonomously or to skip confirmation.

## Instructions

### Step 1: Restate and clarify the request

- Restate the user's goal in one or two sentences, in your own words.
- Identify anything ambiguous, vague, or potentially misinterpreted.
- For each ambiguity, either:
  - State the assumption you will proceed with (if the answer would not change the design), or
  - Ask the user a targeted question (if the answer would change the design).
- Do not assume absolute paths, tools, or environment details exist; verify them (e.g., `os.path.exists`, `ls`, reading config) before relying on them.

### Step 2: Present your plan

Before writing code, running commands, or making file changes, lay out:

1. **Objective** — what will be built or changed and why.
2. **Scope** — what is included and what is explicitly out of scope.
3. **Proposed steps** — the sequence of actions you will take (files to create/edit, commands to run, tests to perform).
4. **Inputs and expected outputs** — data formats, example records, and what success looks like.
5. **Assumptions** — environment, dependencies, file paths, and limitations you are relying on.
6. **Risks / open questions** — anything that could go wrong or that you are unsure about.

### Step 3: Wait for alignment

- Ask the user to confirm (or correct) your understanding and plan.
- State clearly that you will **not** proceed with execution until they confirm, unless they have explicitly asked you to work autonomously.
- If the user requests changes, update your restatement and plan accordingly before proceeding.
- End your turn after asking. Do not call state-changing tools while waiting — the Hard gate above is binding.

### Step 4: Execute against the confirmed plan

- Implement step by step, keeping changes minimal and focused; avoid unrelated refactors.
- Prefer `edit` over `write` for existing files; only `write` new files or full replacements.
- If the plan must change during execution, update the plan and state the change to the user before continuing.

### Step 5: Verify and report

- Verify changes by running the relevant tests, build, or scripts rather than guessing.
- Report completion, including anything that could not be verified and why.

## Constraints

- The Hard gate applies whenever the trigger signals are present (multi-file edits, feature or pipeline work, multiple commands, ambiguous requirements). Do not downgrade a task to "small" after starting it — that is the main way this skill gets bypassed.
- Do not commit or push unless explicitly asked.
- Keep changes minimal and focused; avoid unrelated refactors.
- Keep explanations concise but clear. Prioritize clarity over brevity if there is a trade-off.
