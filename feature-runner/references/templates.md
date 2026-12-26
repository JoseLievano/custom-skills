# Templates

Fill in every `<placeholder>`. Task threads and scheduled checks see only this text, so
leave nothing for them to guess.

## Launch message

The `message` for `t3_thread_launch`. Include the stage overrides line only if there are
any.

```
Use the task-runner skill. Feature: <Feature document path>. Task: <Task identifier>.

This thread was launched for this task, so you are the runner.

Review rounds: <4, 3 or 2>
Strategic model: <providerInstanceId/model@effort>
Tactical model: <providerInstanceId/model@effort>
Stage overrides: <stage=providerInstanceId/model@effort, ...>

The operator set the rules below for this run. Where they differ from the skill, they win.

How to work with the operator
- Be brief with the operator: be brilliant, be right, be gone. This applies only to
  messages to the operator. Give the agents you delegate to all the context they need.
- Work as autonomously as possible and decide for the operator. Ask only about
  architecture decisions you cannot settle yourself, or other very important decisions.
- Still wait for the operator's verdict when the result has to be judged by eye.
- If a Task document for this task already exists in the current directory, decide
  yourself whether to reuse it.
- At the pre-close check, close without asking when the open items are minor, and list
  them in the report. Ask when a requirement of the task is not met.

Reviews
- The number of review rounds is a maximum, not a quota. Stop as soon as a review finds
  nothing, or only nits.
- After fixing a review's findings, run another round if the review found a real bug in
  the product code, or if the fixes changed product code. If the fixes touched only tests,
  comments or documents, check them yourself and stop.
- Do not under-review. If the last allowed round still calls for another one by that rule,
  keep going past the maximum. Ask the operator only if the extra rounds are not
  converging: two of them in a row still find real bugs, or the same bug keeps returning.

Regressions
- Before committing, the project's existing tests must have run on the final code, using
  the regression set the project defines if it has one. A delegate's run counts only if no
  code changed after it.
- A failure counts as known only if it was recorded before this task or also happens on
  the commit the task started from. Any other failure is a regression: have it fixed and
  reviewed before you commit.
- Name the known failures in the closing report.

Commits
- The operator has already approved committing to the current branch, even if it is the
  default branch. Do not ask again. Never push.
```

## Check prompt

The `prompt` for `schedule_task`. It is also the run's saved state: rewrite the affected
lines with `schedule_task` and the `scheduledTaskId` whenever something changes.

```
feature-runner check. Follow "The check" in the feature-runner skill. If the skill's text
is not in your context, load it with the Skill tool first. Do not start a new run.

Feature document: <absolute path; find it by name if it moved>
Repository: <absolute path>
Workspace: <project root | worktree path>
Current task: <Task identifier>, threadId <threadId>
Strategic model: <providerInstanceId/model@effort>
Tactical model: <providerInstanceId/model@effort>
Stage or per-task overrides: <none | list>
Review limits: High 4, Medium 3, anything else 2
Tasks the operator chose to skip: <none | list>
Hold: <no | yes, after the current task, and why>
Scheduled task id: <scheduledTaskId>
```
