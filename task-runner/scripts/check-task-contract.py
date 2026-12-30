#!/usr/bin/env python3
"""Deterministic contract checker for Task documents.

Exit codes:
  0 = PASS (size & structure OK; runner still verifies no hidden function bodies)
  1 = FAIL (structural error, diff block, or fenced-code limit exceeded)
  2 = ERROR (bad arguments, missing/unreadable/non-UTF-8 file, or runtime error)
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MAX_BLOCK = 40
DEFAULT_MAX_FENCED = 120
DEFAULT_WARN_TOTAL = 600

FENCE_OPEN_RE = re.compile(r"^( *)(`{3,}|~{3,})(.*)$")
OUTCOME_HEADING_RE = re.compile(
    r"^ {0,3}##[ \t]+Outcome[ \t]*(?:#+[ \t]*)?$", re.IGNORECASE
)
DIFF_HUNK_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+\d+(?:,\d+)?\s+@@")


@dataclass
class FenceBlock:
    start_line: int
    end_line: int
    lang: str
    content_lines: int
    is_mermaid: bool
    is_diff: bool


def strip_up_to_indent(line: str, max_spaces: int) -> str:
    removed = 0
    while removed < max_spaces and removed < len(line) and line[removed] == " ":
        removed += 1
    return line[removed:]


def parse_document(text: str) -> tuple[int, bool, list[FenceBlock], int | None]:
    lines = text.splitlines()
    total_lines = len(lines)
    has_outcome = False
    blocks: list[FenceBlock] = []

    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_indent = 0
    fence_start = 0
    fence_lang = ""
    fence_content_lines = 0
    fence_is_diff = False

    for idx, line in enumerate(lines, start=1):
        if not in_fence:
            if OUTCOME_HEADING_RE.match(line):
                has_outcome = True
                continue
            m = FENCE_OPEN_RE.match(line)
            if m and not (m.group(2)[0] == "`" and "`" in m.group(3)):
                indent_str, marker, rest = m.group(1), m.group(2), m.group(3).strip()
                lang = rest.split()[0].lower() if rest else ""
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                fence_indent = len(indent_str)
                fence_start = idx
                fence_lang = lang
                fence_content_lines = 0
                fence_is_diff = lang in {"diff", "patch"}
        else:
            max_close_indent = fence_indent + 3
            close_re = re.compile(
                rf"^ {{0,{max_close_indent}}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$"
            )
            if close_re.match(line):
                blocks.append(
                    FenceBlock(
                        start_line=fence_start,
                        end_line=idx,
                        lang=fence_lang or "(untagged)",
                        content_lines=fence_content_lines,
                        is_mermaid=(fence_lang == "mermaid"),
                        is_diff=fence_is_diff,
                    )
                )
                in_fence = False
            else:
                fence_content_lines += 1
                stripped = strip_up_to_indent(line, fence_indent)
                if stripped.startswith("diff --git ") or DIFF_HUNK_RE.match(stripped):
                    fence_is_diff = True

    unclosed_start = fence_start if in_fence else None
    return total_lines, has_outcome, blocks, unclosed_start


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check Task contract structure and fenced code limits."
    )
    parser.add_argument("path", help="Path to the Task markdown document")
    parser.add_argument(
        "--max-block",
        type=int,
        default=DEFAULT_MAX_BLOCK,
        help=f"Max lines in any single non-Mermaid fenced block (default: {DEFAULT_MAX_BLOCK})",
    )
    parser.add_argument(
        "--max-fenced",
        type=int,
        default=DEFAULT_MAX_FENCED,
        help=f"Max total non-Mermaid fenced lines (default: {DEFAULT_MAX_FENCED})",
    )
    parser.add_argument(
        "--warn-total",
        type=int,
        default=DEFAULT_WARN_TOTAL,
        help=f"Soft warning threshold for total lines (default: {DEFAULT_WARN_TOTAL})",
    )
    args = parser.parse_args()

    doc_path = Path(args.path)
    if not doc_path.is_file():
        print(f"ERROR: file not found: {doc_path}", file=sys.stderr)
        return 2

    try:
        text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read {doc_path}: {exc}", file=sys.stderr)
        return 2

    total_lines, has_outcome, blocks, unclosed_start = parse_document(text)

    non_mermaid = [b for b in blocks if not b.is_mermaid]
    mermaid_lines = sum(b.content_lines for b in blocks if b.is_mermaid)
    fenced_code_lines = sum(b.content_lines for b in non_mermaid)
    max_block_lines = max((b.content_lines for b in non_mermaid), default=0)

    hard_errors: list[str] = []
    waivable_errors: list[str] = []
    warnings: list[str] = []

    if not has_outcome:
        hard_errors.append("missing `## Outcome` heading (non-waivable)")

    if unclosed_start is not None:
        hard_errors.append(
            f"unclosed code fence starting at line {unclosed_start} (non-waivable)"
        )

    diff_blocks = [b for b in non_mermaid if b.is_diff]
    for b in diff_blocks:
        hard_errors.append(
            f"diff/patch block at lines {b.start_line}-{b.end_line} (non-waivable)"
        )

    over_blocks = [b for b in non_mermaid if b.content_lines > args.max_block]
    for b in over_blocks:
        waivable_errors.append(
            f"block lines {b.start_line}-{b.end_line} ({b.lang}) has {b.content_lines} lines > {args.max_block} (waivable only for pure type/schema contracts)"
        )

    if fenced_code_lines > args.max_fenced:
        ranges = ", ".join(
            f"L{b.start_line}-L{b.end_line}({b.content_lines})" for b in non_mermaid
        )
        waivable_errors.append(
            f"total fenced code {fenced_code_lines} > {args.max_fenced} [{ranges}] (waivable only for pure type/schema contracts)"
        )

    if total_lines > args.warn_total:
        warnings.append(
            f"total_lines={total_lines} > {args.warn_total}: check for repetitive prose or restated parent sections (link them instead); never cut requirements, exact rule values, or edge cases, and never split the Task document"
        )

    status = "FAIL" if (hard_errors or waivable_errors) else "PASS"
    print(
        f"{status} | total_lines={total_lines} | fenced_code_lines={fenced_code_lines}/{args.max_fenced} "
        f"| max_block_lines={max_block_lines}/{args.max_block} | mermaid_ignored={mermaid_lines} "
        f"| outcome_heading={'yes' if has_outcome else 'no'}"
    )
    for err in hard_errors:
        print(f"HARD_FAIL: {err}")
    for err in waivable_errors:
        print(f"WAIVABLE_FAIL: {err}")
    for warn in warnings:
        print(f"WARN: {warn}")

    return 1 if status == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
