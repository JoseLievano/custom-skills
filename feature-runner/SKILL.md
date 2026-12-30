---
name: feature-runner
description: Run every task of a Feature document autonomously, one after the other, each in its own task-runner thread. Shows a table of the tasks with complexity and review limits, launches the first unfinished task with event-driven callbacks and a fresh-session backup watchdog, alerts immediately when a task needs the operator, and launches the next task only when the current one is finished and committed. Use this skill when the user says things like "run this feature", "execute all the tasks of documentation/Features/...", "feature-runner <path>", "launch the feature tasks one by one", or asks to pause, resume or continue such a run. For a single task use task-runner.
---

# Feature Runner

This skill takes a Feature document from its first unfinished task to its last. This
thread is the **Feature thread**: it launches one `task-runner` thread per task, reacts to
task callbacks (backed by a fresh-session watchdog), reports, and launches the next.

The Feature thread does no task work. It does not edit files, commit, review, or answer
a task's questions on the operator's behalf. Keeping it stateless and tiny — using
`freshSession: true` on the watchdog and `freshContext: true` on callbacks — lets it run
for days without context bloat.

Tasks run strictly in document order and never in parallel, because each one builds on
the code and documents the previous one committed.

## Inputs

| Input | Required | Description |
|---|---|---|
| **Feature document path** | Yes | The Feature with the ordered task list. Ask once if it is missing. |
| **Model overrides** | No | Any tier override (`strategic`, `builder`, `operational`, legacy `tactical`), role override (e.g. "use Opus medium for executor on Task 5"), or council override, for the whole run or one task. |
| **Review mode** | No | `single` (default) or `council` (for the whole run or specific tasks, e.g. "use council review for Task 4"). |
| **Review limits** | No | Default: High 4, Medium 3, anything else 2. |
| **Watchdog interval** | No | Backup check interval in case a task crashes or stalls on a permission prompt. Default: **45 minutes** (`2700000` ms); slows to **4 hours** (`14400000` ms) while waiting for the operator. |

Invoking this skill authorises the launches, event-driven callbacks, and the backup
watchdog. If the operator asks only for the table, give the table and stop.

**Default models and roles** live in the **`model-roles`** skill (`../model-roles/SKILL.md`).
Re-read `model-roles` from disk before each task launch to resolve the `runner` model for
`t3_thread_launch` and validate any operator overrides against `orchestrator_capabilities`.
If a requested model or effort does not exist, stop and say which. Never substitute another
model.

**Never freeze defaults into launch messages or the check prompt.** Pass only the
operator's overrides (model overrides and non-default review mode) so any update to
`model-roles` takes effect automatically on the next task launch.

T3 tools are deferred: load them with `ToolSearch` before the first use.

## Start

### 1. Read the Feature and show the table

Read the whole Feature document, including its implementation steps and task list. If it
has no ordered task list, stop and say so; do not invent one.

Show every task, including sub-tasks such as 4b, numbered as the Feature numbers them:

| Task | Description | Complexity | Max. reviews | Status |
|---|---|---|---|---|
| 1 | A few words | Low | 2 | Done |
| 2 | A few words | High | 4 | Next |

Above the table, state the active model setup (from `model-roles` plus any overrides) and
the review mode (`single` or `council`) in one line. Below it, name any tasks that will
probably need the operator (a verdict on videos, a decision the Feature reserves for
them).

**Complexity.** Use the Feature's own rating when it gives one. Otherwise judge from the
task text, and when torn between two levels take the higher:

- **High**: changes behaviour across several modules, introduces an architectural piece,
  or touches code where a mistake would be hard to see or would break other features.
- **Medium**: contained in one module, or a small change that forces wide re-testing.
- **Low**: documents, configuration, baselines, mechanical changes.

**Done** means the Feature marks the task done and its Task document, if linked, is in the
Tasks `done/` directory. Skip tasks the Feature marks as dropped or moved elsewhere.

### 2. Create the backup watchdog FIRST

Call `orchestrator_capabilities` once to get this thread's own ID (`parentThreadId`) and
validate models.

Create the watchdog scheduled task **before** launching the first task so its
`scheduledTaskId` can be passed to every task thread for callbacks:

- Call `schedule_task` with:
  - `bindToCurrentThread: true`
  - `freshSession: true`
  - `schedule: { type: "interval", everyMs: 2700000 }` (or the operator's interval)
  - `prompt`: the *Check prompt* from `references/templates.md` (`Supervisor thread: <parentThreadId>`,
    `Current task: pending, threadId pending`, `Active interval: 45m (2700000)` or operator's
    custom value, `Watchdog: active`, `Notes to carry forward: <none | operator instructions>`).
- Record the returned `scheduledTaskId`.

The stored Check prompt is the **single source of truth** for the run's state across fresh
sessions and callbacks. **Update it immediately whenever state changes:** a new task
launched, watchdog state or active interval changed, an override or review mode changed,
a note added, or a hold set or lifted. Always preserve `Notes to carry forward` on every
rewrite.

### 3. Launch the first unfinished task and update the watchdog

Follow "Launching a task" (passing this thread's `parentThreadId` and `scheduledTaskId` in
the launch message). Do not wait for a go-ahead after the table.

If the first launch fails (including model validation), delete the watchdog immediately
with `delete_scheduled_task` so no orphan watchdog remains, then report the error and stop.

Immediately update the scheduled task with `schedule_task` (`scheduledTaskId`) so the
Check prompt carries its own `scheduledTaskId` and the launched `Current task` +
`threadId`.

Tell the operator which task is running, with its thread `link`, that the task will wake
this thread on completion or operator-wait, and that the backup watchdog runs at the active
interval. Then end the turn.

## Launching a task

1. **Make sure it has no thread yet.** Search with `t3_thread_search`. Task numbers repeat
   between Features, so a match counts only if its first message names this Feature
   document. If a live thread for this task exists, follow that one instead.
2. **Re-read `model-roles` from disk** and resolve the `runner` model (applying any
   operator overrides for this run or this specific task).
3. **Launch** with `t3_thread_launch`:
   - `title`: `<Task identifier> — <task title>`
   - `modelSelection`: the resolved `runner` model and effort
   - `message`: the *Launch message* from `references/templates.md`, filled in — always
     including `Supervisor thread: <this threadId>` and `Scheduled task id: <scheduledTaskId>`,
     and including `Review mode:` / `Model overrides:` only when non-default
   - `clientRequestId`: `feature-runner-<feature-slug>-<task-identifier>`, so retries
     cannot create a duplicate thread. Add `-retry-<n>` only for a relaunch the operator
     asked for.
   - `workspaceStrategy`: omit it to use the project root. If the Feature work lives in a
     worktree, use `{ type: "existing_worktree", worktreePath: <path> }`.
   - `projectId`: only when the Feature belongs to a different project than this thread.
4. If the launch fails: on the first launch in Start, delete the watchdog with
   `delete_scheduled_task` and stop; on a later launch, pause the watchdog with
   `schedule_task` (`enabled: false`), report the error, and stop.

## The check

Runs on:
- a **callback** message from the current task (`done`, `needs-operator`, `resumed`, `failed`),
- a **scheduled watchdog** trigger (fresh session with the Check prompt already included), or
- a message from the operator (e.g., answering a question or saying a task looks finished).

### 0. Load current run state

- **Scheduled watchdog run:** the Check prompt is already in this turn's prompt — do **not**
  call `list_scheduled_tasks`.
- **Callback run or fresh operator turn** (when the Check prompt is not in your current
  session context): call `list_scheduled_tasks` **with `scheduledTaskId: <id>`** (an
  unfiltered call omits `prompt`). If `<id>` is not in the message, call
  `list_scheduled_tasks` once to find the task whose `boundThreadId` matches this thread,
  then call `list_scheduled_tasks` again with that `scheduledTaskId` to read its stored
  Check prompt.

### 1. Read the current task's thread

**If `Current task` is `pending`** (for example, a prior turn died between creating the
watchdog and recording the launched thread): search with `t3_thread_search` for a live
thread naming this Feature document. If found, adopt it in the Check prompt and continue
below; otherwise re-read the Feature document and launch the first unfinished task.

If this turn was triggered by a callback **other than `resumed`** (`done`, `needs-operator`,
`failed`), call `t3_thread_wait` first (repeating a few times if the child's turn is still
active, since `t3_thread_wait` caps at 45 s) so the child finishes posting its closing
report, question, or failure reason before you read it.

Then use `t3_thread_read` with a small `limit`, and check the thread's status, active run
and pending requests. Act on the first case that fits.

**Waiting for the operator** (a video verdict, a question, a permission request, or a
`needs-operator` callback):
- Say exactly what it needs, with the thread `link`. Show verdict videos inline and repeat
  the question in full, so the operator can judge without searching for it.
- Launch nothing. The task is not finished, however long the wait is.
- **Slow the watchdog** (do **not** disable it, in case the operator replies directly in
  the task thread and it later crashes): if `Watchdog` is not already `waiting (4h)`,
  update the scheduled task to `everyMs: 14400000` (4 hours) and set
  `Watchdog: waiting (4h)` in the Check prompt (preserving `Active interval`).
- On later 4-hour checks, if nothing changed, one line is enough.
- If the operator answers here instead of in the task's thread, forward their words
  unchanged with `t3_thread_send`, restore the watchdog to `Active interval` from the
  Check prompt, and set `Watchdog: active`. This is the only message you ever send to a
  task thread.

**Failed, interrupted, or closed without finishing** (or a `failed` callback): say what
happened and what is left undone, with the `link`. Slow the watchdog to `everyMs: 14400000`
(4 hours) and set `Watchdog: waiting (4h)` (preserving `Active interval`) so it does not
repeat the failure alert at full speed; a `resumed` callback or operator reply restores it.
Launch nothing until the operator decides.

**Still running** (including after a `resumed` callback):
- If `Watchdog` was `waiting (4h)` (for example, a `resumed` callback arrived because the
  operator replied directly in the task thread), restore the watchdog to `Active interval`
  from the Check prompt and set `Watchdog: active`.
- Post one line with the task and its stage. If it asked something without stopping for
  the answer, report the question too. If the stage has not changed for about an hour,
  inspect the thread's or its delegate's recent activity and say whether it is progressing
  or looks stuck.

**Done** requires all of these, verified in the repository and not only in the message:
- the closing report is posted;
- the task's commit is in `git log`;
- the Feature marks the task done, and its Task document is in the Tasks `done/` directory;
- the thread has no active run and no pending delegate or background work.

A thread that is idle between delegates is not done. If the report is posted but the
runner is just finishing its commit, wait briefly with `t3_thread_wait` instead of losing
a whole interval.

### 2. Re-read the Feature document

Read it fresh from disk every time a task finishes; never rely on memory. A finished task
may have added, reordered or rewritten later tasks. Find it by file name if its folder
changed. Re-estimate the complexity of the remaining tasks from the current text.

The next task is the first one in document order that is not done.

### 3. Launch the next task and report

If a hold is set, do not launch: see "Pause and resume". Otherwise:
1. Ensure the watchdog is set to `Active interval` from the Check prompt.
2. Launch the next task (passing `Supervisor thread` from the Check prompt and running
   `t3_thread_search` first so a simultaneous callback and watchdog tick can never
   double-launch).
3. Immediately update the Check prompt with the new `Current task`, `threadId`, and
   `Watchdog: active`, preserving `Active interval`, `Supervisor thread`, and
   `Notes to carry forward`.
4. Report briefly:
   - what the finished task achieved, and its commit;
   - how many reviews ran out of the maximum, the review mode, and what they found;
   - anything left open, especially what later tasks must handle;
   - the new thread's `link`, with its complexity and maximum reviews;
   - the updated table of remaining tasks, pointing out any that were added or changed.

### 4. When no task is left

Delete the scheduled watchdog with `delete_scheduled_task`. Post a short final summary:
the tasks with their commits, everything still open, and that nothing was pushed. If the
Feature document is still in an unfinished folder, mention it; moving it is the operator's
decision.

## Pause and resume

- **Pause:** set `Hold` in the check prompt. The running task continues to its end; stop it
  only if the operator asks for that. When it is done, report it, launch nothing, and
  disable the watchdog with `schedule_task` (`enabled: false`).
- **Resume:** clear `Hold`, re-enable the watchdog at `Active interval` (`Watchdog: active`),
  and run a check immediately.
- **Stop:** delete the scheduled watchdog, and say whether a task thread is still running.

Changes the operator makes mid-run (model overrides, review mode, review limits, active
interval, a task to skip, or notes for later tasks) go into the Check prompt (`Active interval`
/ `Notes to carry forward`, etc.) and apply from the next launch.

## Talking to the operator

Be brief: the result first, plain words, no process narration. A quiet check is one line.
Longer messages are for a finished task, a question, or a problem.
