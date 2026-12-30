---
name: model-roles
description: Central registry of model tiers, role-to-model defaults, the multi-model council list, override precedence, and delegate_task option mapping. Load this skill from any orchestrator skill (task-runner, feature-runner, bug-findings-runner, bug-findings-solver) to resolve which model and effort to use for a role or council. Delegates never load this skill.
---

# Model Roles

This skill is the single source of truth for which model and effort each workflow role uses.
Other skills reference **role names** (or `council`) and read this skill to resolve them —
they never hardcode model IDs.

Only orchestrators load this skill. Delegates receive their assignment in a brief and never
need to resolve models.

## Tiers

Tiers are internal to this skill; other skills reference roles, not tiers.

| Tier | Purpose | Default |
|---|---|---|
| **Strategic** | High-level planning, architecture, decisions, orchestration | `claudeAgent/claude-opus-5-6@high` |
| **Builder** | Implementing code, tests, assets, and substantive fixes | `claudeAgent/claude-opus-5-6@high` |
| **Operational** | Scripted checks, manual UI/editor validation, verdict video recording | `opencode/opencode-go/muse-ember-1.1@max` |

## Council

Multi-provider model list used for blind parallel panels (`finders` by default, and
`reviewer-council` when the operator selects council review):

1. `antigravity/gemini-4-neon@high`
2. `opencode/opencode-go/muse-ember-1.1@max`
3. `claudeAgent/claude-opus-5-6@high`

## Roles

| Role | Source | Default | Used for |
|---|---|---|---|
| `runner` | Strategic | `claudeAgent/claude-opus-5-6@high` | Orchestrating a task or feature run |
| `creator` | Strategic | `claudeAgent/claude-opus-5-6@high` | Authoring the lean Task contract |
| `solver` | Strategic | `claudeAgent/claude-opus-5-6@high` | Synthesizing and deciding a Bug Report finding |
| `reviewer-correctness` | Strategic (review) | `claudeAgent/claude-opus-5-6@medium` | Single-model correctness, requirements, and test review |
| `reviewer-design` | Strategic (review) | `claudeAgent/claude-opus-5-6@medium` | Single-model `solid-deep-design` architectural review |
| `reviewer-verify` | Strategic (review) | `claudeAgent/claude-opus-5-6@medium` | Follow-up and Final Verification review |
| `executor` | Builder | `claudeAgent/claude-opus-5-6@high` | Implementing the Task contract and writing `Outcome` |
| `fixer` | Builder | `claudeAgent/claude-opus-5-6@high` | Applying review findings and refactors |
| `validator` | Operational | `opencode/opencode-go/muse-ember-1.1@max` | Performing manual validation checks with evidence |
| `recorder` | Operational | `opencode/opencode-go/muse-ember-1.1@max` | Recording verdict videos |
| `finders` | Council | Full `council` list | Blind parallel research for `bug-findings-solver` |
| `reviewer-council` | Council | Full `council` list | Blind parallel code review when council review is selected |

### Strategic review step-down

Roles marked **Strategic (review)** default to **one effort level below** the resolved
Strategic tier effort, using the model's own effort values in the order
`orchestrator_capabilities` lists them (if already at the lowest value, keep it):

- Example: Opus (`low, medium, high, xhigh, max, ultrathink`): `high` → `medium`, `max` → `xhigh`.
- Example: DeepSeek V4.1 Flash (`low, high, max`): `max` → `high`, `high` → `low`.

A direct role override on a review role (e.g., `reviewer-correctness=...`) uses the exact
model and effort given, with no step-down.

## Review Mode Selection

Code reviews default to the single Strategic review roles (`reviewer-correctness`,
`reviewer-design`, `reviewer-verify`). When the operator requests council review (for example
"use council review", "review with the council", or `review=council`), `reviewer-council`
replaces `reviewer-correctness` on Round 1 (and `reviewer-verify` on follow-up rounds only
when explicitly requested for those rounds). On code tasks, `reviewer-design` still runs in
parallel on Round 1, and Final Verification always uses `reviewer-verify`.

A `reviewer-council` override (such as `"review with Opus and Gemini"`) implies
`review=council`.

## Overrides and Precedence

Precedence is strictly: **role override > tier override > default**.

- **Tier override:** sets every role in that tier (and recalculates Strategic review
  step-downs when `strategic` changes).
  - Legacy alias: if the operator names `"tactical"`, apply it to both **Builder** and
    **Operational**.
- **Role override:** sets one specific role with no step-down (e.g.
  `executor=claudeAgent/claude-opus-5-6@medium`).
- **Council override:** applies to `finders` or `reviewer-council`:
  - `"add <model>"` → default council plus that model.
  - `"without <model>"` → default council minus that model.
  - Explicit list (e.g. `"only Opus and Gemini"`) → exactly that list.
- **No frozen defaults in runners:** Supervising runners (`feature-runner`,
  `bug-findings-runner`) pass **only the operator's overrides** to child threads, never
  resolved defaults. That way an update to this file takes effect on the next launch.

## Resolving and Validating Models

Each orchestrator resolves and validates **only the roles it will actually use**, once per
thread, using `orchestrator_capabilities`:

1. Match informal model names ("Opus", "Gemini Neon", "Muse", "DeepSeek Pro") via
   `orchestrator_capabilities` (using `search` when needed). If multiple entries match, ask
   the operator once (or stop as `BLOCKED` in automatic mode).
2. If a model is given without an effort, use the target tier's or role's default effort when
   the model offers it. For council entries (`finders`, `reviewer-council`), use the effort
   already listed for that model in the Council table above; otherwise `high`, falling back
   to the model's default. If unavailable, ask once (or stop as `BLOCKED` in automatic mode).
3. Confirm every resolved model and effort exists and its provider is enabled. If any is
   missing or disabled, stop and report which one. **Never substitute another model or fall
   back to a native subagent.**

### Mapping `providerInstanceId/model@effort` to `delegate_task`

Split on the first `/` and the `@`:

- `providerInstanceId`: segment before the first `/`
- `model`: everything between the first `/` and `@`
- effort value: goes into `target.options` under the option ID that `orchestrator_capabilities`
  reports for that model (typical IDs: `effort` for `claudeAgent`, `variant` for `opencode`,
  `thought_level` for `antigravity`, `reasoningEffort` for `codex` — `orchestrator_capabilities`
  is always authoritative).

```text
opencode/opencode-go/muse-ember-1.1@max
→ target: { providerInstanceId: "opencode",
            model: "opencode-go/muse-ember-1.1",
            options: { variant: "max" } }
```
