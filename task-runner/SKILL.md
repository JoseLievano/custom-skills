---
name: task-runner
description: Run one task from a parent Feature document through its whole lifecycle using delegated agents resolved from the model-roles skill — create a lean Task contract (checked by the contract gate script), execute it, run review-and-fix rounds (single-model Strategic review by default, or opt-in council review when requested, plus parallel solid-deep-design review in round 1 and conditional read-only Final Verification), perform manual validations with verified evidence, record videos for the operator's verdict when needed, update Memory Bank active context, move the Task document to done, tick the Task and Feature documents, report compact task metrics, and commit. Use this skill when the user says things like "run task 3 of this feature", "process the next task in documentation/Features/...", "task-runner Task 2", or asks to take a single Feature task from creation to commit.
---

# Task Runner

This skill carries **one** task from a parent Feature document all the way to a commit.
You are the runner: you own the sequence, the Contract Gate, the documents, and the commit.
Every substantive stage runs in a separate delegated agent resolved from the `model-roles`
skill.

The stages are fixed and run in strict order:

```
create (+ contract gate) → execute → review ⇄ fix (1 round unless asked for more) → final verify (when last round fixed) → manual validation → verdict videos → close
```

Splitting the work across roles keeps each context focused: `creator` writes a lean
contract (never a full implementation), `executor` implements and tests from that contract,
fresh reviewers check correctness and `solid-deep-design` quality separately in round 1 so
neither dilutes the other, `fixer` resolves `blocking` and `should-fix` findings, and
`validator` / `recorder` handle operational checks and recordings. Do not collapse stages
or skip delegation for code, Task authoring, reviews, or substantive fixes. For tiny
comment, documentation, or `nit` polish after a clean review, you may apply the edit
directly rather than spawning a Fixer delegate.

## Inputs

| Input | Required | Description |
|---|---|---|
| **Feature document path** | Yes | The parent Feature containing the ordered task list. |
| **Task identifier** | Yes | The task to run, e.g. `Task 3`, `Step 2.1`. "next" means the first task not marked done. |
| **Needs verdict** | No | `yes` / `no`. Whether the operator wants videos to judge the result. When omitted, decide from the Task document (Step 6). |
| **Review rounds** | No | Maximum review-and-fix rounds (whole number ≥ 1, e.g. `review-rounds=2`). **Default: 1.** |
| **Review mode** | No | `single` (default) or `council` (Round 1 only unless specific rounds or `"all rounds"` are named; e.g. `review=council`, `review=council(round 2)`, `review=council(all)`). Final Verification always uses `reviewer-verify`. |
| **Model overrides** | No | Any tier override (`strategic`, `builder`, `operational`, legacy `tactical`), role override (e.g. `executor=...`, `reviewer-correctness=...`), or council override (`add ...`, `without ...`, `only ...` — a `reviewer-council` override implies `review=council`). |
| **Supervisor thread / Scheduled task id** | No | Passed automatically when launched by `feature-runner`, so this thread can send event-driven callbacks (`done`, `needs-operator`, `resumed`, `failed`). Omit for standalone runs. |

**Never ask for the number of review rounds or review mode.** If omitted, default to `1`
round and `single` review mode without asking. If the round count is vague ("a few"), use
`1` and note it in the closing report.

If the Feature path or task identifier is missing, ask the operator once (or stop per
Failure Policy if supervised). If the Feature cannot be read or the task does not exist in
it, stop (see Failure Policy).

## Resolving Models

Load the **`model-roles`** skill once before the first delegate. Resolve and validate only
the roles this task will use via `orchestrator_capabilities`:

- Always used: `runner`, `creator`, `executor`, `reviewer-verify`.
- When Round 1 uses `single` mode: `reviewer-correctness`.
- Code tasks: `reviewer-design`.
- When review findings require a Fixer: `fixer`.
- When any review round uses `council` mode: `reviewer-council` (the `council` model list).
- When manual validation or verdict videos apply: `validator`, `recorder`.

Follow `model-roles` for override precedence (`role > tier > default`), legacy `tactical`
mapping, informal name matching, option-key mapping, and missing-model stops. **Never
substitute another model or fall back to a native subagent.**

Show the resolved role table (role, model, effort, and whether it came from default, tier
override, or role/council override, plus the active review mode) to the operator as a
statement, not a question, before the first delegate, and repeat it in the closing report.

## Delegation Rules

- Every delegated stage after Step 0 runs through `delegate_task` — never the native `Agent`
  tool. T3 tools are deferred: load them with `ToolSearch` first.
- Use `isolation: "shared"` (the default) so every delegate works in your checkout, and
  the `role` given in each stage.
- Dispatch with `mode: "async"` and follow the `next` the tool returns. Do not poll with
  `task_status`, `sleep`, Monitor, or ScheduleWakeup.
- Every review round, every fix round, and the Final Verification pass is a **new**
  `delegate_task` with a full brief. Never continue an earlier delegate with
  `t3_thread_send`.
- A delegate starts with no history and does **not** load `model-roles`. Its brief is all it
  knows, so every brief names `TASK_DOC` and `FEATURE_PATH`. Brief templates live in
  `references/delegate-briefs.md` — **read it before Step 2.**
- No delegate commits, pushes, or moves the Task document. Those belong to Step 8.

## Supervisor Callbacks (Only When Launched by `feature-runner`)

If the launch message provided `Supervisor thread: <supervisorId>` and
`Scheduled task id: <scheduledTaskId>`, notify the supervisor immediately on four events
using `t3_thread_send` (skip this section entirely on standalone runs):

- `threadId`: `<supervisorId>`
- `mode`: `"queue"` (never `"auto"` or `"steer"`)
- `freshContext`: `true`
- `clientRequestId`: `callback-<feature-slug>-<task-id>-<event>-<seq>` where `<seq>` starts
  at `1` and increments by `1` on every callback this thread sends (so a second question
  or verdict is never deduplicated away).
- `message`:
  `Load the feature-runner skill, call list_scheduled_tasks with scheduledTaskId "<scheduledTaskId>" to read the current run state, and run one check. Event: <event> for Task <task-id> (<one-line summary>).`

Send on these exact events:
1. **`needs-operator`** — right before ending your turn to wait for the operator (verdict
   video in Step 7, pre-close approval in Step 8.1, or any question requiring operator input).
2. **`resumed`** — on the first turn after the operator replies directly in this thread
   (so the supervisor restores its normal watchdog interval).
3. **`done`** — right after Step 8 commits and right before posting Step 9's final report
   (the supervisor briefly waits for your closing turn to finish before verifying the repo).
4. **`failed`** — immediately upon hitting the Failure policy before ending the turn.

If `t3_thread_send` fails, note the error in your message and continue; the supervisor's
backup watchdog will still catch the state.

## Loading a Skill

Invoke each skill with the `Skill` tool, by name. If the harness has no `Skill` tool, read
`~/.agents/skills/<skill-name>/SKILL.md` (or `~/.claude/skills/<skill-name>/SKILL.md`, or
the project's `.claude/skills/<skill-name>/SKILL.md`) and follow it directly.

## Workflow

### Step 0 — Run in a Dedicated Thread

Each task gets its own top-level thread on the resolved `runner` role model.

- **This invocation opened the thread** (first request, or launched for this task): you are
  the runner. Continue to Step 1. A running thread cannot switch its own model, so if this
  thread's model differs from the resolved `runner` model, keep going and note the
  difference in the closing report.
- **Otherwise** (invoked mid-conversation or from a hub thread): load `model-roles`,
  resolve `runner` with any operator overrides, and launch the runner thread with
  `t3_thread_launch`:
  - `modelSelection`: resolved `runner` model and effort.
  - `title`: `<Task identifier> — <task title>`.
  - Workspace: same project; bind `{ type: "existing_worktree", worktreePath: <path> }` if
    the Feature lives in a worktree, otherwise omit `workspaceStrategy`.
  - `message`: `Use the task-runner skill. Feature: <path>. Task: <identifier>.` plus only
    the overrides the operator gave (review rounds, review mode, verdict flag, model
    overrides). Do not freeze defaults from `model-roles`.

  Reply with the new thread's `link` and stop.

### Step 1 — Preflight

1. Load `documentation-management` and `model-roles`.
2. Read the Feature document in full. Find the task entry and confirm it is not already
   marked done. If it already links a Task document in `current/`, tell the operator and
   ask whether to reuse it (skip only the creator dispatch in Step 2 — still run the
   Contract Gate and extraction) or create a new one.
3. Record git state:
   - `BRANCH` — `git branch --show-current`.
   - `BASE` — `git rev-parse HEAD`.
   - `PREEXISTING` — `git status --porcelain`. Pre-existing dirty files are ignored by
     reviewers and never staged in Step 8.
4. Call `orchestrator_capabilities`, resolve every role this run needs via `model-roles`,
   and show the resolved table and review mode (`single` or `council`).

### Step 2 — Create the Task Contract (+ Contract Gate)

Record `date -u +%s` before dispatching each stage and upon return (and approximate
operator wait) to populate the Task Metrics block in Step 9.

Dispatch the **`creator`** role (`role: "design"`) with the *Create* brief. Wait for it.

Then read the Task document yourself — do not rely on the creator's summary. Confirm it
exists under the Tasks `current/` directory and run the **Contract Gate** script:

```bash
python3 ~/.agents/skills/task-runner/scripts/check-task-contract.py "<TASK_DOC>"
```
(Fallback path if installed elsewhere: `~/.claude/skills/task-runner/scripts/check-task-contract.py`.)

The script checks structure and code-dump limits deterministically:
- **Hard checks (non-waivable):**
  - `## Outcome` heading present.
  - No unclosed code fences.
  - No `diff` / patch blocks (`diff` tag, `diff --git`, or `@@` hunks).
- **Code-dump checks (fail by default; waivable ONLY for pure type/schema contracts):**
  - No single non-Mermaid fenced block `> 40` lines.
  - Total non-Mermaid fenced code `≤ 120` lines.
- **Total Markdown lines (never hard-fails):** prints a soft `WARN` above `600` lines
  (check for repetitive prose or restated parent sections — link them instead; **never**
  cut real requirements, exact rule values, or edge cases, and **never** split the Task
  document).
- **Content check (by reading the doc yourself):** `PASS` proves size and structure only;
  confirm there are no full function/method implementations, full test files, or
  throwaway-build copy instructions hiding inside the fenced blocks.

**Handling gate results:**
- Exit `2`: fix the path or script invocation and re-run.
- **Pure-contract waiver (code-size fails ONLY):** if the script exits `1` *only* on
  `WAIVABLE_FAIL` (`max_block_lines > 40` or `fenced_code_lines > 120`) and every flagged
  range contains **pure public types, interfaces, or data schemas with zero function bodies
  and zero full tests**, you may waive it by recording the exact line range(s) and a
  one-line reason in Step 9's report. `HARD_FAIL` items, function bodies, and full tests
  can **never** be waived.
- **Otherwise on failure:** reject once (`gate_retries = 1`). Dispatch a **new** `creator`
  delegate with the script's exact output and offending ranges, instructing it to strip
  implementation code back to a contract. Re-run the script after it returns. If the second
  attempt still fails (without a valid pure-contract waiver), stop (see Failure Policy).

Extract from the verified Task document:

- `TASK_DOC` path and 2–3 sentence goal.
- Technology/tool stack list (languages, frameworks, engines, asset tools, test/build tools).
- Deliverables (code files, tests, 3D assets, scenes, docs) and whether this task modifies
  source/test/script code.
- Manual validation items and any item requiring the operator's judgment by eye.

On failure, stop (see Failure policy).

### Step 3 — Execute

Dispatch the **`executor`** role (`role: "implementation"`) with the *Execute* brief. Wait
for its report. Keep the report — the Round 1 reviewer(s) receive its summary.

On failure, stop.

### Step 4 — Review Cycle (`REVIEW_ROUNDS` rounds at most, default 1) + Conditional Final Verification

Track `lastRoundFixed = false`.

For `round` = 1 … `REVIEW_ROUNDS`:

1. **Review.**
   Check whether this round uses `council` mode:
   - `Review mode: single` (default) → no round uses council.
   - `Review mode: council` (no rounds named) → Round 1 only uses council.
   - Named rounds (e.g. `council(round 2)`) → only those exact rounds use council.
   - `council(all)` → Round 1 and all follow-up rounds use council.
   - **Final Verification always uses `reviewer-verify`** (single model).

   When a round uses `council` mode, if a council reviewer fails or is unavailable, retry
   that same model once (never substitute). Continue if at least 2 council reports return
   (or the only one if the council was configured to 1 model) and note any missing model in
   the report; otherwise stop and report.

   - **Round 1 — Specialist review:**
     - **Single mode on Round 1:**
       - Dispatch **`reviewer-correctness`** (`role: "review"`) with the *Review —
         Correctness* brief.
     - **Council mode on Round 1:**
       - Dispatch **every model in `reviewer-council`** in parallel (`role: "review"`,
         `mode: "async"`) with the **exact same** *Review — Correctness* brief (blind — no
         reviewer sees another's output).
     - In both modes, if the task changes source, test, or script code, dispatch
       **`reviewer-design`** (`role: "review"`) with the *Review — Design* brief **in
       parallel**.
     - Wait for all dispatched Round 1 reviewers. Merge and deduplicate their findings into
       one numbered list split into **Correctness findings** and **Design findings**. When
       multiple reviewers flag the same underlying issue, keep it once at the highest
       severity and note how many reviewers agreed.
   - **Rounds 2 … `REVIEW_ROUNDS` — Follow-up review:**
     - **Single mode on this round:** dispatch one new read-only **`reviewer-verify`**
       (`role: "review"`) with the *Review — Verification* brief (`MODE: follow-up`), giving
       it all earlier rounds' findings, fixes, and objections.
     - **Council mode on this round:** dispatch every model in **`reviewer-council`** in
       parallel with the **exact same** *Review — Verification* brief (`MODE: follow-up`),
       applying the same retry and minimum-reports rule, then merge and deduplicate.
     - Scope is strictly verification of prior fixes and the changed diff — do not re-audit
       unrelated files.
2. **Decide.**
   - `NO ISSUES`, or only `nit` findings → `lastRoundFixed = false` and exit the loop early.
     Keep nits for the closing report (you may apply tiny comment/doc/nit edits directly
     without spawning a Fixer).
   - Any `blocking` or `should-fix` finding → continue to Fix.
3. **Fix.** Dispatch a new **`fixer`** (`role: "implementation"`) with the *Fix* brief,
   passing **only** `blocking` and `should-fix` findings verbatim (grouped into Correctness
   and Design — never pass `nit`s to a Fixer). Set `lastRoundFixed = true`.
4. Record the round: Correctness findings, Design findings, what was fixed, objections.
5. If `round` equals `REVIEW_ROUNDS`, exit the loop and proceed to Final Verification.
   Otherwise start the next round.

**Final Verification Pass (conditional, read-only):**

- If `lastRoundFixed` is `false` → **skip** and note it in the report.
- If `lastRoundFixed` is `true` → dispatch one new read-only **`reviewer-verify`**
  (`role: "review"`) with the *Review — Verification* brief (`MODE: final`), passing the
  last round's findings, fixer report, and objections.
- Scope is strictly verification: confirm the last fixer resolved its findings and
  introduced **no `blocking` regressions or broken invariants**. New design refactors,
  new `should-fix` polish, and `nit`s are forbidden on this pass.
- If `NO ISSUES` → continue to Step 5.
- If any `blocking` finding remains → record it as an unresolved verification finding; do
  **not** start another open-ended review cycle, and do **not** close silently. Carry it to
  Step 8's pre-close check and stop for the operator.

### Step 5 — Manual Validations

Re-read `TASK_DOC`. If its Acceptance / Manual Validation section has items an agent can
carry out (running the app or editor, exercising a flow, checking logs or output), dispatch
the **`validator`** role (`role: "test"`) with the *Manual validation* brief.

Items that require human judgment of appearance or feel stay for Step 7.

**Verify the validator's evidence before accepting ticks:** check the commands, output
excerpts, logs, or screenshots the validator reported. Do not accept a ticked item that
lacks concrete evidence. If there are no agent-checkable items, skip this step and note it
in the report.

### Step 6 — Decide Whether the Operator's Verdict Is Needed

The verdict is needed when the operator requested it, or when `TASK_DOC` has items that
require human judgment by eye (visual layout, 3D model look, animation, game feel, UX). If
the operator said `no`, skip Step 7 and list those items as unticked in the closing report.

### Step 7 — Verdict Videos (Only When Needed)

1. Dispatch the **`recorder`** role (`role: "test"`) with the *Record videos* brief, saving
   clips **outside the repository** under `${TMPDIR:-/tmp}/task-runner/<task-slug>/`.
2. Show each video/screenshot inline (Markdown image syntax with the absolute path), what
   it demonstrates, and which Task item it covers. Ask for the verdict in plain text,
   send a `needs-operator` supervisor callback if supervised, and **wait**.
3. When the operator replies in this thread, send a `resumed` supervisor callback (if
   supervised). Approved items get ticked in Step 8. On rejection, do not close; report the
   operator's notes and ask whether to run a `fixer` delegate with that feedback and record
   again, or leave the task open in `current/` (sending another `needs-operator` callback
   with the next sequence number if waiting again).

### Step 8 — Close

1. **Pre-close check.** Confirm `TASK_DOC` has a filled-in `## Outcome` section (written by
   the executor, updated if fixes changed deliverables) and list every item that will stay
   unticked (unfinished criteria, failed manual checks, skipped verdict items, `not fixed`
   findings, unresolved Final Verification `blocking` findings). If anything substantive is
   missing or unmet, tell the operator, send a `needs-operator` supervisor callback if
   supervised, and wait for go-ahead before moving anything (send `resumed` when they reply).
2. **Tick the Task document.** Tick only criteria verified with evidence or operator
   approval. Record any open findings, objections, or nits under `## Post-Review Notes`.
3. **Move the Task document** from `current/` to `done/` using `git mv` when tracked, and
   update links pointing to the old path.
4. **Tick the Feature document.** Mark the task done in the Feature's style, link to the
   new `done/` path, and tick any Feature-level criteria fully satisfied.
5. **Update Memory Bank active context.** If `documentation/Memory/context.md` exists,
   make a concise update recording this completed task (commit scope, active Feature name
   and progress) so `context.md` stays accurate across runs. Do not rewrite unrelated
   Memory Bank files.
6. **Commit** on `BRANCH`:
   - Stage explicitly: files changed since `BASE`, the moved Task document, the Feature
     document, and `documentation/Memory/context.md` if updated. Never stage `PREEXISTING`
     files unless this task changed them (name any such file in the closing report), and
     never stage verdict videos. No `git add -A`.
   - If `BRANCH` is the repository's default branch, confirm with the operator first unless
     the launch message already authorized committing on the current branch.
   - Message: `<Task identifier>: <task title>`, body summarizing what changed and the
     review outcome, plus the harness attribution line.
   - Never push.

### Step 9 — Report

If supervised, send the `done` callback (naming the commit SHA) right before returning your
closing report so the supervisor wakes up as soon as this turn ends.

Return:

1. Task document path (now in `done/`), gate outcome (plus any pure-contract waiver line
   ranges and reason), and commit SHA on `BRANCH`.
2. Resolved role table (role, model, effort, source) and review mode (`single` or
   `council`). Note if the runner ran on a different model than resolved.
3. What was implemented (2–3 sentences).
4. Review rounds: allowed vs. run, finding counts split by Correctness vs. Design and
   severity (plus council agreement/missing models if `council` mode), what was fixed, and
   Final Verification outcome (`NO ISSUES`, skipped, or `blocking` regressions).
5. Manual validations: passed / failed / not run, with evidence summary.
6. Operator verdict, when requested.
7. Everything left unticked, open findings, objections, and contract deviations.
8. **Task Metrics** block (closing report only — do not commit a metrics file to the repo):

```markdown
### Task Metrics
- **Contract:** <total> lines (<fenced> fenced, max block <max>) · gate retries: <0|1> · waivers: <none | Lx-Ly reason>
- **Review mode:** <single | council(...)> (<run>/<allowed> rounds)
- **Findings:** R1 Correctness: <B> blocking, <S> should-fix, <N> nit | R1 Design: <B> blocking, <S> should-fix, <N> nit | Final Verify: <NO ISSUES | skipped | B blocking>
- **Time (min):** create <m> · execute <m> · review <m> · fix <m> · validate <m> · operator wait <m> · total <m>
```

## Failure Policy

Stop, leave `TASK_DOC` in `current/`, commit nothing, send a `failed` supervisor callback
if supervised, and report what finished and what did not when:

- The Feature document cannot be read, or the requested task does not exist in it.
- Any needed role model fails preflight validation, any non-council role model becomes
  unavailable, or `delegate_task` is absent.
- The creator fails to produce a Task document, or fails the Contract Gate twice without
  a valid pure-contract waiver.
- The executor, a fixer, `reviewer-correctness`, `reviewer-design`, `reviewer-verify`,
  the validator, or the recorder fails or returns no report.
- Fewer than 2 council reviewers report on a `council` review round (when >1 configured).
- A delegate commits, pushes, or moves `TASK_DOC` anyway.

## Execution Notes

- **One task per run.** Never start a second task from here.
- **Read documents yourself between stages.** `TASK_DOC` is the source of truth, not a
  delegate's summary.
- **Never tick on a guess.** Every tick needs command/test output, verified validator
  evidence, or operator approval.
- **Mutation testing belongs to `executor` only**, capped at ≤ 5 targeted mutations on
  changed rules. Reviewers and fixers never run mutation-test campaigns.
