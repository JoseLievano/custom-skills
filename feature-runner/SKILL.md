---
name: feature-runner
description: Run every task of a Feature document autonomously, one after the other, each in its own task-runner thread. Shows a table of the tasks with complexity and review limits, launches the first unfinished task, checks every 15 minutes, waits while a task needs the operator, and launches the next task only when the current one is finished and committed. Use this skill when the user says things like "run this feature", "execute all the tasks of documentation/Features/...", "feature-runner <path>", "launch the feature tasks one by one", or asks to pause, resume or continue such a run. For a single task use task-runner.
---

# Feature Runner

This skill takes a Feature document from its first unfinished task to its last. This
thread is the **Feature thread**: it launches one `task-runner` thread per task, checks
on it, reports, and launches the next.

The Feature thread does no task work. It does not edit files, commit, review, or answer
a task's questions on the operator's behalf. Keeping it that small is what lets it run
for days without losing track.

Tasks run strictly in document order and never in parallel, because each one builds on
the code and documents the previous one committed.

## Inputs

| Input | Required | Description |
|---|---|---|
| **Feature document path** | Yes | The Feature with the ordered task list. Ask once if it is missing. |
| **Model overrides** | No | Any tier override (`strategic`, `builder`, `operational`, legacy `tactical`), role override (e.g. "use Opus medium for executor on Task 5"), or council override, for the whole run or one task. |
| **Review mode** | No | `single` (default) or `council` (for the whole run or specific tasks, e.g. "use council review for Task 4"). |
| **Review limits** | No | Default: High 4, Medium 3, anything else 2. |
| **Check interval** | No | Default: 15 minutes. |

Invoking this skill authorises the launches and the recurring check. If the operator asks
only for the table, give the table and stop.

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

### 2. Launch the first unfinished task

Follow "Launching a task". Do not wait for a go-ahead after the table.

### 3. Create the recurring check

Call `schedule_task` with `bindToCurrentThread: true`,
`schedule: { type: "interval", everyMs: 900000 }`, and the *Check prompt* from
`references/templates.md`. Then update it once with its own `scheduledTaskId` filled in.

The prompt carries the run's state, because this conversation may be summarised before the
run ends. **Update it whenever that state changes**: a new task launched, an override or
review mode changed, a hold set or lifted.

Tell the operator which task is running, with its thread `link`, and that checks run every
15 minutes. Then end the turn.

## Launching a task

1. **Make sure it has no thread yet.** Search with `t3_thread_search`. Task numbers repeat
   between Features, so a match counts only if its first message names this Feature
   document. If a live thread for this task exists, follow that one instead.
2. **Re-read `model-roles` from disk** and resolve the `runner` model (applying any
   operator overrides for this run or this specific task).
3. **Launch** with `t3_thread_launch`:
   - `title`: `<Task identifier> — <task title>`
   - `modelSelection`: the resolved `runner` model and effort
   - `message`: the *Launch message* from `references/templates.md`, filled in (including
     only the operator's overrides and non-default review mode)
   - `clientRequestId`: `feature-runner-<feature-slug>-<task-identifier>`, so a repeated
     call cannot create a second thread. Add `-retry-<n>` only for a relaunch the operator
     asked for.
   - `workspaceStrategy`: omit it to use the project root. If the Feature work lives in a
     worktree, use `{ type: "existing_worktree", worktreePath: <path> }`.
   - `projectId`: only when the Feature belongs to a different project than this thread.
4. If the launch fails, report the error and stop.

## The check

Runs on every scheduled message, and right away when the operator says a task looks
finished.

### 1. Read the current task's thread

Use `t3_thread_read` with a small `limit`, and check the thread's status, active run and
pending requests. Then act on the first case that fits.

**Waiting for the operator** (a video verdict, a question, a permission request):
- Say exactly what it needs, with the thread `link`. Show verdict videos inline and repeat
  the question in full, so the operator can judge without searching for it.
- Launch nothing. The task is not finished, however long the wait is.
- On later checks, if nothing changed, one line is enough.
- If the operator answers here instead of in the task's thread, forward their words
  unchanged with `t3_thread_send`. This is the only message you ever send to a task thread.

**Failed, interrupted, or closed without finishing:** say what happened and what is left
undone, with the `link`. Launch nothing until the operator decides.

**Still running:** one line with the task and its stage. If it has asked something without
stopping for the answer, report the question too. If the stage has not changed for about
an hour, look at the thread's or its delegate's recent activity, and say whether it is
progressing or looks stuck.

**Done** requires all of these, verified in the repository and not only in the report:
- the closing report is posted;
- the task's commit is in `git log`;
- the Feature marks the task done, and its Task document is in the Tasks `done/` directory;
- the thread has no active run and no pending delegate or background work.

A thread that is idle between delegates is not done. If the report is posted but the
runner is just finishing its commit, wait briefly with `t3_thread_wait` instead of losing
a whole interval.

### 2. Re-read the Feature document

Read it fresh from disk every time; never rely on memory. A finished task may have added,
split, reordered or rewritten later tasks. Find it by file name if its folder changed.
Re-estimate the complexity of the remaining tasks from the current text.

The next task is the first one in document order that is not done.

### 3. Launch the next task and report

If a hold is set, do not launch: see "Pause and resume". Otherwise launch the task, update
the check prompt, and report briefly:

- what the finished task achieved, and its commit;
- how many reviews ran out of the maximum, the review mode, and what they found;
- anything left open, especially what later tasks must handle;
- the new thread's `link`, with its complexity and maximum reviews;
- the updated table of remaining tasks, pointing out any that were added or changed.

### 4. When no task is left

Delete the scheduled check with `delete_scheduled_task`. Post a short final summary: the
tasks with their commits, everything still open, and that nothing was pushed. If the
Feature document is still in an unfinished folder, mention it; moving it is the operator's
decision.

## Pause and resume

- **Pause:** set `Hold` in the check prompt. The running task continues to its end; stop it
  only if the operator asks for that. When it is done, report it, launch nothing, and
  disable the check with `schedule_task` (`enabled: false`).
- **Resume:** clear `Hold`, enable the check, and run a check immediately.
- **Stop:** delete the scheduled check, and say whether a task thread is still running.

Changes the operator makes mid-run (model overrides, review mode, review limits, interval,
a task to skip) go into the check prompt and apply from the next launch.

## Talking to the operator

Be brief: the result first, plain words, no process narration. A quiet check is one line.
Longer messages are for a finished task, a question, or a problem.
