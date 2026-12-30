# Templates

Fill in every `<placeholder>`. Finding threads and scheduled watchdogs see only this text,
so leave nothing for them to guess.

## Launch message

The `message` for `t3_thread_launch`. Always include `Supervisor thread:` and
`Scheduled task id:` so the solver can send event-driven callbacks. Include
`Finders override:` **only** when the user overrode the default council (otherwise
`bug-findings-solver` resolves `finders` fresh from `model-roles`). Include the
constraints line only if there are any.

```
Use the bug-findings-solver skill in automatic mode on one finding.

Mode: automatic. The user asked for this run: you decide, record, commit and settle without
asking them.
Supervisor thread: <bug-findings-runner threadId>
Scheduled task id: <scheduledTaskId>
Repository: <absolute path> (branch <branch>)
Bug Report: <absolute path>
Parent document: <absolute path>
Finding: <number>, "<title>" (<severity>)
Finders override: <user finder override or explicit list — omit if default>
Constraints from the user for this run: <list>

Reminders
- Use the finders' reports as material to define the two best solutions yourself. Do not
  just select one finder's solution. Investigate a little more before you decide.
- Record that the decision was made by the automatic process, not by the user.
- Commit on the current branch, even if it is the default branch. Never push.
- Work on this finding only. Do not move the Bug Report or tick its closing steps: the
  runner thread does that after the last finding.
- If you cannot decide responsibly, do not commit a guess. Leave the finding Pending, do not
  settle, send a `blocked` callback to the supervisor thread, and start your final message
  with "BLOCKED:" and the reason.
- Send a `done` callback to the supervisor thread right after committing and before
  settling.
- Be brief with the user. Give the finders all the context they need.
```

## Check prompt

The `prompt` for `schedule_task` (`freshSession: true`). It is the run's **single source
of truth** for state across fresh watchdog sessions and callbacks: rewrite the affected
lines with `schedule_task` and the `scheduledTaskId` immediately whenever something
changes. Store only user overrides — never freeze defaults from `model-roles`.

```
bug-findings-runner check. Follow "The check" in the bug-findings-runner skill. If the
skill's text is not in your context, load it with the Skill tool first. Do not start a new
run. Be brief.

Bug Report: <absolute path; find it by name if it moved>
Parent document: <absolute path; find it by name if it moved>
Repository: <absolute path>
Workspace: <project root | worktree path>
Supervisor thread: <bug-findings-runner threadId>
Current finding: <number | pending>, threadId <threadId | pending>
Solver override: <none | providerInstanceId/model@effort>
Finders override from the next launch on: <none | user finder override or explicit list>
Active interval: <20m (1200000) | custom (<ms>)>
Watchdog: <active | waiting (4h)>
Constraints from the user: <none | list>
Findings the user chose to skip: <none | list>
Notes to carry forward: <none | user instructions, open items for later findings>
Hold: <no | yes, after the current finding, and why>
Scheduled task id: <scheduledTaskId>
```

A finding the user chose to skip is treated as deferred: it is not launched, and the Bug
Report is not moved to `done` while it is open.

## Closing message

Sent when every finding is closed and the Bug Report has been moved.

```markdown
**All <N> findings are done, and the Bug Report has been moved to `done`.**

- Bug Report: [<name>](<new absolute path>)
- Updated document: [<name>](<absolute path>)
- Closing commit: `<sha>` (nothing was pushed). The backup watchdog is off.

| # | Finding | Decision | Decided by | Commit |
|---|---|---|---|---|
| 1 | <a few plain words> | <one short sentence> | You / Automatic | `<sha>` |

**Worth knowing:** <visible effects, accepted costs, what was not verified>

**Left for you:** <only if something is: decisions to read, unticked steps>
```
