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

## Review — Correctness

`role: "review"` · reviewer model · Round 1 (in parallel with Design on code tasks)

```
You are reviewing code another agent just wrote for correctness, requirements, and tests.
Do not edit any file. Your output is a findings list for a separate fixer agent. A
separate Design reviewer is evaluating SOLID and deep-module quality in parallel, so keep
your focus sharp on behaviour, edge cases, and tests.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: 1 of [REVIEW_ROUNDS] (Correctness)

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the code was the executor. Its report:
[REPORT SUMMARY]

Review against the Task document and the Feature document for:
- Bugs: logic errors, wrong API usage, unhandled edge cases, races, null handling.
- Missed requirements: Task steps or Feature behaviour that are absent or wrong.
- Tests: missing edge cases, tests that do not check the behaviour they claim to, or
  tests coupled to internals rather than the public interface.
- Task document accuracy: criteria ticked that the code does not actually satisfy.

Report a numbered list under `### Correctness findings`. Each finding has:
- Severity: `blocking` (wrong behaviour or missed requirement), `should-fix` (real
  problem, smaller impact), or `nit` (minor polish).
- Location: file:line.
- Problem, and the concrete input or state where it goes wrong.
- Suggested fix.

If you find nothing at `blocking` or `should-fix` level and no nits, reply with exactly:
NO ISSUES
```

---

## Review — Design (`solid-deep-design`)

`role: "review"` · reviewer model · Round 1 (code tasks only, in parallel with Correctness)

```
You are reviewing code another agent just wrote for architectural quality against the
`solid-deep-design` skill. Do not edit any file. Your output is a findings list for a
separate fixer agent. A separate Correctness reviewer is checking bugs and requirements
in parallel, so keep your focus sharp on module design, seams, and maintainability.

Invoke the `solid-deep-design` skill with the Skill tool (and read its
`references/deepening-strategies.md`). If no Skill tool is available, read
~/.claude/skills/solid-deep-design/SKILL.md and
~/.claude/skills/solid-deep-design/references/deepening-strategies.md directly.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: 1 of [REVIEW_ROUNDS] (Design)

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the code was the executor. Its report:
[REPORT SUMMARY]

Review the new and modified modules against `solid-deep-design`:
- SRP & Cohesion: does each module have one reason to change, or is it mixing concerns
  (e.g., validating a file AND acting as a shared utility for sibling modules, or mixing
  pure domain logic with infrastructure wiring)?
- Depth & Deletion Test: is each module's interface much smaller than its implementation?
  Flag shallow pass-throughs and bloated utility bags that scatter data clumps across
  callers.
- OCP & Locality: does adding the next sibling feature/file cause shotgun surgery or rely
  on hidden call-order (temporal) coupling between files? Are domain invariants enforced
  in production modules rather than only in tests?
- Seams, DIP & ISP: are internal/test-only seams kept off public interfaces? Are ports
  justified (two+ adapters) and narrow? Do dependencies point inward (Dependency Rule)?
- Duplication (Rule of Three) & Clean Code: repeated domain logic or lookup boilerplate,
  dishonest type interfaces, or long multi-responsibility functions.

Important rules:
- Structural findings do NOT need a concrete failing input — working code can still have
  real design flaws.
- If the Task document itself prescribed a shallow or tightly coupled internal layout,
  flag it as `should-fix` as long as refactoring preserves all external contracts, ADRs,
  and Feature requirements.
- Do NOT flag essential runtime or ADR constraints (for example ES5 runtime targets,
  plain-JSON state contracts, or intentional YAGNI simplicity) as code smells.

Report a numbered list under `### Design findings`. Each finding has:
- Severity:
  - `blocking`: violates a hard architectural boundary or ADR (e.g., Dependency Rule
    breach, forbidden cross-package import, forbidden in-memory state).
  - `should-fix`: real structural flaw within the Task's scope (shallow pass-through or
    utility bag, SRP split, hidden temporal coupling, leaked test-only internal seam,
    invariant checked only in tests, Rule-of-Three duplication).
  - `nit`: minor naming/readability polish or speculative future improvements (YAGNI).
- Principle violated (using `solid-deep-design` vocabulary).
- Location: file:line.
- Problem, and why it matters now or for upcoming tasks in the Feature.
- Scoped refactor (keeping external contracts and behaviour unchanged).

If you find nothing at `blocking` or `should-fix` level and no nits, reply with exactly:
NO ISSUES
```

---

## Review — Verification

`role: "review"` · reviewer model · Rounds 2..N (`MODE: follow-up`) and Final Verification Pass (`MODE: final`)

```
You are reviewing code after a fixer agent applied fixes and/or refactors. Do not edit
any file. Your output is a findings list (or `NO ISSUES`).

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Verification mode: [MODE: follow-up | final]
Review round: [ROUND of REVIEW_ROUNDS, or "Final Verification Pass"]

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the code was the round [PREV_ROUND] fixer. Its report:
[REPORT SUMMARY]

Earlier rounds — check each earlier finding was really fixed, and weigh the fixer's
objections before raising a finding again:
[PER ROUND: Correctness and Design findings, fixed / not fixed, objections with evidence]

[IF MODE = follow-up]
Verify:
- Every earlier Correctness and Design finding marked `fixed` is genuinely resolved.
- Fixer objections marked `not fixed` are evaluated fairly against the code and Feature.
- Fixes and refactors introduced no bugs, broken invariants, missing edge cases, or
  weakened tests.
- Only raise a new Design finding if the fixer's changes themselves introduced a severe
  structural regression — do not restart a redesign.

Report a numbered list with Severity (`blocking`, `should-fix`, `nit`), Location
(`file:line`), Problem, and Suggested fix. If nothing remains, reply with exactly:
NO ISSUES

[IF MODE = final]
This is the read-only Final Verification Pass after the last fixer. Verify ONLY:
- Every `blocking` and `should-fix` finding the last fixer marked `fixed` is genuinely
  resolved.
- The last fixer's edits and refactors introduced NO `blocking` regressions, logic bugs,
  broken invariants, or broken contracts/tests.

Do NOT raise new design refactors, new `should-fix` polish, or `nit`s on this pass.
Report ONLY `blocking` findings (unfixed blocking issues or regressions introduced by the
last fixer) as a numbered list with Location (`file:line`), Problem, concrete failing
input/state, and Suggested fix.

If no `blocking` issues remain, reply with exactly:
NO ISSUES
```

---

## Fix

`role: "implementation"` · fixer model · a **new** delegate every round

```
Fix the review findings below. They came from reviewer(s) who read the code but did not
change it.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: [ROUND] of [REVIEW_ROUNDS]

Technology stack list:
[TECH_STACK_LIST]

[IF DESIGN FINDINGS ARE PRESENT]
Load the `solid-deep-design` skill with the Skill tool (or read
~/.claude/skills/solid-deep-design/SKILL.md and its `references/deepening-strategies.md`)
before refactoring so your changes preserve module depth, seams, and SOLID structure.

Findings:
[BLOCKING AND SHOULD-FIX FINDINGS, VERBATIM, GROUPED INTO CORRECTNESS AND DESIGN]

Work in strict Red → Green → Refactor order:
1. Read the code at each location and confirm the problem before changing anything.
   If you believe a finding is wrong, do not change the code — explain why with evidence
   (code, test output, documentation, or ADR constraints).
2. Fix all Correctness findings and add or strengthen interface-level tests first. Run the
   relevant tests to confirm they are green before refactoring.
3. Apply Design findings (refactors) in small steps while keeping tests green, preserving
   all external contracts, ADRs, and Feature behaviour. Stay within the Task's scope.
4. Re-run the Task document's validation commands and the project's tests, lint,
   typecheck, and build for the files you touched. If a fix changes whether a completion
   criterion is met, update that criterion in the Task document in place.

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
