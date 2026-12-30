---
name: task-executor
description: Execute an existing lean Task contract document end to end — design the internal structure, implement the code or non-code deliverables, write vertical TDD tests, run validations (with a capped mutation check when appropriate), self-review and patch issues, fill in the Task document's Outcome section, and update completion criteria in place.
---

# Task Executor

This skill takes a lean **Task contract document** (a treasure map specifying goal,
deliverables, public contract, invariants, edge cases, and acceptance evidence) and turns
it into working, verified deliverables. You own the internal implementation, tests,
self-review, patching, and recording `## Outcome` in the Task document.

The self-review in Step 6 is where confident mistakes get caught before external reviewers
see the diff — inspect every file or asset you created or modified with fresh eyes.

## Inputs

| Input | Required | Description |
|---|---|---|
| **Task document path** | Yes | Path to the Task `.md` contract document to execute. |
| **Technology / tool stack** | Yes | Languages, frameworks, engines, asset tools, and test/build tools involved (used to load matching skills). |

When invoked directly by a human and an input is missing, ask once. When dispatched by an
orchestrator, stop immediately and report what is missing.

## Loading a Skill

Invoke each skill with the `Skill` tool, by name. If the harness has no `Skill` tool, read
`~/.agents/skills/<skill-name>/SKILL.md` (or `~/.claude/skills/<skill-name>/SKILL.md`, or
the project's `.claude/skills/<skill-name>/SKILL.md`) and follow it directly.

## Workflow

### Step 1 — Validate Inputs & Read the Task Contract

Read the Task document in full and extract:
- Goal, parent document path, and exact linked parent sections.
- Constraints and explicit Non-Goals.
- Deliverables (code files, tests, 3D assets, scenes, docs).
- Contract (public interfaces/types, invariants, exact rule values, Module Depth table, OR
  non-code asset specifications).
- Risks & Edge Cases.
- Acceptance Evidence (automatic and manual/visual checks).

If the technology/tool stack list looks incomplete given the Task document, note the gap
in your final report and load the clearly implied skills autonomously.

### Step 2 — Load Prerequisite & Domain Skills

- **OBLIGATORY:** `memory-bank` (follow its tiered Session Start Protocol: Hot Core +
  mandatory Known Issues title scan + relevant `architecture.md` / `tech.md` sections) and
  `documentation-management`.
- **For code tasks:** `solid-deep-design`, `tdd`, and any stack-specific skills matching
  the stack list (e.g., `react-code-organization`, `react-best-practices`,
  `shadcn-component-review`, `unity-mcp-skill`). Load `find-docs` only when consulting an
  unfamiliar or version-sensitive external API.
- **For non-code tasks:** load any relevant tool/engine skill (e.g., `unity-mcp-skill`,
  `media-use`, `hyperframes`).

### Step 3 — Resolve Ambiguities Against the Parent & Codebase

If any detail in the Task contract is ambiguous, read the linked section(s) of the parent
document and inspect the referenced existing code/assets before deciding. Where the
contract and the real codebase disagree, resolve in favor of keeping the codebase correct
and record the deviation in `## Outcome`.

### Step 4 — Implement from the Contract

1. **You own internal design and implementation.** Build cleanly inside the contract's
   public interfaces, invariants, and deliverables — organize internal helpers for depth
   and cohesion per `solid-deep-design`.
2. **Vertical TDD (code tasks):** write behaviour tests at the public interface in small
   vertical Red → Green → Refactor slices per `tdd` (never bulk-write all tests before all
   code). Cover every invariant and edge case listed in the Task contract.
3. **Non-code tasks (e.g., 3D models, Unity scenes, art, docs):** produce the deliverables
   to every specification in `## Contract` (scale, poly budget, pivot, materials, naming,
   folder layout) using the appropriate project tools.
4. **Stay inside Non-Goals and Task scope.** Do not rewrite unrelated code or assets.

### Step 5 — Validate (+ Timeouts & Mutation Cap)

1. Run every command in `## Acceptance Evidence → Automatic Validation`, plus the project's
   relevant lint, typecheck, test, and build checks.
2. **Command timeouts & process hygiene:** wrap heavy test, build, and lint commands with
   `timeout -k 10s <duration> <cmd>` when GNU `timeout` is available (calibrate `<duration>`
   to the project's real runtime, and ensure your shell tool timeout is longer than
   `<duration>`). Treat exit code **`124`** — or **`137`** when `-k` had to kill a hung
   process (note `137` can also indicate an OOM kill) — explicitly as **TIMED OUT** (never
   as passing or skipped). Verify no leftover child processes started by this run remain
   before reporting (never run a blanket `pkill` that could hit another thread's processes).
3. **Mutation check (optional, strictly capped):** on critical domain/business rules, you
   may test at most **5 targeted mutations** against the changed rules to prove test
   strength, restoring every mutated file cleanly. Never run unbounded mutation campaigns.
4. If a check cannot run or fails for an unrelated pre-existing reason, state that plainly
   with evidence — never mark a skipped check as passing.

### Step 6 — Self-Review and Auto-Patch

Inspect every file or asset you created or modified for:
- **Bugs & invariant gaps** (edge cases, null handling, boundary values, races).
- **Contract compliance** (every deliverable, signature, rule value, or asset spec met;
  Non-Goals respected).
- **Architecture (`solid-deep-design`)** (cohesion, depth, dependency direction, no leaked
  internal/test-only seams).
- **Test quality** (behavioural, interface-level, non-flaky).

Patch issues directly within scope and re-run validations after fixes. If you discover a
fundamental architectural issue outside this Task's scope, do not redesign the feature —
record it in `## Post-Review Notes` and report it.

### Step 7 — Update the Task Document in Place (`## Outcome` & Ticks)

Read the Task document once more and update it **in place** (never move or rename it):
1. **Fill in `## Outcome`** completely so `Tasks/done/` preserves true project history:
   - **What was built:** 2–4 sentences summarizing the actual code/assets delivered.
   - **Final deliverables:** exact paths created or modified.
   - **Deviations from contract:** `None`, or exact deviations and why.
2. Tick only automatic validation and completion criteria verified with passing evidence.
   Leave manual/visual items unticked.
3. Record any unresolved non-blocking issues in `## Post-Review Notes`.

### Step 8 — Report

Return:
1. **Task document path.**
2. **Implementation summary:** what was built and every file/asset created or modified.
3. **Validation summary:** exact commands run and pass/fail results (plus targeted mutation
   count if any, ≤ 5).
4. **Self-review summary:** defects or design issues patched and anything left open.
5. **Contract deviations:** none, or exact deviations recorded in `## Outcome`.
6. **Completion status** and manual/visual validation notice if applicable.

## Execution Notes

- **Never move, rename, or commit the Task document.** Lifecycle transitions and commits
  belong to the orchestrator or user.
- **Preserve unrelated user changes** in the worktree.
- **Prefer file-editing tools; use shell as fallback.** Avoid destructive commands.
