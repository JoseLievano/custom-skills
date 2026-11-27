# Delegate Briefs

Fill in every `[PLACEHOLDER]` before dispatching. A delegate sees only its brief, so do
not leave a placeholder for it to guess. Every brief names the Task document and the
Feature document.

All briefs share this footer — append it to each one:

```
Rules for this run:
- Nobody can answer questions during this run. If a skill asks you to check with the
  user, make the most reasonable choice, continue, and say what you chose in your report.
- Do not commit, push, create branches, or move or rename the Task document.
- Do not revert or overwrite changes outside this task's scope.
- End with the report requested above. It is the only thing the runner sees.
```

---

## Create

`role: "design"` · creator model

```
Invoke the `task-creator` skill with the Skill tool and follow it end to end.
If no Skill tool is available, read ~/.claude/skills/task-creator/SKILL.md
(or .claude/skills/task-creator/SKILL.md in the project) and follow it directly.

Parent Feature document: [FEATURE_PATH]
Task to create: [TASK_IDENTIFIER] — [TASK_TITLE]

Context:
[ONE OR TWO SENTENCES: what this task does in the Feature, and which earlier tasks are
already done and committed]

The Task document must be created in the project's Tasks current directory.

Report: the Task document path, a three-sentence summary, the review status, and the
findings task-reviewer patched.
```

---

## Execute

`role: "implementation"` · executor model

```
Invoke the `task-executor` skill with the Skill tool and follow it end to end.
If no Skill tool is available, read ~/.claude/skills/task-executor/SKILL.md
(or .claude/skills/task-executor/SKILL.md in the project) and follow it directly.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]

Technology stack list:
[TECH_STACK_LIST, one per line]

Task goal summary:
[GOAL]

Implement the task, run its validations, review and patch your work, and update the
Task document's completion criteria in place.

Report as task-executor's Step 9 describes, including every file you created or
modified.
```

---

## Review

`role: "review"` · reviewer model · a **new** delegate every round

```
You are reviewing code another agent just wrote. Do not edit any file. Your output is a
findings list for a separate fixer agent.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: [ROUND] of [REVIEW_ROUNDS]

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the code was the [executor | round N-1 fixer]. Its report:
[REPORT SUMMARY]

[ROUNDS 2+ ONLY]
Earlier rounds — check each earlier finding was really fixed, and weigh the fixer's
objections before raising a finding again:
[PER ROUND: findings, fixed / not fixed, objections with evidence]

Review against the Task document and the Feature document for:
- Bugs: logic errors, wrong API usage, unhandled edge cases, races, null handling.
- Missed requirements: Task steps or Feature behaviour that are absent or wrong.
- Architecture: responsibilities in the wrong place, coupling, shallow abstractions.
- Tests: missing edge cases, tests that do not check the behaviour they claim to.
- Task document accuracy: criteria ticked that the code does not actually satisfy.

Report a numbered list. Each finding has:
- Severity: `blocking` (wrong behaviour or missed requirement), `should-fix` (real
  problem, smaller impact), or `nit` (style or polish).
- Location: file:line.
- Problem, and the concrete input or state where it goes wrong.
- Suggested fix.

If you find nothing at `blocking` or `should-fix` level and no nits, reply with exactly:
NO ISSUES
```

---

## Fix

`role: "implementation"` · fixer model · a **new** delegate every round

```
Fix the review findings below. They came from a reviewer who read the code but did
not change it.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: [ROUND] of [REVIEW_ROUNDS]

Technology stack list:
[TECH_STACK_LIST]

Findings:
[BLOCKING AND SHOULD-FIX FINDINGS, VERBATIM]

For each finding:
- Read the code at the location and confirm the problem before you change anything.
- Fix it within the Task's scope.
- If you believe the finding is wrong, do not change the code. Explain why, with
  evidence (code, test output, documentation).

Then re-run the Task document's validation commands and the project's tests, lint, and
build for the files you touched. If a fix changes whether a completion criterion is met,
update that criterion in the Task document in place.

Report:
- Per finding: `fixed` (what you changed, file:line) or `not fixed` (why, with evidence).
- Validation commands run and their results.
- Every file you modified.
```

---

## Manual validation

`role: "test"` · manual validator model

```
Carry out the manual validation items listed below for this task. You are checking,
not fixing: do not modify source code.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]

Items to validate (from the Task document's manual validation section):
[ITEMS, VERBATIM]

Technology stack list:
[TECH_STACK_LIST]

For each item, perform it for real — run the app or editor, drive the flow, read the
logs or output. Load the skill for the tool you need where one exists (for example
`unity-mcp-skill` for the Unity Editor). Capture evidence: commands and their output,
log excerpts, screenshot paths.

In the Task document, tick only the items that passed with evidence. Leave failed items
and items you could not perform unticked.

Report, per item: `passed` (evidence), `failed` (what happened versus what was
expected), or `not performed` (why).
```

---

## Record videos

`role: "test"` · video recorder model

```
Record short videos so the operator can judge this task's result by eye. You are
recording, not fixing: do not modify source code or tick anything in the Task document.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]

Behaviours to record (one video each):
[ITEM — WHAT THE OPERATOR NEEDS TO SEE, AND THE SETUP TO SHOW IT]

How to record: [e.g. "Unity Editor in Play Mode, via unity-mcp-skill" or "browser
preview recording tools"]. Load the skill for the tool where one exists.

Save every video under [VIDEO_DIR] (outside the repository). Keep each one short and
focused on the behaviour; set up the scene or page first so the clip starts where the
behaviour does.

Report, per behaviour: the absolute video path, the duration, what the clip shows, and
anything that went wrong while recording.
```
