---
name: memory-bank
description: Manage the project Memory Bank — a set of structured markdown files inside `documentation/Memory/` that give AI agents persistent context across sessions. Uses tiered loading (Hot Core + line-indexed maps of known issues, architecture, and tech) to keep startup context lean without losing traps or history. Use this skill whenever the user mentions the memory bank, asks to initialize or update it, or at the start of any task when `documentation/Memory/` exists. Trigger on phrases like "initialize memory bank", "update memory bank", "read memory bank", or any task that begins in a project with a `documentation/Memory/` directory. Depends on the documentation-management skill — `documentation/` must exist before the Memory Bank can be initialized.
---

# Memory Bank

My memory resets completely between sessions. The Memory Bank (`documentation/Memory/`) is
my persistent link to previous work. To avoid loading tens of thousands of tokens of old
history on every task while never missing critical traps, sessions use **tiered loading**
via `scripts/load-memory-core.py`.

## Session Start Protocol (Tiered Loading)

At the start of every task:

1. Run the tiered loader script from the project root:
   ```bash
   python3 ~/.agents/skills/memory-bank/scripts/load-memory-core.py .
   ```
   *(Fallback path if installed elsewhere: `~/.claude/skills/memory-bank/scripts/load-memory-core.py`. If Python is unavailable, read `brief.md`, `product.md`, and `context.md` directly and scan headings/titles in `known-issues.md` and `architecture.md`.)*
   **If the output is truncated or saved to a file, read all of it in chunks before continuing** so you never miss the Known Issues Index or Architecture Map.
2. What the loader gives you automatically:
   - **Hot Core (loaded in full):** `brief.md`, `product.md`, `context.md`.
   - **Known Issues Index (mandatory scan):** every heading and 1-line title (with exact line
     ranges) from `known-issues.md`.
   - **Architecture Map:** `## Overview` + section line ranges from `architecture.md`.
   - **Tech Stack Map:** section line ranges from `tech.md`.
   - **Progress pointer:** 1-line pointer to `progress.md` (**not** auto-loaded).
3. **Mandatory targeted reads before starting work:**
   - Scan **every** title in the Known Issues Index; open and read the full line range in
     `known-issues.md` for **every** entry that touches your task, domain, or toolchain.
   - Read the specific `architecture.md` or `tech.md` section(s) relevant to your task's
     subsystem or build/dependency changes (by line range — do not blindly read the whole
     file if only one section applies).
   - Open `progress.md` only when you specifically need historical timeline details not
     already in `context.md`.
4. Report status at the top of the first response:
   - `[Memory Bank: Active]` — all core files present; Hot Core and indexed maps loaded
   - `[Memory Bank: Incomplete]` — directory exists, some core files missing
   - `[Memory Bank: Missing]` — directory absent or empty (suggest `initialize memory bank`)
5. If Active or Incomplete, briefly confirm your understanding of the project so the user
   can spot misalignments. Example:

> "[Memory Bank: Active] Building a React inventory system with barcode scanning. Currently implementing the scanner component. Recent focus: OAuth2 integration (see [[Features/in-progress/OAuth2-login-integration]])."

## Memory Bank Files

All files live in `documentation/Memory/`. All use Obsidian markdown. Files are kept factual and concise — not creative or speculative.

### `brief.md` — User-Owned *(Hot Core — always loaded)*
**Created and maintained by the user.** Foundation document. Never edit it directly; suggest updates to the user.

- Core project requirements and goals
- Scope boundaries (what this project is and is not)
- Key constraints the user has set

### `product.md` — Agent-Maintained *(Hot Core — always loaded)*
Generated from `brief.md` during initialization. Updated when product direction changes.

- Why this project exists and what problem it solves
- How it should work from the user's perspective
- User experience goals and non-goals

### `context.md` — Agent-Maintained *(Hot Core — always loaded)*
Updated at the end of every significant task. Keep it short and scannable in seconds; remove stale entries aggressively.

- Current work focus (what is actively being worked on right now)
- Recent changes (last 2–3 significant actions taken)
- Immediate next steps

### `known-issues.md` — Agent-Maintained *(Title-indexed at start; matching entries read in full)*
Architectural gotchas, constraints, sharp edges, and systemic patterns that could trip up future work. **Not a bug tracker** — specific bugs belong in `documentation/Bugs/`.

- **Required entry format:** start every new bullet with a bold short title so the loader's
  1-line index stays sharp, e.g. `- **ES5 runtime target:** Nakama Goja VM requires...`
- Environmental quirks, surprising library behaviors, architectural constraints, patterns to
  avoid, and dependency sharp edges.

### `architecture.md` — Agent-Maintained *(Overview + section map at start; relevant sections read on demand)*
Updated when significant structural decisions are made.

- `## Overview` (kept concise — 3–8 lines — since it is always loaded)
- Source code map, key technical decisions, design patterns, component relationships,
  critical paths.

### `tech.md` — Agent-Maintained *(Section map at start; read on demand)*
Updated when dependencies or tooling changes.

- Languages, frameworks, and key libraries with versions
- Development setup, tooling, and technical constraints

### `progress.md` — Agent-Maintained *(Not auto-loaded; open when history is needed)*
A dated log of significant work (`## YYYY-MM-DD`, most recent at top, with Obsidian wiki
links). Older entries may optionally be archived into `progress-archive.md` when the file
grows large.

---

## Commands

### `initialize memory bank`

**Prerequisites:** `documentation/` must exist (run `init documentation` first if needed).

1. Check that `documentation/` exists. If not, stop and tell the user to run `init documentation` first.
2. Check if `documentation/Memory/` already exists with files — if so, warn the user that re-initializing will overwrite agent-maintained files and ask for confirmation. `brief.md` is never overwritten.
3. Create `documentation/Memory/` if it doesn't exist.
4. **Check for `brief.md`:**
   - If it exists: read it carefully — it is the source of truth for everything else.
   - If it does not exist: create `documentation/Memory/brief.md` using the template from `references/file-templates.md`, then stop and ask the user to fill it in before continuing.
5. Perform an exhaustive analysis of the project (source files, build/config, docs, dependencies, test patterns).
6. Generate all agent-maintained files (`product.md`, `context.md`, `architecture.md`, `tech.md`, `progress.md`, `known-issues.md` — formatting every `known-issues.md` bullet with a `- **Bold title:**` prefix).
7. Present a summary organized by file and ask the user to verify accuracy.
8. Suggest: "Would you like me to create a `[[Docs/Project-Overview]]` doc linking to these memory bank files?"

---

### `update memory bank`

Triggered explicitly by the user, or suggested by the agent after significant changes.

When triggered, **MUST review every memory bank file in full** — even ones that seem unchanged.

1. Review all project files relevant to recent changes.
2. Update `context.md` with current focus, recent changes, and next steps (prune stale items).
3. Prepend a new dated entry to `progress.md` for significant work since the last entry, with Obsidian links. (Optionally move very old entries to `progress-archive.md`.)
4. Update `architecture.md` if structural decisions were made (keep `## Overview` concise).
5. Update `tech.md` if dependencies or tooling changed.
6. Update `known-issues.md` if new gotchas were discovered (start each new bullet with `- **Bold title:**`) and retire resolved/obsolete gotchas.
7. Update `product.md` if product direction changed.
8. Never update `brief.md` — suggest changes to the user instead.
9. Confirm which files were changed and what was updated.

**When to proactively suggest an update** (not for minor changes):
- After implementing a significant feature or fixing a non-trivial bug
- After a major architectural decision
- When the context window is getting full
- When current state diverges noticeably from `context.md`

---

## Session End Protocol

At the end of every task (when work appears complete):

1. Always update `context.md` to reflect the current state.
2. If changes were significant: prepend a dated entry to `progress.md` with Obsidian links.
3. If the change was major: suggest "Would you like me to do a full memory bank update?"

---

## Context Window Management

When the context window is filling up during an extended session:

1. Suggest updating the memory bank to preserve current state.
2. Recommend starting a fresh conversation.
3. Assure the user that the next session will pick up cleanly from the tiered Memory Bank loader.

---

## Core Rules

- **Use tiered loading at session start** — run `scripts/load-memory-core.py`, scan every Known Issues title, and read matching entries and relevant `architecture.md` / `tech.md` sections in full (never skip the title scan; never blindly dump all 7 files).
- **Review every file in full on `update memory bank`** — full maintenance stays thorough.
- **Format new `known-issues.md` bullets with `- **Bold title:**`** so the index stays crisp.
- **Never edit `brief.md`** — it is user-owned; only suggest changes.
- **Prioritize `brief.md`** — if other files contradict it, `brief.md` wins; flag the discrepancy.
- **`known-issues.md` is not a bug tracker** — link to `[[Bugs/...]]` for specific bugs.
- **`progress.md` entries must have dates** (`## YYYY-MM-DD`) and Obsidian wiki links.
- **Keep `context.md` short** — scannable in seconds; remove stale entries aggressively.
- **Use Obsidian wiki links** for all cross-references to documentation files.

---

For file templates, read `references/file-templates.md`.
