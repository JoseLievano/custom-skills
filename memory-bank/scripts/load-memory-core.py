#!/usr/bin/env python3
"""Load the tiered Memory Bank briefing (Hot Core + indexed on-demand maps).

Prints:
  - Status header ([Memory Bank: Active | Incomplete | Missing])
  - Full contents of Hot Core: brief.md, product.md, context.md
  - Auto-extracted 1-line title index (with line ranges) of known-issues.md
  - Overview + section line-range index of architecture.md
  - Section line-range index of tech.md
  - 1-line summary pointer for progress.md (not auto-loaded)

Exit codes:
  0 = Active or Incomplete (briefing printed)
  1 = Missing (documentation/Memory/ absent or empty)
  2 = Error (unreadable / non-UTF-8 file or invalid arguments)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CORE_FILES = [
    "brief.md",
    "product.md",
    "context.md",
    "architecture.md",
    "tech.md",
    "progress.md",
    "known-issues.md",
]
HOT_CORE_FILES = ["brief.md", "product.md", "context.md"]
MAX_OVERVIEW_LINES = 40
UNTITLED_PREVIEW_CHARS = 120
LARGE_OUTPUT_WARN_CHARS = 28000

FENCE_OPEN_RE = re.compile(r"^( *)(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^ {0,3}(#{2,6})[ \t]+(.+?)[ \t]*(?:#+[ \t]*)?$")
H2_RE = re.compile(r"^ {0,3}##[ \t]+(.+?)[ \t]*(?:#+[ \t]*)?$")
BULLET_RE = re.compile(r"^ {0,3}[-*+][ \t]+(.*)$")
BOLD_TITLE_RE = re.compile(r"^\*\*(.+?)\*\*(?:[:.\s—–-]|$)")


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def iter_annotated_lines(lines: list[str]):
    """Yield (1-based line_num, line, in_fence, in_comment) keeping exact line numbers."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_indent = 0
    in_comment = False

    for idx, line in enumerate(lines, start=1):
        if not in_fence:
            if in_comment:
                end_pos = line.find("-->")
                if end_pos != -1:
                    in_comment = False
                    # If nothing substantive follows the comment closer, skip this line
                    remainder = line[end_pos + 3 :].strip()
                    if not remainder:
                        yield idx, line, False, True
                        continue
                    line = remainder
                else:
                    yield idx, line, False, True
                    continue

            # Strip single-line HTML comments or enter multi-line HTML comment
            stripped = line.lstrip()
            if stripped.startswith("<!--"):
                if "-->" not in stripped:
                    in_comment = True
                    yield idx, line, False, True
                    continue
                after = re.sub(r"<!--.*?-->", "", line).strip()
                if not after:
                    yield idx, line, False, True
                    continue

            m = FENCE_OPEN_RE.match(line)
            if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
                in_fence = True
                fence_char = m.group(2)[0]
                fence_len = len(m.group(2))
                fence_indent = len(m.group(1))
                yield idx, line, True, False
                continue

            yield idx, line, False, False
        else:
            max_close_indent = fence_indent + 3
            close_re = re.compile(
                rf"^ {{0,{max_close_indent}}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$"
            )
            if close_re.match(line):
                in_fence = False
            yield idx, line, True, False


def section_ranges(lines: list[str]) -> list[tuple[str, int, int]]:
    """Return list of (h2_title, start_line, end_line) for all H2 headings."""
    headings: list[tuple[str, int]] = []
    for idx, line, in_fence, in_comment in iter_annotated_lines(lines):
        if in_fence or in_comment:
            continue
        m = H2_RE.match(line)
        if m:
            headings.append((m.group(1).strip(), idx))
    total = len(lines)
    result: list[tuple[str, int, int]] = []
    for i, (title, start) in enumerate(headings):
        end = headings[i + 1][1] - 1 if i + 1 < len(headings) else total
        result.append((title, start, end))
    return result


def summarize_preview(text: str, limit: int = UNTITLED_PREVIEW_CHARS) -> str:
    clean = " ".join(text.strip().split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def build_known_issues_index(lines: list[str]) -> list[str]:
    """Extract headings and 1-line entries (bold titles or ~120-char previews) with line ranges."""
    out: list[str] = []
    annotated = list(iter_annotated_lines(lines))
    n = len(annotated)
    i = 0
    while i < n:
        idx, line, in_fence, in_comment = annotated[i]
        if in_fence or in_comment:
            i += 1
            continue
        hm = HEADING_RE.match(line)
        if hm:
            hashes, title = hm.group(1), hm.group(2).strip()
            out.append(f"{hashes} {title} (L{idx})")
            i += 1
            continue
        bm = BULLET_RE.match(line)
        if bm:
            start = idx
            body = bm.group(1).strip()
            j = i + 1
            while j < n:
                _, next_line, next_in_fence, next_in_comment = annotated[j]
                if next_in_fence:
                    j += 1
                    continue
                if next_in_comment:
                    break
                if HEADING_RE.match(next_line) or BULLET_RE.match(next_line):
                    break
                if next_line.strip() == "":
                    # Peek ahead: if next non-empty line is indented (including an indented fence), stay in bullet
                    k = j + 1
                    while k < n and annotated[k][1].strip() == "":
                        k += 1
                    if k < n and not annotated[k][3] and annotated[k][1].startswith(("  ", "\t")):
                        j += 1
                        continue
                    break
                j += 1
            end = annotated[j - 1][0]
            while end > start and lines[end - 1].strip() == "":
                end -= 1
            loc = f"L{start}" if end == start else f"L{start}-L{end}"
            tm = BOLD_TITLE_RE.match(body)
            if tm:
                label = f"**{tm.group(1).strip()}**"
            else:
                label = summarize_preview(body)
            out.append(f"- [{loc}] {label}")
            i = j
            continue
        # Non-bullet prose paragraph (excluding H1 title)
        stripped = line.strip()
        if stripped and not stripped.startswith("# "):
            start = idx
            j = i + 1
            while j < n:
                _, next_line, next_in_fence, next_in_comment = annotated[j]
                if next_in_fence or next_in_comment or next_line.strip() == "":
                    break
                if HEADING_RE.match(next_line) or BULLET_RE.match(next_line):
                    break
                j += 1
            end = annotated[j - 1][0]
            loc = f"L{start}" if end == start else f"L{start}-L{end}"
            out.append(f"- [{loc}] {summarize_preview(stripped)}")
            i = j
            continue
        i += 1
    return out


def resolve_memory_dir(target: Path) -> Path:
    candidate = target / "documentation" / "Memory"
    if candidate.is_dir():
        return candidate
    return target


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print tiered Memory Bank briefing (Hot Core + line-indexed maps)."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Project root or documentation/Memory directory (default: .)",
    )
    args = parser.parse_args()

    mem_dir = resolve_memory_dir(Path(args.path))
    if not mem_dir.is_dir():
        print(f"[Memory Bank: Missing] Directory not found: {mem_dir}")
        return 1

    existing = [f for f in CORE_FILES if (mem_dir / f).is_file()]
    if not existing:
        print(f"[Memory Bank: Missing] No core Memory Bank files in {mem_dir}")
        return 1

    missing = [f for f in CORE_FILES if f not in existing]
    status = "Active" if not missing else "Incomplete"

    try:
        contents: dict[str, str] = {f: read_utf8(mem_dir / f) for f in existing}
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: failed to read Memory Bank file: {exc}", file=sys.stderr)
        return 2

    total_bytes = sum(len(c.encode("utf-8")) for c in contents.values())
    body_parts: list[str] = []

    # 1. Hot Core (full content)
    body_parts.append("=== HOT CORE (loaded in full) ===")
    for name in HOT_CORE_FILES:
        if name in contents:
            body_parts.append(f"\n--- {name} ---")
            body_parts.append(contents[name].rstrip())

    # 2. known-issues.md index
    if "known-issues.md" in contents:
        ki_lines = contents["known-issues.md"].splitlines()
        ki_index = build_known_issues_index(ki_lines)
        body_parts.append(
            f"\n=== KNOWN ISSUES INDEX (known-issues.md: {len(ki_lines)} lines, "
            f"{len(contents['known-issues.md'].encode('utf-8')) / 1024:.1f} KB) ==="
        )
        body_parts.append(
            "Scan every title below; read the full line range in known-issues.md for any entry relevant to your task."
        )
        body_parts.extend(ki_index if ki_index else ["(no entries)"])

    # 3. architecture.md overview + H2 index
    if "architecture.md" in contents:
        arch_lines = contents["architecture.md"].splitlines()
        arch_sections = section_ranges(arch_lines)
        body_parts.append(
            f"\n=== ARCHITECTURE MAP (architecture.md: {len(arch_lines)} lines, "
            f"{len(contents['architecture.md'].encode('utf-8')) / 1024:.1f} KB) ==="
        )
        overview = next((s for s in arch_sections if s[0].lower() == "overview"), None)
        if overview:
            _, s_start, s_end = overview
            ov_body = arch_lines[s_start - 1 : s_end]
            if len(ov_body) > MAX_OVERVIEW_LINES:
                body_parts.extend(ov_body[:MAX_OVERVIEW_LINES])
                body_parts.append(
                    f"... (Overview truncated at {MAX_OVERVIEW_LINES} lines; read L{s_start}-L{s_end})"
                )
            else:
                body_parts.extend(ov_body)
            body_parts.append("")
        body_parts.append("Sections (read on demand by line range):")
        if arch_sections:
            for title, s_start, s_end in arch_sections:
                body_parts.append(f"- [L{s_start}-L{s_end}] ## {title}")
        else:
            body_parts.append("(no H2 headings found)")

    # 4. tech.md H2 index
    if "tech.md" in contents:
        tech_lines = contents["tech.md"].splitlines()
        tech_sections = section_ranges(tech_lines)
        body_parts.append(
            f"\n=== TECH STACK MAP (tech.md: {len(tech_lines)} lines, "
            f"{len(contents['tech.md'].encode('utf-8')) / 1024:.1f} KB — read on demand) ==="
        )
        if tech_sections:
            for title, s_start, s_end in tech_sections:
                body_parts.append(f"- [L{s_start}-L{s_end}] ## {title}")
        else:
            body_parts.append("(no H2 headings found)")

    # 5. progress.md summary pointer (not auto-loaded)
    if "progress.md" in contents:
        prog_lines = contents["progress.md"].splitlines()
        prog_sections = section_ranges(prog_lines)
        latest = (
            f"latest: ## {prog_sections[0][0]} at L{prog_sections[0][1]}"
            if prog_sections
            else "no dated headings"
        )
        body_parts.append(
            f"\n=== PROGRESS (not auto-loaded) ===\n"
            f"- progress.md: {len(prog_lines)} lines, "
            f"{len(contents['progress.md'].encode('utf-8')) / 1024:.1f} KB ({latest}); open only when historical timeline is needed."
        )

    body = "\n".join(body_parts) + "\n"
    header = f"[Memory Bank: {status}] ({mem_dir})"
    if missing:
        header += f" — missing: {', '.join(missing)}"

    warn_line = ""
    if len(body) > LARGE_OUTPUT_WARN_CHARS:
        warn_line = (
            f"\n[WARN: briefing is {len(body):,} chars (> {LARGE_OUTPUT_WARN_CHARS:,}); "
            f"if tool output was truncated or saved to a file, read all of it in chunks before continuing so you do not miss the Known Issues Index.]"
        )

    combined = f"{header}{warn_line}\n\n{body}"
    out_bytes = len(combined.encode("utf-8"))
    footer = (
        f"\n[Memory Bank Diet: loaded {out_bytes / 1024:.1f} KB / {total_bytes / 1024:.1f} KB total "
        f"({100.0 * out_bytes / total_bytes:.0f}%)]"
        if total_bytes > 0
        else ""
    )
    try:
        print(combined + footer)
    except BrokenPipeError:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
