## Tasks

**Location:** `documentation/Tasks/[status]/[Task-Name].md`
**Lifecycle:** `current` → `done`

### What This Document Is

A Task document is a **lean treasure-map contract and durable history record** for one
implementation step (or a small grouped set of closely related steps). It applies equally
to **code tasks** and **non-code tasks** (3D models, textures, Unity scenes, audio, docs,
configuration).

- **Before execution (Contract):** defines the goal, parent links, constraints, non-goals,
  deliverables, public contract (interfaces/invariants for code, or technical/art specs for
  assets), risks/edge cases, and acceptance evidence — **never** full implementation bodies
  or full test suites.
- **After execution (History):** the builder fills in `## Outcome` (what was actually built,
  final paths/artifacts, and any deviations from the contract), so `documentation/Tasks/done/`
  stays a concise, human-readable history of everything built in the project.

**Contract code limits:** total Markdown length is **never hard-capped** — never omit real
requirements, exact rule values, or edge cases, and never split the Task document (keep
prose concise and link parent sections instead of restating them; soft warning above ~600
lines). Keep non-Mermaid fenced code to **≤ 40 lines per block** and **≤ 120 fenced lines
total** (use normal Markdown tables for rule tables). Show only public interfaces, types,
key signatures, or compact data shapes — never full function bodies, full test files, or
`diff` / `git apply` patches.

Most Tasks come from a parent Feature or Bug. Read the parent document before creating the
Task and link the exact parent sections so the builder can open them if any detail needs
clarification. If a Task has no parent, make that explicit and include the missing context
directly.

### Naming Convention
`[ParentName]-step-[N]-[short-description].md`

Standalone tasks with no parent can use:
`[Area]-task-[short-description].md`

If a task covers multiple closely related steps, use the first covered step number in the filename.

Examples:
- `Implement-Idempotency-step-2-1-IdempotencyManager.md`
- `OAuth2-Login-step-1-2-Configure-Dependencies.md`
- `Hero-Assets-step-1-1-Goblin-3D-Model.md`
- `Auth-task-session-cleanup.md`

### Required Tags
- `#task` — always present
- `#current` or `#done` — matches the directory
- Complexity: `#low-complexity` `#medium-complexity` `#high-complexity`
- Parent reference (kebab-case of parent, when a parent exists): `#parent-idempotency`, `#parent-oauth2-login`
- Standalone marker (only when there is no parent): `#standalone-task`

**Example:** `#task #current #high-complexity #parent-idempotency`

### Scope Rule

A task file documents ONLY the specific step (or closely related group of steps) it covers.
State non-goals explicitly so the builder does not drift into adjacent tasks.

### Template

```markdown
# Task: [Descriptive Name]

#task #current #medium-complexity #parent-[parent-name]
<!-- Use #standalone-task instead of #parent-[parent-name] only when there is no parent document -->

**Parent:** [[ParentBugOrFeatureName]] or [No parent]
**Parent Type:** [Feature | Bug | Standalone]
**Related Step(s):** [Phase 2, Step 2.1] or [Task group defined in parent]
**Estimated Complexity:** Medium

---

## Goal

[1-3 sentences: what this task delivers and why it matters]

---

## Parent Links & Context

- **Parent sections:** [Exact section headings / anchors in the parent doc to consult if ambiguous]
- **Preconditions / dependencies:** [Prior tasks, configs, or assets that must already exist]
- **Related existing code / assets:** `src/path/to/File.ext:line` or `Assets/Path/Asset.ext` — [why it matters]

---

## Constraints & Non-Goals

- **Constraints:** [ADRs, runtime/engine limits, dependency-direction rules, style or format rules]
- **Non-Goals:** [What this task deliberately does NOT build or change]
- **Skills & version-checked docs:** [Selected skills; external library/tool docs checked when unfamiliar or version-sensitive]

---

## Deliverables

- [ ] `path/to/file-or-asset` — [purpose: module, test suite, 3D mesh, prefab, scene, doc, etc.]

---

## Contract

<!-- For CODE tasks: public interfaces/types (short signatures only, <= 40 lines/block, <= 120 fenced lines total),
     Module Depth Diagnostic table, domain invariants, exact rule values, and key design decisions.
     For NON-CODE tasks (e.g. 3D models, UI art, Unity scenes): asset specs such as poly budget,
     scale, pivot, rig/UV/material/texture specs, naming, and export format.
     NEVER paste full function implementations, full test files, or diff/throwaway-build patches. -->

### Interface / Specification

[Compact signatures, invariants, exact rule values, OR non-code asset specification]

### Module Depth Diagnostic *(code tasks with new or substantially modified modules)*

| Module | Public Interface | Single Responsibility | Seams / Adapters | Deletion Test |
|---|---|---|---|---|
| `path/module` | [1-3 entry points] | [one sentence, no "and"] | [adapters or None] | [verdict] |

### Design Decisions

- **[Decision]:** [What was chosen, why, and the main rejected alternative]

---

## Risks & Edge Cases

1. **[Case / Risk]:** [Concrete scenario] — [required behaviour or mitigation]

---

## Acceptance Evidence

### Automatic Validation

- [ ] `[Exact runnable command — tests, lint, typecheck, build, or asset check]`

### Manual / Visual Validation *(only when needed)*

- [ ] `[Exact behaviour, visual check, or Play Mode / browser clip for operator verdict]`

---

## Completion Criteria

- [ ] All deliverables created/modified matching the Contract
- [ ] All automatic validations pass
- [ ] Manual / visual validation passed (or explicitly marked for operator verdict)
- [ ] `## Outcome` filled in with what was actually built and any deviations
- [ ] Parent document step updated

---

## Outcome

<!-- Filled in by the builder upon completion so Tasks/done/ remains a true history. -->

- **What was built:** [2-4 sentences summarizing the actual implementation or asset produced]
- **Final deliverables:** [Actual paths created/modified]
- **Deviations from contract:** [None, or what changed during execution and why]

---

## Post-Review Notes

<!-- Open findings, objections, or nits recorded during review/close. -->
```
