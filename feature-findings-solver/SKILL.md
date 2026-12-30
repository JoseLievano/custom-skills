---
name: feature-findings-solver
description: DEPRECATED — replaced by bug-findings-solver (manual or automatic single-finding resolution with model-roles) and bug-findings-runner (autonomous multi-finding runs). Do not use this legacy skill; route to bug-findings-solver or bug-findings-runner instead.
---

# Feature Findings Solver (Deprecated)

This legacy skill has been **retired** and superseded by:

- **`bug-findings-solver`** (`../bug-findings-solver/SKILL.md`) — resolve one Bug Report
  finding in `manual` (interactive chat decision, default) or `automatic` mode using the
  `solver` and `finders` roles from `model-roles`, patching both the Bug Report and the
  parent Feature/document, and committing atomically.
- **`bug-findings-runner`** (`../bug-findings-runner/SKILL.md`) — resolve every open
  finding in a Bug Report automatically, one thread per finding, and close the report.

If this skill is invoked, redirect directly to `bug-findings-solver` (manual mode) for
interactive finding-by-finding decisions, or `bug-findings-runner` for automatic runs.
