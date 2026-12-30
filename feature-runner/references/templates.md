# Templates

Fill in every `<placeholder>`. Task threads and scheduled checks see only this text, so
leave nothing for them to guess.

## Launch message

The `message` for `t3_thread_launch`. Include the `Review mode:` and `Model overrides:`
lines **only** when the operator set non-default values (never pass frozen defaults from
`model-roles`).

```
Use the task-runner skill. Feature: <Feature document path>. Task: <Task identifier>.

This thread was launched for this task, so you are the runner.

Review rounds: <4, 3 or 2>
Review mode: <council | council(round N) | council(all) — include this line only when non-default>
Model overrides: <tier/role/council overrides — include this line only when operator set overrides>

The operator set the options above and the rules below. Where they differ from
`task-runner`, they win. Follow `task-runner` for all stage rules, review limits, and the
Final Verification pass.

How to work with the operator
- Be brief with the operator: be brilliant, be right, be gone. This applies only to
  messages to the operator. Give the agents you delegate to all the context they need.
- Work as autonomously as possible and decide for the operator. Ask only about
  architecture decisions you cannot settle yourself, or other very important decisions.
- Still wait for the operator's verdict when the result has to be judged by eye.
- If a Task document for this task already exists in the current directory, decide
  yourself whether to reuse it (still check the Contract Size Gate).
- At the pre-close check, close without asking when the open items are minor, and list
  them in the report. Ask when a requirement of the task is not met or Final Verification
  surfaces a blocking regression.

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
lines with `schedule_task` and the `scheduledTaskId` whenever something changes. Store
only operator overrides — never freeze defaults from `model-roles`.

```
feature-runner check. Follow "The check" in the feature-runner skill. If the skill's text
is not in your context, load it with the Skill tool first. Do not start a new run.

Feature document: <absolute path; find it by name if it moved>
Repository: <absolute path>
Workspace: <project root | worktree path>
Current task: <Task identifier>, threadId <threadId>
Model overrides: <none | operator tier/role/council overrides, including per-task>
Review mode: <single | council | council(round N) | council(all) | per-task list>
Review limits: High 4, Medium 3, anything else 2
Tasks the operator chose to skip: <none | list>
Hold: <no | yes, after the current task, and why>
Scheduled task id: <scheduledTaskId>
```
