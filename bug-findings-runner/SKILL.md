---
name: bug-findings-runner
description: Resolve every open finding of a Bug Report automatically, one after the other, each in its own bug-findings-solver thread that decides by itself, updates the Bug Report and the parent document, and commits. Shows a table of the findings, launches the first open one, checks every 5 minutes, launches the next only when the current one is recorded and committed, and at the end moves the Bug Report to done and notifies the user. Use this skill when the user says things like "resolve all the findings", "run the findings of this bug report", "bug-findings-runner <path>", "process the findings automatically", or asks to pause, resume, or change the finders of such a run. To decide a single finding, or to choose the solution yourself, use bug-findings-solver.
---

# Bug Findings Runner

This skill takes a Bug Report from its first open finding to its last, without asking the
user to choose. This thread is the **runner thread**: it launches one `bug-findings-solver`
thread per finding in automatic mode, checks on it, reports, launches the next, and closes
the Bug Report at the end.

The runner does not analyse findings, judge solutions, or edit the parent document. Its only
edits are the ones that close the Bug Report. Keeping it that small is what lets it run for
hours without losing track.

Findings run strictly one at a time, in the report's order, because each decision can change
the parent document and make a later finding different or obsolete.

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| **Bug Report path** | Yes | The report with the findings. Ask once if it is missing. |
| **Parent document path** | No | Inferred from the report. Ask once only if it is ambiguous. |
| **Finders** | No | Add, remove, or replace finder models, for the whole run or from one finding on. |
| **Solver override** | No | Optional override for the `solver` role (default resolved from `model-roles`). |
| **Check interval** | No | Default: 5 minutes. |
| **Extra constraints** | No | Anything the user wants every solution to respect. |

Invoking this skill authorises the launches, the recurring check, one commit per finding on
the current branch, and moving the Bug Report to `done` at the end. Nothing is ever pushed.
If the user asks only for the table, give the table and stop.

**Default solver and finders** live in the **`model-roles`** skill (`../model-roles/SKILL.md`).
Re-read `model-roles` from disk before each finding launch to resolve `solver` and `finders`
(`council`), apply any user overrides, and confirm with `orchestrator_capabilities` that
every resolved model and effort exists. If one does not, stop and say which. Never
substitute another model.

**Never freeze defaults into launch messages or the check prompt.** Pass only user
overrides so any update to `model-roles` takes effect automatically on the next finding.

T3 tools are deferred: load them with `ToolSearch` before the first use.

## Finding states

| State | Meaning |
|-------|---------|
| **Open** | Status Pending or missing, and an empty Decision. |
| **Closed** | A recorded Decision and a final status: `Done`, `Dismissed`, `Auto-resolved`, `Accepted`, or `Resolved`. |
| **Deferred** | The user postponed it. The runner skips it, but it is not closed. |

## Start

### 1. Read the report and show the table

Read the whole Bug Report and find its parent document. If the report has no findings, stop
and say so. If none is open, go to "When no open finding is left".

| # | Finding | Severity | Status |
|---|---|---|---|
| 1 | A few plain words | High | Done |
| 2 | A few plain words | High | Next |

Above the table, name the finders and the solver model in one line. Below it, say in one
line that the finding threads decide by themselves, and name any finding whose effect the
user will clearly see or that looks like a matter of taste or scope, so that they can take
it over with `bug-findings-solver` if they want to.

### 2. Launch the first open finding

Follow "Launching a finding". Do not wait for a go-ahead after the table.

### 3. Create the recurring check

Call `schedule_task` with `bindToCurrentThread: true`,
`schedule: { type: "interval", everyMs: 300000 }`, and the *Check prompt* from
`references/templates.md`. Then update it once with its own `scheduledTaskId` filled in.

The prompt carries the run's state, because this conversation may be summarised before the
run ends. **Update it whenever that state changes**: a new finding launched, the finders
changed, a hold set or lifted.

Tell the user which finding is running, with its thread `link`, and that checks run every 5
minutes. Then end the turn.

## Launching a finding

1. **Make sure it has no thread yet.** Search with `t3_thread_search`. Finding numbers repeat
   between reports, so a match counts only if its first message names this Bug Report. If a
   live thread for this finding exists, follow that one instead.
2. **Launch** with `t3_thread_launch`:
   - `title`: `<Report's short name> — Finding <N>: <a few plain words>`
   - `modelSelection`: the solver model and effort
   - `message`: the *Launch message* from `references/templates.md`, filled in
   - `clientRequestId`: `bug-findings-runner-<report-slug>-<N>`, so a repeated call cannot
     create a second thread. Add `-retry-<n>` only for a relaunch the user asked for.
   - `workspaceStrategy`: omit it to use the project root. If the documents live in a
     worktree, use `{ type: "existing_worktree", worktreePath: <path> }`.
   - `projectId`: only when the report belongs to a different project than this thread.
3. If the launch fails, report the error and pause the run.

Never have two finding threads unfinished at the same time.

## The check

Runs on every scheduled message, and right away when the user says a finding looks finished.

### 1. Read the current finding's thread

Use `t3_thread_read` with a small `limit`, and look at its status, last message, active run
and pending requests. Then act on the first case that fits.

**Blocked, failed, interrupted, or ended without a decision or a commit:** launch nothing.
Say in one or two sentences what is wrong and what `git status` shows as left over, with the
`link`, and pause the run (`schedule_task`, `enabled: false`). The user decides whether to
answer in that thread, relaunch it, or skip the finding.

**Waiting for the user** (a permission request or a question): say exactly what it needs,
with the `link`. Launch nothing. If the user answers here, forward their words unchanged with
`t3_thread_send`; that is the only message you ever send to a finding thread.

**Still running, or waiting for its finders:** one line, such as "Finding 4: two of three
finder reports are in." A thread whose turn has ended while its finders still run is waiting,
not finished. If nothing has moved for about 15 minutes, look at the finders' recent activity
and say whether they are progressing or look stuck.

**Finished** requires all of these, verified in the repository and not only in the message:
- the finding's Decision is filled and its status is no longer Pending;
- the commit is in `git log`, and `git status` shows no leftover changes to the Bug Report or
  the parent document;
- the thread has no active run and no running finder.

If the decision is recorded but the solver is just finishing its commit, wait briefly with
`t3_thread_wait` instead of losing a whole interval. If the thread did not settle itself,
settle it with `t3_thread_organize`.

### 2. Re-read the Bug Report

Read it fresh from disk every time; never rely on memory. The next finding is the first open
one in the report's order.

### 3. Launch the next one and report

If a hold is set, do not launch: see "Pause, resume, and changes". Otherwise launch it, update
the check prompt, and report in a few lines:

- what was decided for the finished finding, in plain words, and its commit;
- anything the user should know, such as a visible effect, an accepted cost, or a finder that
  did not report;
- the new thread's `link`.

## When no open finding is left

First check every finding in the report.

**All findings are closed → close the report.** The user has already approved this, so do not
ask, not even where `documentation-management` says to ask before a move.

1. **Check the result:** every finding has a Decision and a final status, every link in the
   parent document resolves, and its decisions do not contradict each other. If something is
   wrong, do not move the report. Say what is wrong and stop there.
2. **Complete the report:** tick the closing steps that are really done, and add a closing
   note with the date, how many findings were decided by the user and how many by the
   automatic process, and what was not verified. Leave unticked anything only the user can
   do, such as reading the decisions, and mention it.
3. **Move the Bug Report** to the `done` folder that `documentation-management` defines for
   bugs, with `git mv` when it is tracked. Update links to the old path in the other
   documents, and the Memory Bank if it points to the report.
4. **Commit** only those files, by name:
   `<Parent document's short name>: Close the review report, all <N> findings decided`.
   Do not push.
5. **Delete the scheduled check** with `delete_scheduled_task`.
6. **Notify the user** with the *Closing message* from `references/templates.md`. It must say
   clearly that all findings are done **and** that the Bug Report was moved to `done`, with
   its new path.

**Some findings are deferred → do not move the report.** Delete the scheduled check, show the
decisions table, and say clearly that the report stays where it is, and which findings keep
it open.

Do not move the parent document or start its tasks. That is the user's decision.

## Pause, resume, and changes

- **Pause:** set `Hold` in the check prompt. The running finding continues to its end; stop
  it only if the user asks for that. When it is done, report it, launch nothing, and disable
  the check (`enabled: false`).
- **Resume:** clear `Hold`, enable the check, and run a check immediately.
- **Stop:** delete the scheduled check, and say whether a finding thread is still running.
- **Change the finders:** any number, one or more. Validate the resulting list against
  `orchestrator_capabilities`, store the override as the user gave it (e.g., `add <model>`,
  `without <model>`, or an explicit list only if they gave one) in the check prompt, and
  say from which finding it applies. A running finding keeps the finders it started with.
- **The user wants to decide a finding themselves:** set `Hold`, and suggest
  `bug-findings-solver` in manual mode for it. Resume when it is recorded and committed.

Other changes (solver model, interval, constraints, a finding to skip) also go into the check
prompt and apply from the next launch.

## Talking to the user

Be brief: the result first, plain words, no process narration. A quiet check is one line. Say
what a finding is about, not only its number.
