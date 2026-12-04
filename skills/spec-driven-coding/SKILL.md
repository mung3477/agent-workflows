---
name: spec-driven-coding
description: Use before coding tasks that create a new project or app, add a feature spanning multiple files, or need durable, reviewable requirements. Writes a task specification first (objective, inputs, behavior, validation, deliverables, and acceptance criteria), then implements against it and verifies each acceptance criterion before reporting completion. Not for small fixes, one-file edits, or quick scripts — for those, present a short plan instead of a spec file.
---

# Spec-Driven Coding

Follow this workflow for every coding task. Do not write implementation code until the specification exists and has been checked against the user's request.

## Step 1: Clarify the request

- Restate the goal in one or two sentences.
- List any ambiguous points. Ask the user only when an answer would change the design. Otherwise, state the assumption and continue.

## Step 2: Write the specification

Create `SPEC.md` (or the file name the user specifies) in the project root with these sections, in this order. Omit a section only if it truly does not apply, and say so.

1. **Objective**: what is being built and why, in plain language.
2. **Scope**: what is included, and what is explicitly out of scope.
3. **Inputs**: data formats, schemas, required and optional fields, example records, and how invalid input is handled.
4. **Behavior**: the user-visible or system-visible behavior, step by step, including state transitions and edge cases.
5. **Data model and persistence**: stored entities, stable identifiers, uniqueness rules, and what survives restarts or refreshes.
6. **Interfaces**: UI layout or API endpoints and their request and response shapes.
7. **Validation and error handling**: each error case and the expected user-facing message or status.
8. **Constraints**: platforms, dependencies allowed or forbidden, performance limits, and architecture simplicity rules.
9. **Deliverables**: source code, README, example data, tests, and configuration instructions.
10. **Acceptance criteria**: a checklist of observable, testable statements. This section is mandatory and always last.

### Rules for writing the spec

- Each requirement must be testable. Replace vague words such as "fast," "clean," or "robust" with a measurable or observable condition.
- Use stable identifiers (for example, sample IDs) instead of array positions or timestamps.
- Every acceptance criterion must map to at least one requirement in an earlier section.
- Keep the spec as short as the task allows. Do not add features that the user did not ask for.

## Step 3: Review the spec against the request

Before coding, check:

- Every explicit request from the user appears in the spec.
- No requirement contradicts another requirement.
- Every acceptance criterion can be verified by running the code, a test, or a direct inspection.

Show the user a short summary of the spec and any assumptions. Proceed when the user confirms, or immediately if the user has asked you to work autonomously.

## Step 4: Implement against the spec

- Implement the simplest architecture that satisfies the spec.
- Keep the code traceable to spec sections. Name tests after the requirement they verify.
- If the spec must change during implementation, update `SPEC.md` first and state the change to the user.

## Step 5: Verify the acceptance criteria

Work through the checklist in the spec's acceptance criteria section, one item at a time.

For each item, record:

| Criterion | Method (test, command, or manual check) | Result (pass, fail, or not verified) | Evidence |
|---|---|---|---|

Rules:

- Run the test suite and the application. Do not mark a criterion as passed from reading the code alone unless the criterion is a pure code-structure requirement.
- If a criterion fails, fix the code and re-run the check. Do not weaken the criterion to make it pass.
- If a criterion cannot be verified, mark it "not verified" and explain why.

## Step 6: Report completion

Report in this order:

1. The acceptance criteria table from Step 5.
2. Any criterion marked "not verified," with the reason.
3. How to run the application and the tests, in two or three lines or a link to the README.
4. Any assumptions or spec changes made during the work.

Do not declare the task complete while any acceptance criterion is failing or unverified, unless the user explicitly accepts the gap.
