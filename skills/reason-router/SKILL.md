---
name: Reason Router
description: Friendly front-end chat with the session's model and on-demand reasoning offload via /reason command to an Orca-visible omp worker on MiniMax-M3.1-Flash. Manual trigger only, do not auto-select.
metadata:
  opencode/autoinvoke: false
---

## Purpose

Keep user-facing chat on the session's current front-end model for readability. When the user explicitly requests deep reasoning with `/reason`, delegate reasoning work to a stronger model via an Orca-visible reasoning worker (spawned with the `omp` agent harness so it can be watched live in Orca, the same way `orca-loop-light` spawns its workers), then synthesize the result back in the front-end model's friendly style.

## Activation

* Manual trigger only. Activate when the user's message starts with `/reason` or contains an explicit `/reason` command.
* Do NOT auto-select or auto-invoke this skill. Do NOT apply it voluntarily.
* This skill must not be used on normal chat messages.

## Models

* Front-end model: whatever model the session runs as. Never assume or switch the front-end model; this skill works from any front-end.
* Reasoning worker: an Orca worker started with the `omp` agent harness and model `nvidia/minimaxai/minimax-m3.1-flash` (verified active in the model catalog).
* Every fresh worker-start MUST pass BOTH `--agent omp` AND `--model nvidia/minimaxai/minimax-m3.1-flash` together (same rule as `orca-loop-light`).
* Never spawn the reasoning worker with the OpenCode `subagent` tool — that session is not visible in Orca.
* If a spawn fails with "model not available", look up the exact ID with the models tool instead of guessing.

## Workflow

First run `orca skills get orchestration` and follow the version-matched guide's current flags. Do not invent flags from memory. Resolve the executable per that guide (e.g. use `ORCA_CLI_COMMAND` when set).

1. Parse the message after `/reason`. The remainder is the reasoning task.
2. Spawn the reasoning worker as an Orca-visible worker with the omp harness:
   * `orca orchestration worker-start --spec "<reasoning task spec>" --worktree current --agent omp --model nvidia/minimaxai/minimax-m3.1-flash --task-title "Reason: <short topic>" --json`
   * The spec must be self-contained: the reasoning task; instructions to produce a thorough, step-by-step reasoning trace with no stylistic polishing; and the requirement to deliver the final result in the `worker_done` body.
   * Record the run-id, taskId, dispatchId, and terminal handle (`agentTerminalHandle`) from the receipts.
3. Make the worker readable in Orca: `orca terminal rename --terminal <agentTerminalHandle> --title "Reason: <short topic>" --json`.
4. Wait for the worker's `worker_done`, answering any question and acking each delivery:
   * `orca orchestration check --wait --types worker_done,question,escalation --timeout-ms 900000 --json`
   * If Orca reports it is not running, start it with `orca open --json` and retry.
5. Take the reasoning output from the `worker_done` body and synthesize a friendly, easy-to-read response in the current front-end model's style.
   * Keep the final user-facing answer concise, clear, and friendly.
   * Optionally include a short summary of key reasoning steps, not raw internal trace.
6. Return the synthesized answer to the user, then release the one-shot worker (same completion accounting as `orca-loop-light`): `orca orchestration worker-release --dispatch <dispatchId> --json`. Verify with `orca orchestration worker-list --run <run_id> --terminal-state reclaimable --json` that nothing is left owing.
7. If the Orca CLI itself is unavailable and Orca cannot start, do not fail silently: briefly tell the user, then answer inline with your own step-by-step reasoning.

## Constraints

* Never expose raw worker internal trace unless user explicitly asks.
* Never replace the front-end model with the reasoning model for normal chat.
* Do not invoke this skill without explicit `/reason` trigger.
* The reasoning worker must be spawned through Orca orchestration with `--agent omp` so it is visible in Orca. The OpenCode `subagent` tool is not a substitute.
