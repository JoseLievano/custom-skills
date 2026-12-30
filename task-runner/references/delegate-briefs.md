# Delegate Briefs

Fill in every `[PLACEHOLDER]` before dispatching. A delegate sees only its brief, so do
not leave a placeholder for it to guess. Every brief names the Task document and the
Feature document. Delegates do **not** load `model-roles`.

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

`role: "design"` · resolved `creator` model

```
Invoke the `task-creator` skill with the Skill tool and follow it end to end.
If no Skill tool is available, read ~/.agents/skills/task-creator/SKILL.md
(or ~/.claude/skills/task-creator/SKILL.md) and follow it directly.

Parent Feature document: [FEATURE_PATH]
Task to create: [TASK_IDENTIFIER] — [TASK_TITLE]

Context:
[ONE OR TWO SENTENCES: what this task does in the Feature, and which earlier tasks are
already done and committed]

Hard contract rules (checked by `scripts/check-task-contract.py` after you return):
- Write a complete, lean treasure-map contract, NOT an implementation dump.
- Never hard-cut real requirements, exact rule values, or edge cases, and never split the
  Task document — total prose/table length is not hard-capped (soft warning only above
  ~600 lines for repetition).
- Code-dump limits (excluding Mermaid): no single fenced block > 40 lines, total fenced
  code <= 120 lines (pure type/schema contracts can be waived by the runner; function
  bodies and full tests cannot).
- Non-waivable: `## Outcome` heading present, no unclosed fences, no `diff`/`patch` blocks,
  NEVER clone the repo, build the task in a temporary folder, run mutation tests, or paste
  function bodies, test files, or `git apply` diffs.
- Specify Goal, Parent Links, Constraints/Non-Goals, Deliverables, Contract (public
  interfaces/types/invariants/Module Depth for code, or asset specs for non-code work),
  Risks/Edge Cases, Acceptance Evidence, and an empty `## Outcome` section for the builder.

The Task document must be created in the project's Tasks current directory.

Report: the Task document path, its total and fenced-code line counts, a three-sentence
summary, and the findings task-reviewer patched.
```

---

## Execute

`role: "implementation"` · resolved `executor` model

```
Invoke the `task-executor` skill with the Skill tool and follow it end to end.
If no Skill tool is available, read ~/.agents/skills/task-executor/SKILL.md
(or ~/.claude/skills/task-executor/SKILL.md) and follow it directly.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]

Technology / tool stack list:
[TECH_STACK_LIST, one per line]

Task goal summary:
[GOAL]

Implement the task from the Task document's Contract:
- You own the internal module decomposition, implementation code/assets, and tests.
- Follow vertical TDD (test behaviour at the public interface) and `solid-deep-design`.
- If the Contract is ambiguous on a detail, check the linked Parent Feature section before
  deciding, and note any deviation in `## Outcome`.
- Validation, timeouts & mutation cap: run the task's validation commands and project
  checks. Wrap heavy test/build/lint commands with `timeout -k 10s <duration> <cmd>` when
  GNU `timeout` is available (calibrated to the repo's real runtime, with shell tool
  timeout set higher than the command timeout). Treat exit code `124` — or `137` when `-k`
  had to kill a hung process (note `137` can also indicate an OOM kill) — as TIMED OUT
  (never passing), and verify no leftover child processes from this run remain (never run
  broad `pkill` that could hit other threads). If mutation checking is useful on critical
  changed rules, run at most 5 targeted mutations and stop — never run unbounded mutation
  loops.
- Fill in the `## Outcome` section of the Task document in place (what was built, final
  deliverable paths, contract deviations) and tick verified automatic completion criteria.

Report as task-executor's Step 8 describes, including every file/asset you created or
modified.
```

---

## Review — Correctness

`role: "review"` · resolved `reviewer-correctness` model (single mode) or each `reviewer-council` model in parallel (council mode) · Round 1

```
You are reviewing work another agent just produced for correctness, contract compliance,
and tests/validation. Do not edit any file. Your output is a findings list for a separate
fixer agent. A separate Design reviewer is evaluating SOLID and deep-module quality in
parallel on code tasks, so keep your focus sharp on behaviour, edge cases, and tests.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: 1 of [REVIEW_ROUNDS] (Correctness)

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the workspace was the executor. Its report:
[REPORT SUMMARY]

Review against the Task document Contract and the Feature document for:
- Bugs: logic errors, wrong API usage, unhandled edge cases, races, null handling, broken
  invariants.
- Missed requirements or unrecorded contract deviations: Task deliverables, acceptance
  criteria, or Feature behaviour that are absent or wrong.
- Tests: missing edge cases, tests that do not check the behaviour they claim to, or
  tests coupled to internals rather than the public interface.
- Task document accuracy: criteria ticked that are not satisfied, or an inaccurate/missing
  `## Outcome` section.

Resource rule: do NOT run mutation-test campaigns or mutate source files during review.

Report a numbered list under `### Correctness findings`. Each finding has:
- Severity: `blocking` (wrong behaviour or missed requirement), `should-fix` (real
  problem, smaller impact), or `nit` (minor polish).
- Location: file:line (or deliverable path).
- Problem, and the concrete input or state where it goes wrong.
- Suggested fix.

If you find nothing at `blocking` or `should-fix` level and no nits, reply with exactly:
NO ISSUES
```

---

## Review — Design (`solid-deep-design`)

`role: "review"` · resolved `reviewer-design` model · Round 1 (code tasks only, in parallel with Correctness)

```
You are reviewing code another agent just wrote for architectural quality against the
`solid-deep-design` skill. Do not edit any file. Your output is a findings list for a
separate fixer agent. Correctness reviewer(s) are checking bugs and requirements in
parallel, so keep your focus sharp on module design, seams, and maintainability.

Invoke the `solid-deep-design` skill with the Skill tool (and read its
`references/deepening-strategies.md`). If no Skill tool is available, read
~/.agents/skills/solid-deep-design/SKILL.md (or ~/.claude/skills/solid-deep-design/SKILL.md)
and its `references/deepening-strategies.md` directly.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: 1 of [REVIEW_ROUNDS] (Design)

What to review: the changes since commit [BASE] on branch [BRANCH] — run
`git diff [BASE]` and `git status --porcelain`, and read untracked files. Ignore these
files, which were already modified before this task started:
[PREEXISTING, or "none"]

The last agent to touch the workspace was the executor. Its report:
[REPORT SUMMARY]

Review the new and modified modules against `solid-deep-design`:
- SRP & Cohesion: does each module have one reason to change, or is it mixing concerns?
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
- Do NOT flag essential runtime or ADR constraints (for example ES5 runtime targets,
  plain-JSON state contracts, or intentional YAGNI simplicity) as code smells.
- Do NOT run mutation-test campaigns during review.

Report a numbered list under `### Design findings`. Each finding has:
- Severity:
  - `blocking`: violates a hard architectural boundary or ADR.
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

`role: "review"` · resolved `reviewer-verify` model (or each `reviewer-council` model in parallel on council follow-up rounds; Final Verification always uses `reviewer-verify`) · Rounds 2..N (`MODE: follow-up`) and Final Verification Pass (`MODE: final`)

```
You are reviewing code after a fixer agent applied fixes and/or refactors. Do not edit
any file. Your output is a findings list (or `NO ISSUES`).

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Verification mode: [MODE: follow-up | final]
Review round: [ROUND of REVIEW_ROUNDS, or "Final Verification Pass"]

What to review: ONLY the prior findings below and the files modified since [BASE] on
branch [BRANCH] (`git diff [BASE]`, `git status --porcelain`). Do NOT re-audit unrelated
parts of the repository, and do NOT run mutation-test campaigns. Ignore these pre-existing
files:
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

`role: "implementation"` · resolved `fixer` model · a **new** delegate every round

```
Fix the review findings below. They came from reviewer(s) who read the code but did not
change it.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]
Review round: [ROUND] of [REVIEW_ROUNDS]

Technology / tool stack list:
[TECH_STACK_LIST]

[IF DESIGN FINDINGS ARE PRESENT]
Load the `solid-deep-design` skill with the Skill tool (or read
~/.agents/skills/solid-deep-design/SKILL.md and its `references/deepening-strategies.md`)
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
   typecheck, and build for the files you touched. Wrap heavy commands with
   `timeout -k 10s <duration> <cmd>` when GNU `timeout` is available (calibrated to the
   repo's real runtime, with shell tool timeout set higher than the command timeout). Treat
   exit code `124` — or `137` when `-k` had to kill a hung process (note `137` can also
   indicate an OOM kill) — as TIMED OUT (never passing), and verify no leftover child
   processes from this run remain (never run broad `pkill` that could hit other threads).
   Do NOT run mutation-test campaigns; verify fixes with targeted tests and the project
   suite. Update `## Outcome` or completion criteria in the Task document in place if a fix
   changed them.

Report:
- Per finding: `fixed` (what you changed, file:line) or `not fixed` (why, with evidence).
- Validation commands run and their results.
- Every file you modified.
```

---

## Manual validation

`role: "test"` · resolved `validator` model

```
Carry out the manual validation items listed below for this task. You are checking,
not fixing: do not modify source code.

Task document: [TASK_DOC]
Parent Feature document: [FEATURE_PATH]

Items to validate (from the Task document's manual validation section):
[ITEMS, VERBATIM]

Technology / tool stack list:
[TECH_STACK_LIST]

For each item, perform it for real — run the app or editor, drive the flow, read the
logs or output. Load the skill for the tool you need where one exists (for example
`unity-mcp-skill` for the Unity Editor). Capture concrete evidence for EVERY item: exact
commands and their output, log excerpts, or screenshot paths.

In the Task document, tick only the items that passed with verifiable evidence. Leave
failed items and items you could not perform unticked.

Report, per item: `passed` (concrete evidence), `failed` (what happened versus what was
expected), or `not performed` (why).
```

---

## Record videos

`role: "test"` · resolved `recorder` model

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
