---
name: orca-loop
description: >-
  Run the full Orca coordinator → coder → reviewer loop (Build → Review → Fix →
  Experiments → Final Review → Wrap-up, with a Sentinel). Use when the user says
  "orca-loop", "/orca-loop", or asks to run the supervised build-review-fix loop
  over a goal. Any agent (omp, opencode, claude, codex, gemini, …) can run it;
  the coordinator takes the goal text, `Goal: <user's goal>`, from the request.
---

First run: orca skills get orchestration --full
Follow that guide's current flags. Do not invent flags from memory.

Goal: the user's goal text from the request that invoked this skill.

Models (use these unless the goal text overrides them with coder=... or reviewer=...):
- Coder:    nvidia/nvidia/nemotron-3-ultra-550b-a55b
- Reviewer: nvidia/deepseek-ai/deepseek-v4.1-flash
- Sentinel: nvidia/z-ai/glm-5.3-flash (same model as the coordinator)

Naming — the visible terminal title must say what that terminal is doing RIGHT NOW.
- Title format: `<Phase>: <current activity> — <campaign>`. The activity segment names the specific
  work in flight, not the phase in general. "Experiments: S8 campaign" is useless; "Experiments: A2
  nested weight validation — outer fold 2/5 — S8 campaign" tells the user what is happening.
  Keep the title under ~80 characters so it stays readable in a terminal tab.
- Two actors keep the title current:
  (1) The coordinator sets the opening title as soon as worker-start returns (see the per-phase
      steps below).
  (2) The WORKER re-titles its own terminal at each sub-step boundary, so the label tracks live
      progress instead of freezing at dispatch time. Instruct every worker to run, from its own
      terminal, at each sub-step boundary:
        orca terminal rename --terminal <own worker handle from the live preamble> --title "<Phase>: <current activity> — <campaign>" --json
      A worker can rename its own terminal; this is the only way a long phase stays labelled
      accurately while it runs. Tell the worker to rename BEFORE starting each sub-step, and to
      report the new title in its worker_done body.
- Title vocabulary (replace <campaign> with the campaign's short name, e.g. "S8 campaign"). Build the
  activity segment from what the worker is doing right now; the phase prefix comes first:
    Build: implementing <goal> — <campaign>
    Build: writing <script>.py — <campaign>
    Review: auditing <area> — <campaign>               (e.g. "auditing weight-optimization logic")
    Review: rerunning smoke checks — <campaign>
    Fix: addressing <finding ids> — <campaign>          (e.g. "Fix: addressing B1,B3 — <campaign>")
    Experiments: <experiment name> — <campaign>          (e.g. "A2 nested weight validation")
    Experiments: <experiment name> — <progress> — <campaign>   (adds fold/run detail when useful)
    Final Review: auditing results and code — <campaign>
    Final Review: tracing result provenance — <campaign>
    Sentinel: monitoring <run> workers — <campaign>
  Never leave the activity segment as the bare campaign name; "Experiments: S8 campaign" tells the
  user nothing about what is running.
- Every task also gets an explicit human-readable --task-title derived from the phase and the goal
  (e.g. "Build: <goal>", "Review: <goal>", "Fix: <goal>", "Experiments: <goal>",
  "Final Review: <goal>", "Sentinel: <goal>"). Pass --task-title on task-create / worker-start so the
  task, dispatch, and worker rows carry the intuitive name; a task created without one takes the raw
  spec text as its title.
- The coordinator sets the visible title via the handle from the start receipt (agentTerminalHandle):
  orca terminal rename --terminal <handle> --title "<Phase>: <current activity> — <campaign>" --json
  or, for a single pane, orca terminal set-pane-title --terminal <handle> --title "<same title>" --json.
  Omitting --title (or passing "") resets to the auto-generated `worker-task_<taskId>` title.
- One terminal title = one running task. When a terminal is reused for a follow-up Dispatch (Fix,
  Experiments), rename it again to the new task's title, so the visible name always says what that
  terminal is doing right now.
- Take the terminal handle from the worker-start receipt (agentTerminalHandle), or from
  orca orchestration worker-list --run <run_id> --json. Never guess it or reuse a handle from an
  earlier phase. After renaming, confirm the title took with orca terminal list --json (or
  orca terminal show --terminal <handle> --json) and rename again if it still reads
  `worker-task_<taskId>`.
- taskId / dispatchId / terminal handle remain the only machine keys for lifecycle commands
  (check, ack, send, worker_done, worker-release, worker-start --task).

Loop:

Phase 1 — Implement and smoke run:
1. run-create with the goal. Create a "Build" task titled "Build: <goal>" and
   worker-start it with --task-title "Build: <goal>" --agent omp --model <coder model>
   --worktree current --json.
   The Build task spec must be self-contained and require the coder to
   (1) implement all the needed code, (2) run the smoke run, and (3) send
   worker_done only after the smoke run passes; the worker_done must carry the
   smoke-run evidence.
   Record the coder's taskId, dispatchId, and terminal handle (agentTerminalHandle from the start
   receipt), then set the visible subagent name on the coder's terminal:
   orca terminal rename --terminal <coderHandle> --title "Build: implementing <goal> — <campaign>" --json
   Tell the coder, in the task spec, to re-title its own terminal at each build sub-step
   (e.g. "Build: writing experiment_s8_weight_validation.py — <campaign>"), using its own worker
   handle from its live preamble.

2. Wait for the coder's worker_done:
   orca orchestration check --wait --types worker_done,question,escalation,status
   Answer any questions. Ack each delivery.

Phase 2 — Code review (GitHub-PR style):
3. When the Build worker is done, do NOT release the coder. Create a "Review" task titled
   "Review: <goal>" whose --spec is the self-contained reviewer brief below. Fill in every
   angle-bracket slot with a concrete value; the reviewer cannot infer them, and a generic
   slot makes the review vacuous.

   TARGET: <absolute path of the repo worktree> (current worktree).
   SCOPE OF RECORD: <the authoritative spec the coder implemented against — a file path, or the
     task-spec / plan document path> PLUS the file list under review, enumerated BY PATH
     (never "the diff"): <path/to/module_1.py>  <path/to/module_2.py>  <path/to/output_dir/>
   CODER REPORTED: <the implementer's worker_done claims, condensed>. These are CLAIMS to be
     verified, not evidence.
   YOUR ROLE: You are a GitHub PR reviewer, not a test runner. You approve a change only if it
     does what it claims, implemented correctly, at acceptable quality. Read-only: do not edit
     files. A passing smoke test proves only that the code runs — never that it is correct.

   REVIEW DIMENSIONS — cover every one, and record which files you checked for each:
     1. Requirement conformance — does the implementation satisfy each requirement in the spec of
        record? Name the requirement and the code that implements it, or note that it is missing.
     2. Logic correctness — trace the actual code paths of the main algorithms. Check invariants,
        control flow, off-by-one, index/label alignment, aggregation math, and units. A number
        that looks reasonable is not evidence of a correct computation.
     3. Data integrity & leakage — verify train/validation/test separation, group leakage,
        temporal leakage, target-derived features, and any use of validation labels in fitting,
        early stopping, or model selection. Check that "held-out" numbers really are held out.
     4. Failure modes & pitfalls — unhandled exceptions, silently swallowed errors, NaN/inf
        propagation, empty or degenerate inputs, non-determinism (unordered iteration, unseeded
        RNG), stale caches, and mismatched shapes/columns between stages.
     5. Performance & resources — quadratic or repeated work, needless recomputation, memory
        blowups, unnecessary full-data passes, I/O inside hot loops, and anything that would make
        the planned full run intractable. Quantify the cost where you can.
     6. Code quality — naming, dead code, duplicated logic, magic numbers, hardcoded config,
        fragile string/column lookups, and whether the protocol is documented clearly enough for
        a reader to trust the numbers.
     7. Verification quality — would a deliberately wrong implementation still pass the existing
        checks? If the code could emit plausible-but-wrong numbers that look normal, that is a
        finding, not a pass.

   METHOD:
     - Read the source. Do not review from the implementer's report, the diff summary, or the file
       names. Treat every claim in CODER REPORTED as unverified until you confirm it yourself.
     - Rerun bounded checks (smoke mode; small row or fold counts) to confirm behavior. Run them
       in a scratch directory with OUTPUT_DIR/DATA_DIR redirected so the repo stays
       byte-identical, and record the exact commands. A check you did not run is not evidence.
     - Where a defect is suspected, build the cheapest case that demonstrates it (a tiny fixture,
       a patched copy in the scratch dir, a hand-computed expected value) and report what you
       observed. If you could not demonstrate it, say so and label it as reading-only evidence.
     - Check that generated artifacts (reports, summary tables, submitted files) agree with the
       code that claims to produce them. Text asserting a guarantee the code does not provide is
       a finding.
     - Do not report the same issue twice; consolidate.

   SEVERITY:
     - BLOCKING — the result is wrong, untrustworthy, or not reproducible: incorrect algorithm,
       leakage, wrong metric, a spec violation that changes the conclusions, silent failure, a
       missing requirement, or a check that does not actually run.
     - NON-BLOCKING — quality, clarity, efficiency, or robustness issues that do not change the
       correctness of the result.
     - Do not inflate severity and do not pad the report with style preferences. Equally, do not
       downgrade a real correctness defect to avoid stopping the loop.

   REPORT:
     - Write your findings to <findings path, e.g. /tmp/opencode/<run>/review_round<N>_findings.md>.
       One numbered section per finding, with ids stable across rounds:
         ### B<N> [BLOCKING] <short title>
         - File: <path> (and line / function)
         - Problem: <what is wrong>
         - Impact: <why it makes the result wrong or untrustworthy>
         - Evidence: <how you confirmed it — command + observed output, or "by reading">
         - Suggested fix: <concrete change>
       Use the same shape with "NB<N>" and [NON-BLOCKING] for non-blocking findings.
     - End the file with "Verdict: PASS" (zero BLOCKING) or "Verdict: FAIL" (one or more
       BLOCKING), plus a "Verified by execution" list and a "Verified by reading only" list, so
       the coordinator can tell which conclusions are backed by an actual run.
     - Send worker_done with outcome succeeded if and only if there are ZERO BLOCKING findings;
       otherwise outcome failed. Put the verdict, the counts (N blocking, M non-blocking), the
       findings file path, and a one-line summary of each BLOCKING finding in the worker_done
       body. NON-BLOCKING findings never cause a failed outcome — they are carried forward and
       must be re-verified against the final code in Phase 5.

   ACCEPTANCE BAR: zero BLOCKING findings, with the bounded reruns actually executed as
     described above. A passing smoke test alone is never sufficient for approval.

   Start the reviewer with worker-start --task <reviewTaskId> --task-title "Review: <goal>"
   --worktree current --agent omp --json, wait for it to return, then set the visible
   subagent name on the reviewer's terminal (handle = agentTerminalHandle from that start receipt):
   orca terminal rename --terminal <reviewerHandle> --title "Review: auditing <area> — <campaign>" --json,
   and wait for its worker_done. Tell the reviewer to re-title its own terminal at each review
   sub-step (e.g. "Review: rerunning smoke checks — <campaign>", "Review: tracing weight-optimization
   logic — <campaign>").

Phase 3 — Fix (only if the code review found BLOCKING findings):
4. If the review failed: release that reviewer; create a "Fix" task titled "Fix: <goal>" whose
   --spec names the reviewer's findings file BY PATH (<findings path>) and states:
     - The BLOCKING finding ids from that file, which the coder must address. For each id the
       coder must either FIX it or, if the finding is mistaken, write a specific justification in
       the fix report: the finding id, why the reviewer is wrong, and the evidence that shows it.
       Silent dismissal is not acceptable.
     - The NON-BLOCKING finding ids, listed for awareness. The coder may fix them; it is not
       required to.
     - The requirement to re-run the bounded checks the review used and to report their results,
       so the fix is independently verifiable.
     - The requirement to re-title its own terminal at each fix sub-step.
   Dispatch it to the coder's existing terminal
   (worker-start --task <fixTaskId> --task-title "Fix: <goal>" --terminal <coderHandle>
   --worktree current --agent omp --json). Wait for the start to return, then rename that
   reused terminal to the task now running there:
   orca terminal rename --terminal <coderHandle> --title "Fix: addressing <finding ids> — <campaign>" --json
   The Fix task must require re-implementing, re-running the smoke run, and only worker_done when
   the smoke passes again. The worker_done body must state, per finding id, the action taken
   (fixed / justified) with its evidence. When the Fix settles, create a fresh "Review" task and
   go back to Phase 2 — give the new reviewer the SAME findings file path, so it can verify each
   finding was actually resolved rather than merely re-described.

Phase 4 — Experiments (only if the code review succeeded):
5. If the review succeeded: create an "Experiments" task titled "Experiments: <goal>" and start it on the
   coder's existing terminal (worker-start --task <expTaskId> --task-title "Experiments: <goal>" --terminal <coderHandle>
   --worktree current --agent omp --json). Wait for the start to return, then rename that
   reused terminal to the task now running there:
   orca terminal rename --terminal <coderHandle> --title "Experiments: <current experiment> — <campaign>" --json
   The spec: run all the experiments for
   the goal; the worker_done must carry the experiment results. Wait for it.
   Experiments is usually long and multi-step, so this is the phase where live labelling matters
   most. Instruct the worker, in the task spec, to re-title its own terminal at every experiment
   boundary and to include the progress detail in the title, e.g.
     "Experiments: A2 nested weight validation — outer fold 2/5 — <campaign>"
     "Experiments: B LGBM diversity — <campaign>"
     "Experiments: D repeated CV + bootstrap — <campaign>"
   Rename BEFORE starting each experiment, and report the final title in the worker_done body.

Phase 5 — Final review (only after experiments):
6. Create a "Final Review" task titled "Final Review: <goal>" whose --spec is a self-contained
   reviewer brief with the same structure as Phase 2 (TARGET / SCOPE OF RECORD / CODER REPORTED /
   REVIEW DIMENSIONS / METHOD / SEVERITY / REPORT / ACCEPTANCE BAR), covering:
     TARGET: <absolute path of the repo worktree> (current worktree).
     SCOPE OF RECORD: <the spec of record> PLUS the experiment scripts that produced the results,
       enumerated BY PATH, PLUS the result artifacts (<output dir>: cv_results*.json,
       experiment_summary.csv, reports/*.md, submitted CSVs).
     CODER REPORTED: the experiment results as the Experiments worker reported them — CLAIMS to
       verify, not evidence.
     REVIEW DIMENSIONS:
       1. Result sanity — are the numbers plausible, and do they agree across artifacts
          (cv_results*.json vs experiment_summary.csv vs the written report)? Are the reported
          deltas larger than the noise floor implied by the CV folds and seed variation reported?
       2. Code audit — the results must have come from code that does what the report claims.
          Trace each headline number back to the code path that produced it, and check that the
          protocol the report describes is the protocol the code executes: nested vs same-data
          fitting, fold construction, the set used for early stopping, the metric definition, and
          how ensemble weights are derived. A logic bug produces plausible-but-wrong numbers, so
          an anomaly-free result is NOT a pass on its own.
       3. Leakage & protocol conformance — re-check that the reported held-out results are truly
          held out, and that the selection hierarchy in the spec of record was actually followed.
       4. Artifact consistency — every number quoted in the written report must match the stored
          artifacts. No placeholder, stale, or deferred text may remain.
     NON-BLOCKING CARRY-FORWARD (required): re-verify every NON-BLOCKING finding from the earlier
       review rounds against the FINAL code. The coordinator passes you its running register of
       finding ids and their source findings files — use it, and read those files; do not limit
       yourself to the last round's file. Report the CURRENT set of outstanding non-blocking
       issues — for each earlier finding id: still present / resolved / superseded, with the
       evidence. This list is the deliverable I read; it must be complete and honest, including
       findings the coder fixed and findings they did not.
     METHOD / SEVERITY: as in Phase 2. Read the source, treat every claim as unverified, rerun
       bounded checks in a scratch directory with outputs redirected so the repo stays
       byte-identical, and label findings as verified by execution or by reading.
     REPORT: write findings to <findings path, e.g. /tmp/opencode/<run>/final_review_findings.md>
       in the same B<N> / NB<N> shape, and include the non-blocking carry-forward table.
     ACCEPTANCE BAR: zero BLOCKING findings. NON-BLOCKING findings are reported, never fatal.
   Start it with worker-start --task <finalReviewTaskId> --task-title "Final Review: <goal>"
   --worktree current --agent omp --json, wait for it to return, then set the visible
   subagent name on the final-review terminal (handle = agentTerminalHandle from that start receipt):
   orca terminal rename --terminal <finalReviewHandle> --title "Final Review: auditing results and code — <campaign>" --json.
   Tell the reviewer to re-title its own terminal at each check it performs, e.g.
   "Final Review: tracing result provenance — <campaign>".

Phase 6 — Wrap up:
7. The coordinator synthesizes the final report (what changed, smoke-run result,
   experiment results, final verdict). Release the workers and give me the final
   summary, which must include:
     - the final review's verdict and its counts (N blocking, M non-blocking),
     - the CURRENT set of outstanding NON-BLOCKING findings, taken from the final review's
       carry-forward table (resolved / still present / superseded),
     - the promotion recommendation.
   The final promotion decision is MINE: present the evidence and the recommendation, then wait
   for me to decide whether to promote the submission.
- When the orchestration eventually ends (all worker Dispatches settled, sentinel finalized, Run concluding), the coordinator MUST produce an end-of-orchestration explanation summarizing:
- - What was done: phases executed, tasks dispatched, key artifacts produced, and timeline of actions.
- - Reviews and fixes: per-round review findings (blocking/non-blocking), which findings were fixed, how they were addressed, and evidence of resolution.
- - Non-fixed problems: outstanding NON-BLOCKING findings carried forward, accepted risks/blocking findings left unresolved with justification, and any gaps or caveats.
- - Final results: experiment outcomes, metrics, artifact locations, final review verdict (N blocking, M non-blocking), and promotion recommendation.
- Present this explanation as a concise, structured summary to the user before closing the Run, and retain it with the final report artifacts.

Sentinel (spawned once per orca-loop run, right after run-create):
- orca orchestration worker-start --spec "<sentinel task spec>" --task-title "Sentinel: <goal>" --worktree current --agent omp --model nvidia/z-ai/glm-5.3-flash --json
  After it returns, set the visible subagent name on the sentinel terminal: orca terminal rename --terminal <sentinelHandle> --title "Sentinel: monitoring S8 workers — <campaign>" --json.
  Instruct the sentinel to re-title its own terminal at each status snapshot (e.g.
  "Sentinel: snapshot #21 — <campaign>") and to keep checking its coordinator mailbox
  (orca orchestration check --terminal <own handle> --json) so coordinator requests are not missed.
- Sentinel task spec: "<objective>. You are the Sentinel for this orchestration Run. You
  neither implement nor review. Every ~20 minutes, collect a status snapshot of all
  subagent workers on this Run via
  `orca orchestration worker-list --run <run_id> --include-remote --json`, then send a
  status report to the coordinator via
  `orca orchestration send --to run:<run_id> --from <your handle> --type status
  --subject "sentinel status" --body "<summary>" --task-id <task_id> --dispatch-id <dispatch_id>`.
  When all subagent workers are settled and the coordinator has wrapped up, send a
  final status report and settle your task.

Review-round policy: each reviewer pass (Phase 2 or Phase 5) is one round. Keep a per-phase round
counter, reset to 0 when a review phase succeeds.
- The coordinator maintains a RUNNING REGISTER of every NON-BLOCKING finding id seen in any round
  (id, one-line title, and the source findings file), so Phase 5 can re-verify the full set
  across rounds rather than only the last round's file. Pass the register to Phase 5.
- A review PASSES when it reports zero BLOCKING findings. On PASS, move to the next phase
  AUTOMATICALLY — do not ask me for a check-in. NON-BLOCKING findings do not fail a review; they
  are recorded, carried forward, and re-verified against the final code in Phase 5, which reports
  the current set of outstanding non-blocking issues to me.
- On FAIL (one or more BLOCKING findings), automatically dispatch a Fix round (Phase 3) and then
  re-review (Phase 2), with no check-in. The fix→review loop is capped at 3 rounds per review
  phase: rounds 1, 2 and 3 run back to back without asking me.
- If round 3 still has BLOCKING findings, STOP and ask me. Report what happened (subject, outcome,
  the numbered blocking findings, and what was tried) together with options I can choose from:
  (a) dispatch another Fix round with a raised cap, (b) proceed anyway and record the blocking
  findings as accepted risks, (c) stop the loop here.
- The decision that always remains mine is the final promotion decision in Phase 6 — I decide
  whether to promote the submission.
