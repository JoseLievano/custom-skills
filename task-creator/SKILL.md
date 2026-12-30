---
name: task-creator
description: Create a new lean Task contract document from a parent document (Feature, Bug, or other) that specifies an ordered list of tasks. Produces a concise treasure-map contract (for both code and non-code deliverables such as 3D models, scenes, assets, or docs) ready for execution without pre-building the implementation, then reviews it with task-reviewer.
---

This skill governs the Task contract creation workflow. The primary agent loads this skill
and executes every step directly — no delegation.

# Input

The caller must provide:
- The **path** to the parent document (Feature, Bug Report, or other document) that contains the task list / step breakdown.
- The **task identifier** to create (e.g., "Task 2", "Step 3", "Phase 2 — Step 2.1").

# Mandatory Skills

Before starting, load these skills. Each has a priority that determines what to do if it is unavailable.

| Priority | Skill | Purpose | If Unavailable |
|---|---|---|---|
| BLOCKER | `documentation-management` | Find, read, and create docs; verify documentation is initialized; follow the canonical Task template (`references/doc-types/task.md`). | **Refuse to continue.** |
| BLOCKER | `solid-deep-design` | Governs architecture, module depth, and seams for code tasks. | **Refuse to continue.** |
| REQUIRED | `memory-bank` | Load relevant project context from `documentation/Memory/`. | **Tell the user** and ask if they want to continue. |
| REQUIRED | `tdd` | Define interface-level test expectations for code tasks. | **Tell the user** and ask if they want to continue. |
| REQUIRED | `glossary-management` | Use the project's ubiquitous language and domain glossary. | **Tell the user** and ask if they want to continue. |
| CONDITIONAL | `find-docs` | Retrieve version-matched docs **only** when the task uses unfamiliar or version-sensitive external APIs, libraries, or tools not already proven in the repo. | Note in the Task doc and continue using lockfile/installed source or official docs. |

Additionally, verify through `documentation-management` that the project has initialized its documentation system. If documentation is not initialized, inform the user and stop.

# Hard Contract Rules (Enforced by Contract Gate)

A Task document is a **treasure-map contract**, NOT an implementation dump. The builder
(`task-executor`) owns writing the actual code, assets, and tests.

1. **Code-dump limits (never cut real requirements):**
   - **No hard cap on total Markdown lines.** Keep prose concise and link parent sections
     instead of restating them (soft warning above ~600 lines for repetition), but **never**
     drop requirements, exact rule values, or edge cases, and **never** split the Task
     document.
   - **Fenced code limits (excluding Mermaid):** keep every single fenced block `≤ 40`
     lines and total fenced code `≤ 120` lines. Use normal Markdown tables (not code
     blocks) for rule tables and data specs. *(Pure type/schema contracts above those
     numbers can be waived by `task-runner`; function bodies and full tests cannot.)*
   - **Non-waivable structure:** include `## Outcome`, close every code fence, and never
     include `diff` / patch blocks.
2. **Never pre-build the task:**
   - NEVER clone the repository or copy it into `/tmp` to build, compile, lint, or test the
     solution.
   - NEVER run mutation tests during task creation.
   - NEVER paste full function/method bodies, full test files, `git apply` diffs, or
     instructions like *"Copy the code blocks as they are."*
3. **Targeted spike rule (rare exception):** if a single named technical unknown cannot be
   settled by reading the codebase or docs, you may run a tiny, isolated probe for that one
   unknown only. Discard the probe code and record **only the 1–2 sentence conclusion** in
   the Task document.
4. **Estimate size by judgment:** estimate complexity and scope from the parent document and
   existing codebase — never by building the code first to count lines.
5. **Works for both code and non-code tasks:** for non-code deliverables (3D models,
   textures, Unity scenes, audio, docs, configuration), specify concrete deliverable
   contracts (e.g., poly budget, scale, pivot, rig/UV/material/export specs, naming, visual
   criteria) instead of code signatures.

# Success Criteria

A successful outcome is a Task document that:
- Lives in `documentation/Tasks/current/` following `documentation-management`'s naming convention.
- Follows the canonical Task contract template in `documentation-management` (`references/doc-types/task.md`).
- Stays within the contract code limits (**no single non-Mermaid fenced block > 40 lines**, **≤ 120 total fenced code lines**, no `diff` blocks, no unclosed fences; total Markdown lines are not hard-capped).
- Contains zero full implementation bodies, zero full test suites, and zero throwaway-build code.
- Accurately reflects the parent document's intent, exact rule values, constraints, non-goals, and links to exact parent sections.
- Accounts for prior completed tasks and the real current state of the codebase/assets.
- Leaves `## Outcome` ready for `task-executor` to fill in upon completion.
- Has been reviewed and patched by `task-reviewer`.

# Workflow

Follow these steps in order. Do not skip steps.

## Step 1 — Load Project Context

Load `memory-bank` and read the active context (`context.md`, `brief.md`) plus the Memory
Bank files relevant to this task's domain (`architecture.md`, `tech.md`, `known-issues.md`,
and recent `progress.md` entries).

## Step 2 — Load Domain Language

Load `glossary-management` and retrieve the domain terms relevant to this task so the
contract uses the project's exact ubiquitous language.

## Step 3 — Review Existing Documentation

Load `doc-exploration` using the parent document's domain and context to surface relevant
ADRs, existing Docs, overlapping Features/Bugs, and Code explanations.

## Step 4 — Read and Analyze the Parent Document

Read the parent document in full. Locate the exact task to create and note:
- Its goal, scope, exact rule values/numbers, and explicit non-goals.
- The **exact section headings** in the parent document that specify this task (to link in
  `## Parent Links & Context` so the builder can open them if any detail is ambiguous).
- Dependencies on earlier tasks and what later tasks expect from this one.
- Completion and acceptance criteria.

## Step 5 — Inspect Prior Tasks and Current Repo State

1. Check linked/prior Task documents in `documentation/Tasks/done/` (especially their
   `## Outcome` and `## Post-Review Notes` sections) to see what was actually built and any
   handoff notes for this task.
2. Inspect the real current files/assets in the codebase that this task touches or builds
   on — never assume files match an older plan.

## Step 6 — Verify Unfamiliar or Version-Sensitive External APIs (Conditional)

Only when the task introduces or depends on an **unfamiliar or version-sensitive** external
library, framework, engine API, or CLI tool not already proven in the repository:
1. Check exact resolved versions from the project manifest/lockfile.
2. Load `find-docs` (or consult official docs / installed package types) to verify API
   signatures and options at that exact version.

If the task only uses APIs already established in the repository (or is non-code), state
that in one line and skip external doc lookups.

## Step 7 — Design the Contract

- **For code tasks:** load `solid-deep-design` and design the module boundaries:
  - Define public interfaces, types, invariants, exact rule values, and seams (short
    signatures only — never implementation bodies).
  - Produce the **Module Depth Diagnostic** table for every new or substantially modified
    module (Module, Public Interface, Single Responsibility without "and", Seams/Adapters,
    Deletion Test).
  - Keep internal decomposition decisions open to the builder while locking down external
    contracts, dependency direction, and invariants.
- **For non-code tasks (3D models, art, scenes, audio, docs):** define the deliverable
  specification (dimensions/scale, poly budget, pivot/origin, materials/UVs/rig, file
  format, naming, folder placement, and visual/playtest criteria).

## Step 8 — Write the Task Contract Document

Create the Task document in `documentation/Tasks/current/` using the canonical template in
`documentation-management/references/doc-types/task.md`:

- **Goal** (1–3 sentences)
- **Parent Links & Context** (exact parent section links, preconditions, related files/assets)
- **Constraints & Non-Goals** (ADRs, dependency-direction limits, explicit non-goals, skills/docs)
- **Deliverables** (checkbox list of files/tests/assets to create or modify)
- **Contract** (public signatures/invariants/Module Depth Diagnostic OR non-code asset specs, plus concise Design Decisions — no single fenced block > 40 lines, ≤ 120 fenced code lines total, no `diff` blocks)
- **Risks & Edge Cases** (numbered concrete scenarios and required handling)
- **Acceptance Evidence** (concrete runnable automatic validation commands + manual/visual checks only when needed, following `tdd` for interface-level test expectations)
- **Completion Criteria**
- **Outcome** (empty placeholder block for `task-executor` to fill in)
- **Post-Review Notes** (empty placeholder)

Before moving to Step 9, verify the contract structure (`## Outcome` present, no unclosed
fences, no `diff` blocks, no single non-Mermaid fenced block `> 40` lines, total fenced
code `≤ 120` lines). Keep all real requirements, exact rule values, and edge cases intact.

## Step 9 — Review the Task Document

Load `task-reviewer` and run it against the newly created Task document, passing the Task
path and a brief of its goal and parent context. `task-reviewer` verifies contract
accuracy, deletes any accidental implementation bodies or bloat, and patches findings in
place.

## Step 10 — Report

Return:
1. Task document path.
2. Total line count and fenced code line count (noting any pure type/schema contract block above 40 lines or 120 total fenced lines).
3. 2–3 sentence summary of the Task contract.
4. Summary table of findings patched by `task-reviewer` (with counts by severity).
5. Manual/visual validation notice if applicable.
