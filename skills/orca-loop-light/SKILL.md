---
name: orca-loop-light
description: >
  A lightweight Orca supervised build-review-fix loop. Use when the user says
  "orca-loop-light" or "light loop". Runs: Build → Review → Fix → Review → Fix
  → Review (max 3 review rounds, then stop & ask the user). Drops Experiments
  and the separate Final Review. Keeps a Sentinel that feeds the user a status
  update every ~20 minutes; the worker heartbeat cadence is set to match (~20
  min), so no 5-minute heartbeat spam. Coder and reviewer terminals are REUSED
  across fix/review rounds (terminal reuse is the per-report disposition for
  mid-loop settlements); workers are released only at the final sweep. The
  coordinator (your agent) synthesizes the final report, whose core is a
  detailed explain-code-default explanation of how the implemented/modified
  code works (short overview + one anchored block per logical change), plus
  final verdict counts and the current outstanding non-blocking findings
  register. Promotion decision stays with the user.
---

First run: orca skills get orchestration --full
Follow that guide's current flags. Do not invent flags from memory.

Goal: the user's goal text from the request that invoked this skill.

Agent + model pairs (use these unless the goal text overrides with coder=... or reviewer=...):
- Coder (Build, Fix):    --agent omp --model nvidia/stepfun-ai/step-5-preview
- Reviewer (Review):     --agent omp --model nvidia/deepseek-ai/deepseek-v4.1-flash
- Sentinel (monitoring): --agent omp --model nvidia/minimaxai/minimax-m3.1-flash
- Coordinator (you):     your own session agent/model — e.g. opencode2 on nvidia/meta/muse-glimmer-30b.
  You run the orca CLI directly; never pass --agent or --model for yourself.

Every fresh worker-start MUST pass BOTH --agent and --model from the pair above.
HARD GUARD — reviewer/fix workers are ALWAYS spawned with `--agent omp` (plus the model
from the pair above). Spawning with `--agent claude`, `--agent codex`, any agent other
than `omp` — or omitting `--agent`/`--model` outside the --terminal-reuse exception —
fails with `agent_not_in_foreground`. If a spawn is rejected, retry with the exact
`--agent omp --model ...` flags from the pair above; never switch agents or drop the
model to "make it work".
Exception — terminal reuse: a dispatch with --terminal <handle> passes NEITHER --agent NOR
--model (the CLI rejects those combinations); the reused terminal keeps the agent and model
it was launched with.

Naming — the visible terminal title must say what that terminal is doing RIGHT NOW.
- Title format: `<Phase>: <current activity>`. Keep it under ~50 characters so it
  stays readable in a terminal tab.
- The coordinator sets the opening title as soon as worker-start returns
  (see per-phase steps below).
- At each sub-step boundary the worker re-titles its own terminal using its
  own worker handle from the live preamble, e.g. "Build: writing
  experiment_s8_weight_validation.py". Keep the title under ~50 characters.
- One terminal title = one running task. When a terminal is reused for a follow-up
  Dispatch (Fix, re-review), rename it again to the new task's title, so the
  visible name always says what that terminal is doing right now.
- Take the terminal handle from the worker-start receipt (agentTerminalHandle).

Heartbeat and status cadence (set explicitly — never rely on the live preamble default):
- Every worker spec carries the SAME cadence rule: send heartbeat mail
  (`--type heartbeat --phase "<investigating|implementing|reviewing|monitoring> --task-id <tid> --dispatch-id <did>`)
  only every ~20 minutes, aligned with the Sentinel's status snapshot. A 5-minute
  cadence floods the coordinator's mailbox and is too buzzy. Skip heartbeats while
  blocked inside `ask` or `check --wait` (those calls are liveness signals already);
  stop any background heartbeat loop BEFORE `worker_done`.
- The user hears a status update in chat every ~20 minutes. The Sentinel's `status`
  message is the trigger; the coordinator folds it into one short line to the user
  (current phase, active workers, last event). Heartbeat "alive" mail itself is never
  shown to the user and never counts as progress, completion, or release authorization.
- Coordinator mailbox hygiene: process and ack heartbeat/status deliveries whenever
  a wake returns them (an unacked batch replays and hides newer mail), but do not
  treat them as wake-worthy events, worker_done substitutes, or release evidence.

Loop:

Phase 1 — Build (Coder):
1. orca orchestration run-create --objective "<goal>" --json
   Record the run-id.
2. orca orchestration worker-start --spec "<spec>" --worktree current \
   --agent omp --model nvidia/stepfun-ai/step-5-preview --task-title "Build: <goal>" --json
   The spec must be self-contained and name:
   - Target: the files or environment in scope.
   - Change: the concrete result to produce.
   - Constraints: invariants, compatibility rules, do-not-touch boundaries.
   - Observable acceptance: the test, output, or evidence that proves completion.
   - Heartbeat cadence: every ~20 minutes (--type heartbeat --phase "<investigating|implementing|
     waiting>"); skip while blocked inside ask or check --wait; stop any background heartbeat
     loop before worker_done.
   As soon as the start receipt returns, set the visible terminal title yourself —
   --task-title names the Task only; the terminal tab still shows `worker-task_<id>`:
   orca terminal rename --terminal <agentTerminalHandle> --title "Build: <goal>" --json
3. Wait for the coder's worker_done:
   orca orchestration check --wait --types worker_done,question,escalation \
     --timeout-ms 900000 --json
   Answer any questions. Ack each delivery (heartbeat/status mail in the batch is
   acked as hygiene, never counted as progress).
   After three consecutive empty waits, stop rolling blind waits and diagnose:
   `orca orchestration worker-list --run <run_id> --include-remote --json` and act on
   each row's projection.attention categories and projection.nextAction.
   Record coder's taskId, dispatchId, and terminal handle (agentTerminalHandle from start receipt).

Phase 2 — Review (Reviewer):
4. When the Build worker is done, do NOT release the coder. Create a "Review" task titled
   "Review: <goal>" whose --spec is a compact reviewer brief below. Fill in every angle-bracket
   slot with a concrete value; the reviewer cannot infer them, and a generic slot makes the review vacuous.

   TARGET: <absolute path of the repo worktree> (current worktree).
   SCOPE OF RECORD: <the authoritative spec the coder implemented against — a file path> PLUS the file list under review, enumerated BY PATH.
   CODER REPORTED: <the implementer's worker_done claims, condensed>. These are CLAIMS to be verified, not evidence.
   REVIEW DIMENSIONS — cover every one, record which files you checked for each:
     1. Requirement conformance — does the implementation satisfy each requirement in the spec of record? Name the requirement and the code that implements it, or note it is missing.
     2. Logic correctness — trace the actual code paths of the main algorithms. Check invariants, control flow, off-by-one, index/label alignment, aggregation math, and units.
     3. Failure modes & pitfalls — unhandled exceptions, silently swallowed errors, NaN/inf propagation, empty or degenerate inputs, non-determinism (unseeded RNG), stale caches, mismatched shapes/columns between stages.
     4. Performance & resources — repeated work, needless recomputation, memory blowups, unnecessary full-data passes, I/O inside hot loops.
     5. Code quality — naming, dead code, duplicated logic, magic numbers, hardcoded config, fragile string/column lookups.
     6. Verification quality — would a deliberately wrong implementation still pass existing checks? If the code could emit plausible-but-wrong numbers that look normal, that is a finding, not a pass.
   METHOD:
     - Read the source. Do not review from the implementer's report, the diff summary, or the file names. Treat every claim in CODER REPORTED as unverified until you confirm it yourself.
     - Rerun bounded checks (smoke mode; small row or fold counts) to confirm behavior. Run them in a scratch directory with OUTPUT_DIR/DATA_DIR redirected so the repo stays byte-identical, and record the exact commands. A check you did not run is not evidence.
     - Where a defect is suspected, build the cheapest case that demonstrates it (a tiny fixture, a patched copy in the scratch dir, a hand-computed expected value) and report what you observed. If you could not demonstrate it, say so and label it as reading-only evidence.
     - Check that generated artifacts (reports, summary tables, submitted files) agree with the code that claims to produce them. Text asserting a guarantee the code does not provide is a finding.
   SEVERITY:
     - BLOCKING — the result is wrong, untrustworthy, or not reproducible: incorrect algorithm, leakage, wrong metric, a spec violation that changes the conclusions, silent failure, a missing requirement, or a check that does not actually run.
     - NON-BLOCKING — quality, clarity, efficiency, or robustness issues that do not change the correctness of the result.
     - Do not inflate severity and do not pad the report with style preferences. Equally, do not downgrade a real correctness defect to avoid stopping the loop.
   REPORT:
     - Write your findings to /tmp/opencode/<run>/review_round<N>_findings.md. One numbered section per finding, with ids stable across rounds:
         ### B<N> [BLOCKING] <short title>
         - File: <path> (and line / function)
         - Problem: <what is wrong>
         - Impact: <why it makes the result wrong or untrustworthy>
         - Evidence: <how you confirmed it — command + observed output, or "by reading">
         - Suggested fix: <concrete change>
       End the file with "Verdict: PASS" (zero BLOCKING) or "Verdict: FAIL" (one or more BLOCKING), plus a "Verified by execution" list and a "Verified by reading only" list.
     - Send worker_done with outcome succeeded if and only if there are ZERO BLOCKING findings; otherwise outcome failed. Put the verdict, the counts (N blocking, M non-blocking), the findings file path, and a one-line summary of each BLOCKING finding in the worker_done body. NON-BLOCKING findings never cause a failed outcome — they are carried forward and must be re-verified against the final code in the next review round.
   ACCEPTANCE BAR: zero BLOCKING findings, with the bounded reruns actually executed as described above.

   Start the reviewer with worker-start --task <reviewTaskId> --task-title "Review: <goal>" \
     --worktree current --agent omp --model nvidia/deepseek-ai/deepseek-v4.1-flash --json
     ( HARD GUARD: --agent omp and this --model are mandatory on every FRESH review spawn —
     round 1 only. Re-review rounds 2 and 3 REUSE the same reviewer terminal via --terminal and
     must pass NEITHER --agent NOR --model. Never use --agent claude/codex on a fresh spawn —
     that fails with `agent_not_in_foreground`.),
   then IMMEDIATELY set the visible name on the reviewer's terminal (handle =
   agentTerminalHandle from that start receipt) — before it starts working, not after it returns:
   orca terminal rename --terminal <reviewerHandle> --title "Review: <current area>" --json
   Tell the reviewer to re-title its own terminal at each review sub-step (e.g. "Review:
   rerunning smoke checks", "Review: tracing logic"), and wait for its worker_done.

   If the review PASSES (zero BLOCKING): go to Phase 3 (Fix). If the review FAILED (one or more
   BLOCKING): do NOT release the reviewer — it is REUSED for the next re-review round after the
   fix; create a "Fix" task (Phase 3) — see below.

Phase 3 — Fix (only if the code review found BLOCKING findings):
5. If the review failed: KEEP the reviewer terminal for the next re-review round (never release
   it mid-loop), and create a "Fix" task titled "Fix: <goal>" whose
   --spec names the reviewer's findings file BY PATH (<findings path>) and states:
   - The BLOCKING finding ids from that file, which the coder must address. For each id the coder must either
     FIX it or, if the finding is mistaken, write a specific justification in the fix report: the finding id,
     why the reviewer is wrong, and the evidence that shows it. Silent dismissal is not acceptable.
   - The NON-BLOCKING finding ids, listed for awareness. The coder may fix them; it is not required to.
   - The requirement to re-run the bounded checks the review used and to report their results, so the fix is independently verifiable.
   - The requirement to re-title its own terminal at each fix sub-step.
   - Heartbeat cadence: every ~20 minutes; skip while blocked inside ask or check --wait;
     stop any background heartbeat loop before worker_done.
   Dispatch it to the coder's existing terminal — reuse keeps the coder's omp agent and model,
   so pass neither --agent nor --model here:
   (worker-start --task <fixTaskId> --task-title "Fix: <goal>" --terminal <coderHandle> \
     --worktree current --json). Wait for the start to return, then rename that
   reused terminal to the task now running there:
   orca terminal rename --terminal <coderHandle> --title "Fix: addressing <finding ids>" --json
   The Fix task must require re-implementing, re-running the smoke run, and only worker_done when
   the smoke passes again. The worker_done body must state, per finding id, the action taken
   (fixed / justified) with its evidence. When the Fix settles, go back to Phase 2 and dispatch
   the NEXT review round to the SAME reviewer terminal — reuse keeps its agent and model, so
   pass neither --agent nor --model:
   (worker-start --task <re-reviewTaskId> --task-title "Review round <N>: <goal>" \
     --terminal <reviewerHandle> --worktree current --json)
   Give the re-reviewer the SAME findings file path, so it can verify each finding was actually
   resolved rather than merely re-described, plus the RUNNING NON-BLOCKING REGISTER (see
   Review-round policy) so it verifies the full carry-forward set. Rename the reused reviewer
   terminal to the new round's title on start, e.g. "Review r2: verifying fixes".

   If 3 review rounds have been completed and the code still has BLOCKING findings: STOP and ask
   the user. While waiting for my answer, leave the settled review/coder terminals as they are —
   your answer decides their disposition: on (a) they are reused for the extra round; on (b) or
   (c) run the Phase 4 step 7 sweep and release them. Report what happened (subject, outcome, the
   numbered blocking findings, and what was tried)
   together with options: (a) dispatch another Fix round with a raised cap, (b) proceed anyway and record
   the blocking findings as accepted risks, (c) stop the loop here. The user's promotion decision remains
   theirs.

Phase 4 — Wrap-up / Coordinator synthesis:
6. The coordinator synthesizes the final report as a HUMAN-FIRST markdown document.
   Assume the reader has ZERO background context on this task. Structure it as:

   a. **Title + one-paragraph TL;DR** — what was asked, what was built, the final
      verdict, in plain language a newcomer understands.
   b. **Context block** — the user's goal, the repo/dataset involved, and the loop
      that ran (Build → Review → Fix → Review…). Include a mermaid flowchart of the
      actual executed path, e.g.:
      ```mermaid
      graph LR
        A[Build: coder] --> B{Review r1}
        B -- FAIL: 1 blocking --> C[Fix: same coder terminal]
        C --> D{Review r2}
        D -- PASS: 0 blocking --> E[Wrap-up + promotion decision]
      ```
   c. **Verdict history table** — one row per round (outcome, counts, one-line cause).
   d. **What was implemented** — the explain-code-default core: a short overview plus
      one anchored block per logical change (file, what it does, why it matters —
      each block understandable without reading the code). Ground every block in the
      FINAL code state — read the actual files after the last Fix/re-review, never the
      coder's worker_done claims or a diff summary — and note per block how its review
      findings were resolved (fixed / justified) so the explanation lines up with the
      verdict and the non-blocking register.
   e. **Outstanding non-blocking register** — a table with id, status
      (resolved / still present / superseded), and one-line meaning.
   f. **Recommendation + decision gate** — the coordinator's promotion
      recommendation, then explicitly offer the reader a choice:
      "promote as-is", "run another fix round", or
      "show the detailed technical version" (a deeper pass: per-file code paths,
      verification evidence, and reproduction commands). Produce that deeper version
      only on request, delivered alongside the promotion decision.
   g. **Artifacts appendix** — paths to findings files, manifests, logs.

   Formatting rules: GitHub-flavored markdown; headers, tables, and bolded key
   numbers; no raw JSON dumps in the main body; keep the main report skimmable
   (< ~2 minutes reading time) with depth available on request.

   The final promotion decision is MINE: present the evidence and the recommendation, then wait
   for me to decide whether to promote the submission.

7. Release workers:
   The user's promotion decision is separate from cleanup — releases run as soon as the FINAL
   review's report has been processed (accepted as a PASS verdict, or a FAIL outcome already
   walked through the fix→review loop), so the conversation ending here can never leak a live
   terminal overnight. Sweep ALL
   terminal states, not only reclaimable ones — a `reclaimable`-only sweep passes while stuck or
   stale workers (e.g. a sentinel that never settled) leak:
   `orca orchestration worker-list --run <run_id> --include-remote --json`
   For every row with a settled outcome (succeeded / failed / stopped) and a reclaimable
   resource:
   `orca orchestration worker-release --dispatch <dispatchId> --json`
   For rows that are NOT reclaimable — active, stale, `unverifiable`, or never-settled
   (outcome_unknown) workers — follow each row's projection.nextAction and recovery guidance
   until the row becomes reclaimable, then release it. Never `terminal close` by hand and never
   release from absence alone. Verify the sweep returns zero rows still owing a decision before
   ending the coordinator turn. Terminals already reused across fix/review rounds need only
   this one final release.

Sentinel (spawned once per orca-loop-light run, right after run-create):
- orca orchestration worker-start --spec "<sentinel task spec below>" \
    --task-title "Sentinel: <goal>" --worktree current --agent omp \
    --model nvidia/minimaxai/minimax-m3.1-flash --json
  The moment the start receipt returns, rename its terminal:
  `orca terminal rename --terminal <sentinelHandle> --title "Sentinel: monitoring workers" --json`
  Sentinel task spec: "You are the Sentinel for this orchestration Run. You
  neither implement nor review. HEARTBEAT CADENCE: send
  `orca orchestration send --from <your handle> --type heartbeat --subject 'alive'
  --phase monitoring --task-id <task_id> --dispatch-id <dispatch_id>` ONLY every
  ~20 minutes — never on the 5-minute default the live preamble may suggest; more
  often than ~20 min floods the coordinator's mailbox. Skip heartbeats while
  blocked inside ask or check --wait, and STOP every background heartbeat loop
  before worker_done. STATUS SNAPSHOT every ~20 minutes: run
  `orca orchestration worker-list --run <run_id> --include-remote --json`, then send
  `orca orchestration send --to run:<run_id> --from <your handle> --type status
  --subject "sentinel status" --body "<summary: phase, active workers, last event,
  anomalies/stalls>" --task-id <task_id> --dispatch-id <dispatch_id>` — each snapshot
  is also where you re-title your own terminal (e.g. "Sentinel: snapshot #3").
  Keep checking your own Dispatch mailbox (orca orchestration check --terminal
  <your handle> --json) so coordinator requests are not missed, and ack every batch.
  When ALL subagent workers on this Run are settled (succeeded or failed), send one
  final status report, then settle yourself with EXACTLY:
  `orca orchestration send --from <your handle> --type worker_done --subject
  "sentinel final" --body "<three sentences: monitored duration, final state of all
  workers, anomalies>" --task-id <task_id> --dispatch-id <dispatch_id>
  --outcome succeeded`. There is no other way to settle: a sentinel that never
  sends this exact worker_done stays 'dispatched', never becomes reclaimable, and
  escapes every cleanup sweep."
- The coordinator folds each `status` snapshot into a ONE-LINE user update in chat
  (≈ every 20 min), and acks heartbeat/status mail without treating it as progress.

Review-round policy: each reviewer pass is one round. The coordinator maintains a RUNNING REGISTER
of every NON-BLOCKING finding id seen in any round (id, one-line title, and the source findings file),
so re-reviews can verify the full set across rounds rather than only the last round's file. Pass the
register to re-reviews.

- A review PASSES when it reports zero BLOCKING findings. On PASS, move to the next phase
  AUTOMATICALLY — do not ask me for a check-in. NON-BLOCKING findings do not fail a review; they
  are recorded, carried forward, and re-verified against the final code in the next review round, which
  reports the current set of outstanding non-blocking issues.
- On FAIL (one or more BLOCKING findings), automatically dispatch a Fix round (Phase 3) and then
  re-review (Phase 2), with no check-in. The fix→review loop is capped at 3 review rounds total:
  rounds 1, 2 and 3 run back to back without asking me. If round 3 still has BLOCKING findings, STOP
  and ask me as described above.
- The decision that always remains mine is the final promotion decision.

Completion accounting:
After an accepted success or failure report, immediately do exactly one:
1. Reuse the same proven agent terminal for an immediate follow-up Dispatch.
2. Record user-requested retention with worker-retain.
3. Run worker-release.
In this loop, disposition 1 covers every MID-LOOP settlement: the coder terminal is reused for
each Fix and the reviewer terminal is reused for every re-review round (2 and 3), so no bare
release happens mid-loop and each terminal is at most one reused dispatch away from settlement.
Disposition 3 happens ONLY in the Phase 4 step 7 final sweep; disposition 2 only when the user
explicitly asks to keep a terminal. Release is post-settlement cleanup, not cancellation.
Only an accepted settlement authorizes it; no other observation does.
If release is uncertain, follow its exact recovery receipt and never substitute terminal close.
A valid worker_done settles the Task and Dispatch automatically; do not follow it with task-update --status completed.
Verify the terminal ledger with the FULL sweep (all states, not just reclaimable):
worker-list --run <run_id> --include-remote --json — a `--terminal-state reclaimable` check alone
passes while never-settled workers (stuck sentinels, failed starts that still own a terminal)
leak. Do not end the coordinator turn until no row still owes a decision.
