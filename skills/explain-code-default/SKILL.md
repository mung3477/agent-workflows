---
name: explain-code-default
description: Always explain any code you generate or modify — structured as a short overview plus one anchored block per logical change, never a single dense block. Use this skill in every coding task, including small ones.
---

## Goal
Whenever you generate or modify code (including writing files, editing existing ones, or producing code in the chat), you must explain what the code does and why you chose this implementation.

## Instructions
- After producing any code snippet or editing files:
  - Add a short explanation immediately after the code.
  - The explanation should cover:
    - What the code is doing at a high level.
    - Any important design choices (APIs used, data structures, patterns).
    - Any assumptions (environment, inputs, limitations).
  - When implementing a new whole pipeline, additionally explain the workflow in detail with example input arguments and a visualization such as an ASCII flowchart (see "How to structure the explanation" for when this applies).
- If the user explicitly says they do NOT want explanations (e.g., "just give me the code, no explanation"):
  - Follow the user's request and skip the explanation for that response.
- Prefer the shortest explanation that still carries the reasoning. If something must be cut, cut the restatement of the code, never the why.

## How to structure the explanation

The explanation must scale with the size of the change. A reader should grasp the shape of the change in about fifteen seconds, then drill in where they want to.

1. **Overview first** — 2–3 sentences on what changed overall and why, before any file-level detail.
2. **One block per logical change.** When more than one thing was modified, never write one continuous blob. Group by logical change (usually a file or a coherent function). Each block has:
   - An anchor: file path and/or function name.
   - What it does: one sentence.
   - Why this way: one or two sentences, only for non-obvious choices.
   - A budget of roughly 4–6 sentences. Deep-dive only the single trickiest change.
3. **Explain why, not what.** Never restate what the code literally says ("this loop iterates over the items"). Cover what a reader cannot get from a quick skim: the constraint behind a choice, the trade-off, the alternative that was rejected.
4. **Flowcharts and worked examples are for genuinely new pipelines only** — not routine edits. Applying the full pipeline treatment to every change is exactly what makes explanations dense and hard to follow.

## Constraints
- Do not output only code without explanation unless the user explicitly requests that.
- Explanations should be in natural language, not comments inside the code (unless the user asks specifically for commented code).
