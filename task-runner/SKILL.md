---
name: task-runner
description: Run one task from a parent Feature document through its whole lifecycle using delegated agents on strategic and tactical models (configurable per tier or per stage) — create the Task document, execute it, run review-and-fix rounds (parallel Correctness and solid-deep-design reviewers in round 1, follow-up verification in later rounds, and a conditional read-only Final Verification pass whenever the last round fixed code), perform manual validations, record videos for the operator's verdict when needed, then move the Task document to done, tick the Task and Feature documents, and commit. Use this skill when the user says things like "run task 3 of this feature", "process the next task in documentation/Features/...", "task-runner Task 2", or asks to take a single Feature task from creation to commit. For working through every task in a Feature with approval gates between tasks, use task-orchestrator instead.
---

# Task Runner

This skill carries **one** task from a parent Feature document all the way to a commit.
You are the runner: you own the sequence, the documents, and the commit. You do not
write the code, the Task document, the reviews, or the fixes yourself — every one of
those is a separate delegated agent on the model assigned to that stage.

The stages are fixed and run in strict order:

```
create → execute → review ⇄ fix (1 round unless the user asks for more) → final verify (when last round fixed) → manual validation → verdict videos → close
```

Splitting the work across models is deliberate. A strong model plans and reviews; a
fast model implements and fixes; fresh reviewers each round catch what the previous
round's agents could not see in their own work. In round 1 on code tasks, two parallel
specialist reviewers check **correctness** and **`solid-deep-design` quality** separately
so neither dilutes the other; if the final round runs a fixer, a read-only **Final
Verification** pass checks that the fixes and refactors introduced no regressions. Do not
collapse stages, skip the delegation, or fix review findings yourself, even one-line ones
— the operator chose which model does which job.

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| **Feature document path** | Yes | The parent Feature containing the ordered task list. |
| **Task identifier** | Yes | The task to run, e.g. `Task 3`, `Step 2.1`. "next" means the first task not marked done. |
| **Needs verdict** | No | `yes` / `no`. Whether the operator wants videos to judge the result. When omitted, decide from the Task document (Step 6). |
| **Review rounds** | No | How many review-and-fix rounds to run, as a whole number of 1 or more, e.g. "3 review cycles", "review twice", `review-rounds=2`. **Default: 1.** |
| **Strategic model** | No | Model and effort for the strategic tier, e.g. "use Opus at max for strategic". Default `claudeAgent/claude-opus-5-6@high`. |
| **Tactical model** | No | Model and effort for the tactical tier, e.g. "use DeepSeek Pro at max as tactical". Default `opencode/opencode-go/muse-ember-1.1@max`. |
| **Stage overrides** | No | A specific model and effort for one stage, which wins over its tier, e.g. "use Sonnet at high just for the reviewer" or `reviewer=claudeAgent/claude-sonnet-5-5@high`. |

**Never ask for the number of review rounds.** If the invocation does not give it, use
1 without mentioning it as a question. If the value is unclear ("a few", "some"), use 1
and say so in the closing report.

If the Feature path or task identifier is missing, ask the operator once. If the Feature
cannot be read or the task does not exist in it, stop and report.

## Stage models

Models are written as `providerInstanceId/model@effort`. The stages fall into two tiers:

- **Strategic** — decide what to build and whether it is right: Runner, Creator,
  Reviewer.
- **Tactical** — carry out concrete work from a written spec: Executor, Fixer, Manual
  validator, Video recorder.

| Tier | Default |
|------|---------|
| Strategic | `claudeAgent/claude-opus-5-6@high` |
| Tactical | `opencode/opencode-go/muse-ember-1.1@max` |

### Resolving each stage's model

Resolve every stage once, before the first delegate, using `orchestrator_capabilities`.

**1. Tier models.** Use the operator's strategic and tactical choices, or the defaults.

- If the operator sets only one tier, the other keeps its default.
- Operators name models informally ("Opus", "DeepSeek Pro"). Match the name to a
  catalog entry with `orchestrator_capabilities` (use its `search`). If more than one
  entry matches, ask the operator once which one.
- If a model is given without an effort, use the tier's default effort (`high` for
  strategic, `max` for tactical) when that model offers it. If it does not, ask the
  operator once.

**2. Stage assignment.**

| Stage | Tier | Model | Effort |
|-------|------|-------|--------|
| Runner (you) | Strategic | strategic model | strategic effort |
| Creator | Strategic | strategic model | strategic effort |
| Reviewer (Correctness, Design, Follow-up, Final Verify) | Strategic | strategic model | **one level below** the strategic effort |
| Executor | Tactical | tactical model | tactical effort |
| Fixer | Tactical | tactical model | tactical effort |
| Manual validator | Tactical | tactical model | tactical effort |
| Video recorder | Tactical | tactical model | tactical effort |

"One level below" uses the strategic model's own effort values, in the order
`orchestrator_capabilities` lists them, because providers' scales differ. Take the value
just before the strategic effort; if the strategic effort is already the lowest value,
the reviewer uses that same value. For example:

- Opus (`low, medium, high, xhigh, max, ultrathink`): `high` → `medium`, `max` → `xhigh`.
- DeepSeek V4.1 Flash (`low, high, max`): `max` → `high`, `high` → `low`.
- Any model at `low` → `low`.

**3. Stage overrides.** A stage override replaces that stage's result with exactly the
model and effort given. There is no step-down, so a reviewer override is used as is. If
an override gives no effort, use the effort the stage would otherwise have had when the
model offers it; if it does not, ask the operator once.

Show the resolved table (stage, model, effort, and whether it came from a default, a
tier choice, or a stage override) to the operator as a statement, not a question, before
the first delegate, and repeat it in the closing report.

**Mapping a stage model to `delegate_task`.** Split on the first `/` and the `@`:
`providerInstanceId` is the first segment, `model` is everything up to `@`, and the
effort goes into `target.options` under the effort option id that
`orchestrator_capabilities` lists for that model — `effort` for `claudeAgent`, `variant`
for `opencode`, `reasoningEffort` for `codex`. For example:

```
opencode/opencode-go/muse-ember-1.1@max
→ target: { providerInstanceId: "opencode",
            model: "opencode-go/muse-ember-1.1",
            options: { variant: "max" } }
```

## Delegation rules

- Every stage after Step 0 runs through `delegate_task` — never the native `Agent` tool,
  because the stages cross providers and pin an effort level. T3 tools are deferred: load
  them with `ToolSearch` first.
- Call `orchestrator_capabilities` once, before the first delegate. Confirm every stage
  model and its effort value exist. If one is missing or its provider is disabled, stop
  and tell the operator which one. **Never substitute another model or fall back to a
  native subagent.**
- Use `isolation: "shared"` (the default) so every delegate works in your checkout, and
  the `role` given in each stage.
- Dispatch with `mode: "async"` and follow the `next` the tool returns. Do not poll with
  `task_status`, `sleep`, Monitor, or ScheduleWakeup.
- Every review round, every fix round, and the Final Verification pass is a **new**
  `delegate_task` with a full brief. Never continue an earlier delegate with
  `t3_thread_send`. In round 1 on code tasks, dispatch the Correctness and Design
  reviewers in parallel (both read-only, `role: "review"`, `isolation: "shared"`) and
  wait for both before merging findings.
- A delegate starts with no history. Its brief is all it knows, so every brief names the
  **Task document path** and the **Feature document path**, plus what the stage needs.
  The brief templates are in `references/delegate-briefs.md` — **read it before Step 2.**
- No delegate commits, pushes, or moves the Task document. Those belong to Step 8.

## Loading a skill

Invoke each skill with the `Skill` tool, by name. If the harness has no `Skill` tool,
read `~/.claude/skills/<skill-name>/SKILL.md` (or the project's
`.claude/skills/<skill-name>/SKILL.md`) and follow it directly.

## Workflow

### Step 0 — Run in a dedicated thread

Each task gets its own top-level thread on the runner model, so its history, delegates,
and verdict conversation stay together and do not crowd another session.

- **This invocation opened the thread** (it is the thread's first request, or the thread
  was launched for this task): you are the runner. Continue to Step 1. A running thread
  cannot switch its own model, so if this thread's model differs from the resolved
  runner model, keep going and note the difference in the closing report.
- **Otherwise** (invoked mid-conversation, or from a hub thread): resolve the runner
  model (the strategic tier, or a `runner` override — see "Resolving each stage's
  model"), then launch the runner thread with `t3_thread_launch`:
  - `modelSelection`: the runner model, e.g.
    `{ instanceId: "claudeAgent", model: "claude-opus-5-6", options: { effort: "high" } }`.
  - `title`: `<Task identifier> — <task title>`.
  - Workspace: the same project. If the Feature work is happening in a worktree, bind it
    with `workspaceStrategy: { type: "existing_worktree", worktreePath: <path> }`;
    otherwise omit `workspaceStrategy` so it uses the project root.
  - `message`: `Use the task-runner skill. Feature: <path>. Task: <identifier>.` plus the
    review rounds, verdict flag, strategic and tactical models, and stage overrides the
    operator gave, in the operator's own words. Pass only what the operator gave; the new
    thread applies the defaults itself (1 review round, default tier models).

  Reply with the new thread's `link` and stop. Do not run the stages here as well.

### Step 1 — Preflight

1. Load `documentation-management` for the project's Task lifecycle directories
   (usually `documentation/Tasks/current/` and `documentation/Tasks/done/`) and its tick
   conventions.
2. Read the Feature document in full. Find the task entry and confirm it is not already
   marked done. If it already links a Task document in `current/`, tell the operator and
   ask whether to reuse it (skip Step 2) or create a new one.
3. Record the git state — these values feed the review briefs and the commit:
   - `BRANCH` — `git branch --show-current`. This is the Feature work's branch.
   - `BASE` — `git rev-parse HEAD`.
   - `PREEXISTING` — `git status --porcelain`. Files already dirty before you start are
     not this task's work; reviewers ignore them and Step 8 does not stage them.
4. Call `orchestrator_capabilities`, resolve every stage's model (see "Resolving each
   stage's model"), validate each one (see Delegation rules), and show the operator the
   resolved table.

### Step 2 — Create the Task document

Dispatch the **creator** (`role: "design"`) with the *Create* brief. Wait for it.

Then read the Task document yourself — do not rely on the creator's summary. Confirm it
exists under the Tasks `current/` directory and extract:

- The Task document path (`TASK_DOC`).
- The goal, in two or three sentences.
- The technology stack: languages, frameworks, libraries, engines, databases, test and
  build tools — everything the Task touches, including technologies implied by the
  project configuration. `task-executor` loads skills from this list, so err toward
  including a technology you are unsure of.
- Its manual validation items and any item that asks for the operator's judgment.

On failure, stop (see Failure policy).

### Step 3 — Execute

Dispatch the **executor** (`role: "implementation"`) with the *Execute* brief. Wait for
its report. Keep the report — the first reviewer gets its summary.

On failure, stop.

### Step 4 — Review cycle (`REVIEW_ROUNDS` rounds at most, default 1) + conditional Final Verification

`REVIEW_ROUNDS` is the number the operator gave at invocation, or 1 when they gave none.
Track `lastRoundFixed = false`.

For `round` = 1 … `REVIEW_ROUNDS`:

1. **Review.**
   - **Round 1 — Specialist review:**
     - If the task changes source, test, or script code, dispatch **two** new read-only
       reviewers in parallel (`role: "review"`), both reviewing the same `BASE..HEAD`
       diff (and untracked files):
       1. **Correctness reviewer** (*Review — Correctness* brief): bugs, edge cases,
          missed requirements, test quality, and Task document accuracy.
       2. **Design reviewer** (*Review — Design* brief): evaluates the implementation
          against `solid-deep-design` (SRP, OCP, LSP, ISP, DIP, module depth, Deletion
          Test, seam discipline, and locality).
     - Wait for both reviewers. Merge and deduplicate their findings into one numbered
       list split into **Correctness findings** and **Design findings**. If both
       reviewers flagged the same underlying issue, keep it once at the higher severity.
     - For pure documentation or configuration tasks with no source/test/script code,
       dispatch only the Correctness reviewer.
   - **Rounds 2 … `REVIEW_ROUNDS` — Follow-up review:**
     - Dispatch a single new read-only reviewer (`role: "review"`) with the *Review —
       Verification* brief (`MODE: follow-up`), giving it all earlier rounds' findings
       (Correctness and Design), fixes, and objections. It verifies prior fixes, catches
       regressions introduced by fixes or refactors, and only raises new design findings
       if a fix itself introduced a severe structural flaw.
2. **Decide.**
   - `NO ISSUES`, or only findings marked `nit` → `lastRoundFixed = false` and the cycle
     ends early. Keep the nits for the closing report.
   - Any `blocking` or `should-fix` finding → continue to the fix.
3. **Fix.** Dispatch a new **fixer** (`role: "implementation"`) with the *Fix* brief,
   passing the `blocking` and `should-fix` findings verbatim (grouped into Correctness
   and Design). The fixer locks down correctness and interface-level tests first, then
   applies design refactors while keeping tests green. It reports, per finding, `fixed`
   or `not fixed` with the reason; an objection backed by evidence counts as `not fixed`.
   Set `lastRoundFixed = true`.
4. Record the round: Correctness findings, Design findings, what was fixed, objections.
5. If `round` equals `REVIEW_ROUNDS`, exit the loop and proceed to the Final Verification
   pass below. Otherwise start the next round.

**Final Verification Pass (conditional, read-only):**

- If `lastRoundFixed` is `false` (the loop exited on `NO ISSUES` or `nit`-only, so no
  code changed after the last review), **skip** this pass and note that in the report.
- If `lastRoundFixed` is `true`, dispatch one new read-only reviewer (`role: "review"`)
  with the *Review — Verification* brief (`MODE: final`), passing the last round's
  findings, the fixer's report, and its objections.
- Scope is strictly verification: confirm the last fixer resolved its findings and
  introduced **no `blocking` regressions or broken invariants**. New design refactors,
  new `should-fix` polish, and `nit`s are forbidden on this pass.
- If it returns `NO ISSUES` → continue to Step 5.
- If it returns any `blocking` finding (a regression or an unfixed blocking issue) →
  record it as an unresolved verification finding; **do not** run another open-ended
  review cycle, and **do not** close silently. Carry it to Step 8's pre-close check,
  which stops and asks the operator whether to run one targeted bugfix + re-verify or
  leave the task open in `current/`.

### Step 5 — Manual validations

Re-read `TASK_DOC`. If its manual validation section (`Manual Validation`, `Manual
Completion Criteria`, `Human Verification`, or similar) has items an agent can carry out
— running the app or editor, exercising a flow, checking logs or output — dispatch the
**manual validator** (`role: "test"`) with the *Manual validation* brief.

Items that ask whether something *looks* or *feels* right are the operator's call; leave
them to Step 7.

The validator ticks only items that passed with evidence. A failed item stays unticked;
it is not fixed here. If there are no agent-checkable items, skip this step and say so in
the report.

### Step 6 — Decide whether the operator's verdict is needed

The verdict is needed when the operator said so at invocation, or when the Task document
has items that require human judgment of behaviour or appearance (game feel, animation,
visual layout, UX). If the operator said `no`, skip Step 7 even when the Task has such
items, and list them as unticked in the closing report.

### Step 7 — Verdict videos (only when needed)

1. Dispatch the **video recorder** (`role: "test"`) with the *Record videos* brief. It
   records short videos of each behaviour the operator must judge — for Unity projects,
   the Unity Editor in Play Mode via `unity-mcp-skill`; for web apps, the browser preview
   recording tools — and saves them **outside the repository**, under
   `${TMPDIR:-/tmp}/task-runner/<task-slug>/`.
2. Show the operator each video inline (Markdown image syntax with the absolute path),
   what it demonstrates, and which Task item it covers. Ask for the verdict in plain text
   and **wait**.
3. Approved items get ticked in Step 8. On rejection, do not close. Report the
   operator's notes and ask whether to run a fixer delegate with that feedback and record
   again, or to leave the task open in `current/`.

### Step 8 — Close

1. **Pre-close check.** List every item in `TASK_DOC` that will stay unticked:
   unfinished criteria, failed manual checks, skipped verdict items, `not fixed`
   findings, and any `blocking` findings from the Final Verification pass. If the list
   is not empty, tell the operator and wait for their go-ahead before moving anything.
2. **Tick the Task document.** Tick each completion criterion now verified, each manual
   item that passed, and each verdict item the operator approved. Leave everything else
   unticked. If findings, objections, or Final Verification issues remain open, record
   them under `## Post-Review Notes`.
3. **Move the Task document** from the Tasks `current/` directory to `done/`, following
   `documentation-management`. Use `git mv` when the file is tracked so history follows
   it. Update any links to the old path in the Feature document and elsewhere.
4. **Tick the Feature document.** Mark the task entry done in the Feature's own style,
   link it to the Task document's new path, and tick any Feature-level criteria this task
   fully satisfies. Do not tick a Feature item that is only partly done, and do not
   rewrite unrelated sections.
5. **Commit** on `BRANCH`:
   - Stage explicitly: the files changed since `BASE`, the moved Task document, and the
     Feature document. Do not stage anything in `PREEXISTING` unless the task changed it,
     and never stage the verdict videos. No `git add -A`.
   - If `BRANCH` is the repository's default branch, confirm with the operator first that
     the Feature work really lives there.
   - Message: a subject naming the task (`<Task identifier>: <task title>`), a body with
     a short summary of what changed and the review outcome, and the attribution line the
     harness gives for commits.
   - Do not push.

### Step 9 — Report

Return:

1. Task document path (now in `done/`) and the commit SHA on `BRANCH`.
2. The resolved model table: each stage's model and effort, and where it came from.
   Note it if the runner ran on a different model than the one resolved.
3. What was implemented, in two or three sentences.
4. Review rounds: how many were allowed (and whether that was the default of 1), how
   many ran, and for each round the finding count split by Correctness vs. Design and by
   severity, plus what was fixed. State the Final Verification pass outcome: `NO ISSUES`,
   skipped (no fixer ran last), or `blocking` regressions surfaced.
5. Manual validations: passed / failed / not run, per item.
6. Operator verdict, when one was requested.
7. Everything left unticked, open findings, objections, and executor deviations.

## Failure policy

Stop, leave the Task document where it is, commit nothing, and report what finished and
what did not, when:

- A stage model is unavailable, or `delegate_task` is not available in this harness.
- The creator does not produce a Task document.
- The executor, a fixer, the manual validator, or the recorder fails or returns no
  report.
- A delegate commits, pushes, or moves the Task document anyway — report it and let the
  operator decide what to keep.

A delegate that finishes but reports partial work is not a failure; carry its gaps
forward to the review, the pre-close check, and the report.

## Execution notes

- **One task per run.** Never start a second task from here.
- **You orchestrate; delegates do the work.** You read documents, run git, tick
  checkboxes, move the Task document, and commit. Code, Task authoring, reviews, fixes,
  validations, and recordings go to delegates.
- **Read the documents yourself between stages.** The Task document is the source of
  truth, not a delegate's summary.
- **Never tick on a guess.** Ticks need evidence: a passing check, a validator's
  evidence, or the operator's verdict.
- **`task-executor` never moves Task documents;** the move happens only in Step 8.
