---
name: task-orchestrator
description: DEPRECATED — replaced by feature-runner (autonomous multi-task execution) and task-runner (single-task execution with approval gates). Do not use this legacy skill; route to feature-runner or task-runner instead.
---

# Task Orchestrator (Deprecated)

This legacy skill has been **retired** and superseded by:

- **`feature-runner`** (`../feature-runner/SKILL.md`) — run all tasks of a Feature
  document sequentially, each in its own `task-runner` thread, with pause/resume controls
  and model/review resolution via `model-roles`.
- **`task-runner`** (`../task-runner/SKILL.md`) — run a single task end to end with a
  lean Task contract, dedicated builder execution, specialist/council reviews, manual
  validation, verdict videos, and commit.

If this skill is invoked, inform the user that `task-orchestrator` is deprecated and offer
to run `feature-runner` (for a whole Feature) or `task-runner` (for one task with a pause
before the next). Do not run the legacy workflow in `references/task-cycle.md`.
