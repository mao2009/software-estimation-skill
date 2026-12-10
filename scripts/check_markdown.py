#!/usr/bin/env python3
"""Lightweight Markdown checks without third-party dependencies.

Checks balanced code fences, tab-free prose, and that relative Markdown links
point to existing files.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def markdown_files(root: Path):
    for path in root.rglob("*.md"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        yield path


def check_file(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    relative = path.relative_to(ROOT)
    fences = [line for line in text.splitlines() if line.lstrip().startswith("```")]
    if len(fences) % 2 != 0:
        errors.append(f"{relative}: unbalanced code fences ({len(fences)})")

    in_fence = False
    for line_number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and "\t" in line:
            errors.append(f"{relative}:{line_number}: tab outside a code block")

    for match in LINK_RE.finditer(text):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#", "{{")):
            continue
        target = target.split("#", 1)[0].strip()
        if not target or "<" in target:
            continue
        resolved = (path.parent / target).resolve()
        if not resolved.exists():
            errors.append(f"{relative}: link target does not exist: {target}")
    return errors


def main() -> int:
    errors: list[str] = []
    for path in markdown_files(ROOT):
        errors.extend(check_file(path))
    for error in errors:
        print(f"ERROR {error}")
    print(f"markdown: {'OK' if not errors else 'FAILED'}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
