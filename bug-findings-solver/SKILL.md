---
name: bug-findings-solver
description: Resolve ONE decision-style finding of a Bug Report. Several finder agents on different models verify the finding and each propose a new solution; this thread then defines the two best solutions from their reports and recommends one. In manual mode (default) it explains both and asks the user in chat; in automatic mode it decides by itself. Then it patches the Bug Report and its parent Feature, Task, or other document, and commits. Use this skill when the user says things like "solve the next finding", "resolve finding 3 of this bug report", "bug-findings-solver <path>", or wants to decide a finding from a document, architecture, feature, or task review. The goal is to update the parent document, not to fix code. To resolve every finding of a report automatically, use bug-findings-runner.
---

# Bug Findings Solver

This skill takes **one** finding of a Bug Report from "Pending" to decided, recorded in
the documents, and committed. Then it stops.

You are the **solver**: you own the analysis, the two solutions, the document edits and
the commit. The **finders** are delegated, read-only agents on different models. They give
you evidence and ideas; they do not decide.

```
read → finders in parallel → check their claims → two best solutions → decision → record → commit
```

## Inputs

| Input | Required | Description |
|-------|----------|-------------|
| **Bug Report path** | Yes | The report with the findings. Ask once if it is missing. |
| **Finding** | No | A number or title. Default: the first open finding (see "Which finding"). |
| **Parent document path** | No | The Feature, Task, ADR, or doc that was reviewed. If missing, infer it from the report's parent or source fields, its links, or its title. Ask once only if several candidates are plausible. |
| **Mode** | No | `manual` (default) or `automatic`. |
| **Finders** | No | Add, remove, or replace finder models. See "Finders". |
| **Supervisor thread / Scheduled task id** | No | Passed automatically when launched by `bug-findings-runner`, so this thread can send event-driven callbacks (`done`, `blocked`, `needs-operator`, `resumed`). Omit for standalone runs. |

**Manual** means the user chooses the solution. **Automatic** means you choose it, without
asking. Use automatic only when the user or the launch message says so.

Work in the thread where the skill was invoked. If the user asks for a new thread, load
`model-roles` to resolve the `solver` model (or the model they name), launch a thread with
`t3_thread_launch`, pass on the inputs and the user's own words, reply with its `link`,
and stop.

## When not to use it

- The user wants the fix implemented in code.
- The report has no findings that need a decision.
- The user wants all findings resolved without choosing: use `bug-findings-runner`.

## Finders

Load the **`model-roles`** skill and resolve the **`finders`** role (the `council` model
list), applying any user overrides (`"add <model>"`, `"without <model>"`, or an explicit
list) according to `model-roles`. Validate every resolved model and effort with
`orchestrator_capabilities` once per thread, and map them to `delegate_task` using the
option IDs `orchestrator_capabilities` reports.

**When a finder is unavailable or fails.** Never replace it with another model. Start the
same one once more. If it fails again:

- **Enough reports** means at least two, or the only one if a single finder was configured.
- With enough reports, continue and say in the final message which finder is missing.
- Without enough, manual mode asks the user how to go on; automatic mode stops as BLOCKED.

## Skills to load

| Priority | Skill | Purpose |
|----------|-------|---------|
| BLOCKER | `model-roles` | Resolve the `solver` and `finders` (`council`) models and effort mapping. |
| BLOCKER | `documentation-management` | Document structures, statuses and folders. |
| BLOCKER | `solid-deep-design` | Judging architecture, module depth, seams and overengineering. |
| REQUIRED | `memory-bank` | Project context from `documentation/Memory/`. |
| REQUIRED | `glossary-management` | The project's own terms. |
| REQUIRED | `doc-exploration` | Related ADRs, docs, features and tasks. |
| REQUIRED | `find-docs` | Current library, API or CLI documentation, when the finding depends on it. |

If a BLOCKER is unavailable, or the project has no initialized documentation system, stop
and say so. If a REQUIRED one is unavailable, manual mode asks whether to continue;
automatic mode continues and names it in the final message.

T3 tools are deferred: load them with `ToolSearch` before the first use. The finders need
`delegate_task`, because they run on several providers. If it does not exist in this
harness, stop and say so. Do not fall back to native subagents.

## Supervisor Callbacks (Only When Launched by `bug-findings-runner`)

If the launch message provided `Supervisor thread: <supervisorId>` and
`Scheduled task id: <scheduledTaskId>`, notify the supervisor immediately via
`t3_thread_send` (skip this section entirely on standalone runs):

- `threadId`: `<supervisorId>`
- `mode`: `"queue"` (never `"auto"` or `"steer"`)
- `freshContext`: `true`
- `clientRequestId`: `callback-<report-slug>-finding-<N>-<event>-<seq>` with incrementing
  `<seq>` starting at `1` on every callback this thread sends.
- `message`:
  `Load the bug-findings-runner skill, call list_scheduled_tasks with scheduledTaskId "<scheduledTaskId>" to read the current run state, and run one check. Event: <event> for Finding <N> (<one-line summary>).`

Events:
1. **`done`** — right after Step 7 commits and **before** settling (Step 8).
2. **`blocked`** — **in automatic mode, ANY stop before Step 7's commit** (missing or
   ambiguous model, unavailable `BLOCKER` skill or missing `delegate_task`, finder edited
   files, fewer than 2 finder reports, or unable to decide responsibly) is `BLOCKED:`: undo
   any document edits, send `blocked`, do **not** settle, start your final message with
   `BLOCKED:` and the reason, and end the turn.
3. **`needs-operator`** — right before ending your turn whenever pausing for user input.
4. **`resumed`** — on the first turn after the user replies directly in this thread.

If `t3_thread_send` fails, note the error in your final message and continue; the
supervisor's backup watchdog will still catch the state.

## Workflow

### 1. Read the documents

1. Load the skills and the project context.
2. Read the Bug Report and the parent document in full, fresh from disk, even if you read
   them before. Earlier decisions may have changed both.
3. Record the git state: branch, HEAD, and `git status --porcelain`.

**Which finding.** Without a number, take the first open one in the report's order. If the
report sets no order, go by severity: critical, high, moderate, low. A finding is **open**
while its status is Pending or missing and its Decision is empty. If the user names a
finding that is already decided, say what was decided and ask whether to reopen it.

If the finding has no Decision field, or the report has no summary table with a status per
finding, add only that missing piece.

**Is it still relevant?** If an earlier decision or a change in the parent document already
resolved it, skip the finders and the decision. In manual mode, tell the user why and get
their agreement first. Then record it as `Dismissed` (or `Auto-resolved`, if the report uses
that status) with the reason, and go to step 6.

### 2. Collect the constraints

A solution that breaks an earlier decision is worthless, so list the limits before anyone
looks for solutions:

- decisions the user made, in the parent document and in earlier findings;
- decisions on earlier findings that touch this one;
- accepted ADRs, and scope limits in the parent document;
- limits the user or the launch message gave for this run.

Also list what the finding touches: sections of the parent document, targets or criteria,
other findings, and the code files where a finder should start.

### 3. Run the finders

Call `orchestrator_capabilities` once and check that every finder's model and effort exist.

Fill in the brief from `references/finder-brief.md` and start **all finders in parallel**
with `delegate_task`: `role: "research"`, `mode: "async"`, all with the **same** brief. Do
not tell them which solution you prefer, and do not show one finder's result to another.

Follow the `next` that the tool returns. While they run, read the code behind the finding
yourself, so that you can judge their reports. Do not poll them. If you have nothing left
to read, end the turn; their results wake this thread. Do not define solutions until every
finder has reported or finally failed.

Then compare `git status` with step 1. If a finder changed files, do not revert or commit
anything: tell the user in manual mode, or stop as BLOCKED in automatic mode.

### 4. Define the two best solutions

First **check the claims that matter**, in the code, the documents, or recorded data.
Finders contradict each other and are sometimes wrong, and so is the report. Investigate
further where the choice depends on something nobody has verified. In automatic mode this
matters most, because no one reviews your choice before it is committed.

Then define **two solutions yourself**. The reports and the listed solutions are material,
not a menu: combine, correct, or simplify them. Do not just pick two finders' proposals. A
solution may end up close to one of them when that really is the best, but only after you
have tested it against the others.

The two must be really different choices, both workable and both within the constraints. Do
not add a weak one to make the other look good.

Compare them in this order:

1. The best result for the user stories and end users.
2. Architecture, using `solid-deep-design`: responsibilities, seams, dependency direction,
   module depth, testability.
3. Fit with the current project and its documents.
4. Complexity and risk. Complexity is a cost, not a virtue.
5. No overengineering: prefer a simple local change when it fully solves the problem, and a
   new seam only where something really varies.
6. Long-term maintenance.

### 5. Decide

#### Manual mode

Explain both solutions in normal chat, using the template below, recommend one, and ask
which one the user wants. **Do not use a question tool.** Then end the turn. Edit nothing
until they answer.

```markdown
## Finding [N]: [title] ([severity])

**The problem:** [plain words, with one concrete scenario]

**What the report gets wrong or misses:** [only if something came up]

### A. [name] (recommended)
[How it works, in a few sentences.]
- **What you would notice:** [effect for the user or the implementer]
- **For:** ...
- **Against:** ...

### B. [name]
[Same structure.]

## Recommendation: A
[Two to four sentences: why it is better, and what would make B the right choice.]

**Which one do you want: A, B, or something else?**
```

- If they ask a question, answer it and ask for the decision again.
- If they propose something else, check it against the same criteria and constraints, say
  honestly if it has a problem, and confirm the final wording before recording it.
- They may also dismiss the finding or defer it.

#### Automatic mode

Decide which of the two is better. Do not ask the user.

If you cannot decide responsibly, stop as **BLOCKED**: for example, every good solution
breaks a decision the user made, there are not enough finder reports, or the choice is a
matter of taste or scope that only the user can settle. Do not record or commit a guess.
Leave the finding Pending, undo any edits you made to the documents, do not settle the
thread, send a `blocked` supervisor callback if supervised, and start the final message
with `BLOCKED:` and the reason.

### 6. Record the decision

Re-read both documents right before editing. Make small, targeted edits.

**Bug Report**, in the finding's Decision field, in proportion to its severity:

- status and date, and **who decided**: the user, or the automatic process the user asked
  for. Never present an automatic decision as the user's;
- what was decided, exactly enough to build from, and why;
- what the check showed, if it corrects the report;
- what was rejected and why, and the costs accepted;
- the effect on other findings, without deciding them;
- which parts of the parent document were patched.

Give the reasoning only. Do not mention which models or agents took part.

Then set the status in the summary table: `Done`, `Dismissed`, or `Deferred`, or the
report's own words for them.

**Parent document**, every part the decision affects:

- Feature: user stories, architecture, decisions, risks, steps, tests, task breakdown.
- Task: context, implementation details, validation, completion criteria.
- System doc or code explanation: only the affected explanation.
- Accepted ADRs are never edited. If the decision changes one, record that a superseding
  ADR is needed.
- Dismissed or deferred: leave the parent document unchanged, unless the user asks for a
  note.

**Verify.** Re-read the changed parts of both documents. The decision and the patches must
agree, no other section may still state the old rule, and links must resolve. Note later
findings that may now be obsolete, but do not process them.

### 7. Commit

**Commit every time a finding has been decided and recorded, in both modes.** Invoking this
skill authorises that commit on the current branch, even if it is the default branch. Never
push.

- Stage only the Bug Report, the parent document, and any other document you changed for
  this finding, by name. No `git add -A`.
- If one of them already had uncommitted changes or was untracked in step 1, it is committed
  whole. Say so in the final message.
- Subject: `<Parent document's short name>: Resolve review finding <N>, <short decision>`,
  or `Dismiss` / `Defer` instead of `Resolve`. Follow the repository's own commit style if
  it has one. Add the attribution line the harness gives.
- If the project is not a git repository, skip this and say so.

### 8. Finish

If supervised, send the **`done`** callback (see "Supervisor Callbacks") right after Step 7
commits and **before** settling.

Send a short final message: the problem, the two solutions, the decision and why, what
changes for the user, what was not verified, the effect on other findings, and the commit
hash.

- **Automatic mode (after `done` commit only — never on `BLOCKED:`):** then settle this
  thread with `t3_thread_organize` (`action: "settle"`).
- **Manual mode:** name the next open finding, but do not start it. If none is open, say
  that all findings are decided, and offer to close the Bug Report and move it to `done`.

Never move the Bug Report on your own. In an automatic run the runner does it.

## Writing to the user

Plain words, brief, and say what an ID means instead of only citing it. Separate what was
verified from what is calculated or expected.

## Limits

- One finding per run. Never start the next one.
- No code changes, unless the user explicitly changes the task to implementation.
- Finders never edit, commit, or ask the user anything.
