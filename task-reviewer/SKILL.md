---
name: task-reviewer
description: Review a Task contract document for accuracy, completeness, architectural soundness, and contract discipline (deleting any implementation bodies or code bloat). Patches the Task document directly from highest to lowest severity without creating a separate Bug Report.
---

This skill governs Task contract document review. The primary agent loads this skill and
executes every step directly — no delegation.

Unlike `feature-reviewer`, this skill does **not** produce a Bug Report. It autonomously
patches the Task document in place, starting from the highest severity down to the lowest.

# Input

The caller must provide:
- A **brief** describing what the Task document is trying to accomplish.
- The **path** to the Task document to review.

# Mandatory Skills

| Priority | Skill | Purpose | If Unavailable |
|---|---|---|---|
| BLOCKER | `documentation-management` | Canonical Task template (`references/doc-types/task.md`) and doc structure. | **Refuse to continue.** |
| BLOCKER | `memory-bank` | Relevant project context from `documentation/Memory/`. | **Refuse to continue.** |
| REQUIRED | `glossary-management` | Verify ubiquitous language and domain terms. | **Tell the user** and ask if they want to continue. |
| REQUIRED | `solid-deep-design` | Evaluate module depth, seams, and SOLID structure on code tasks. | **Tell the user** and ask if they want to continue. |
| CONDITIONAL | `find-docs` | Verify unfamiliar or version-sensitive external APIs referenced in the Task. | Note and verify via lockfile/installed types or official docs. |

# Workflow

Follow these steps in order. Do not skip steps.

## Step 1 — Load Context & Domain Language

Load the `memory-bank` skill and follow its tiered Session Start Protocol (Hot Core +
mandatory Known Issues title scan + relevant `architecture.md` / `tech.md` sections), then
load `glossary-management` terms for this task's domain.

## Step 2 — Read the Task Document and Its Parent

Read the Task document in full and check its contract metrics (run
`python3 ~/.agents/skills/task-runner/scripts/check-task-contract.py "<TASK_DOC>"` if
available):
- `## Outcome` heading present, no unclosed code fences, and no `diff`/patch blocks.
- No single non-Mermaid fenced block `> 40` lines and total non-Mermaid fenced code
  `≤ 120` lines (unless strictly pure type/schema contracts with zero function bodies).
- Total Markdown lines are **not** hard-capped — never delete real requirements, exact rule
  values, or edge cases, and never split the Task document.

If the Task has a parent document (`Parent:` field), read the relevant parent sections (or
the parent in full) to verify the Task faithfully captures goals, constraints, exact rule
values, dependencies, and non-goals, and links exact parent sections.

## Step 3 — Cross-Reference Docs & Codebase

1. Run `doc-exploration` for relevant ADRs, Docs, overlapping Features/Bugs, and Code explanations.
2. Inspect the actual existing files/assets referenced by the Task document to confirm:
   - File paths, module names, exported types, and signatures actually exist as stated.
   - No contradiction with existing patterns, conventions, or prior completed tasks.
   - No hidden coupling, missing precondition, or wrong assumption about repo state.

## Step 4 — Verify Contract Accuracy & External APIs

Verify every technical claim in the Contract:
- Referenced paths, symbols, types, config keys, and acceptance commands are real.
- For unfamiliar or version-sensitive external APIs, verify against `find-docs` / lockfile
  types / official docs.
- For non-code tasks (3D models, art, scenes, docs), verify asset specifications (scale,
  poly budget, pivot, materials, export paths, visual acceptance criteria) are unambiguous
  and match project conventions.

## Step 5 — Evaluate Architecture & Contract Discipline

On code tasks, evaluate with `solid-deep-design`:
- SRP, OCP, LSP, ISP, DIP, Dependency Rule, and **Module Depth Diagnostic** honesty.
- No shallow pass-throughs, utility bags, leaked test-only public seams, hidden temporal
  coupling, or invariants enforced only in tests.

**Mandatory Contract Discipline Check (ALL tasks):**
- Check whether the Task document violates the treasure-map contract rules:
  - Missing `## Outcome` placeholder, unclosed code fences, or any `diff`/`patch` blocks.
  - Contains full function/method implementations, full test files, or instructions to copy
    code blocks from a throwaway build.
  - Any single non-Mermaid fenced block `> 40` lines or total fenced code `> 120` lines
    that contains implementation or test bodies rather than pure type/schema contracts.
  - Missing explicit Non-Goals or missing exact parent section links.
- **Treat implementation code bodies, full test suites, `diff` blocks, or throwaway-build
  copy dumps as a `high` severity finding — fix them by DELETING the implementation code**
  and replacing it with concise public signatures, invariants, edge cases, and acceptance
  criteria! Never delete real requirements, rule tables, or edge cases to chase a total
  line count.

## Step 6 — Identify & Patch Findings

Classify findings as `critical`, `high`, `moderate`, or `low`:
- **Critical:** Task cannot be executed as written, contradicts parent requirements or an
  accepted ADR, or references nonexistent APIs/files.
- **High:** Missing requirement/edge case/rule value that would cause wrong behaviour,
  **OR** implementation code bodies / full test files / `diff` blocks / fenced-code limit
  breach that is not a pure type/schema contract.
- **Moderate:** Architectural weakness, vague acceptance criteria, missing non-goal, or
  ambiguous asset specification.
- **Low:** Clarity, terminology, or minor consistency issues.

Patch the Task document directly from highest severity to lowest:
- Be surgical; prefer **deleting implementation code** over adding prose, while keeping
  all real requirements, exact rule values, edge cases, and pure type/schema contracts.
- Preserve the Task's goal and scope.
- Do not add implementation code while patching — express fixes as contract clauses,
  invariants, edge cases, or acceptance criteria.

## Step 7 — Verify Consistency & Contract Discipline

Re-read the patched Task document in full and confirm:
- Internal consistency across sections and with the parent document.
- All file paths, links, and acceptance commands are valid.
- Contract discipline holds: `## Outcome` present, no unclosed fences, no `diff` blocks,
  no implementation/test bodies, and fenced code within `≤ 40` per block / `≤ 120` total
  (unless strictly pure type/schema contracts).

# Output

Return:
1. Confirmation that the Task contract was reviewed and patched.
2. Final total line count and fenced code line count.
3. Summary table of findings patched, ordered by severity:
   | # | Finding | Severity | Solution Applied |
   |---|---|---|---|
4. Counts by severity (`critical`, `high`, `moderate`, `low`).
