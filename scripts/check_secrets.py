#!/usr/bin/env python3
"""Scan repository text for common credential patterns.

Findings never include the matched secret itself - only the pattern name,
file, and line number. Lines that contain an explicit placeholder marker
(for example EXAMPLE or REDACTED) are ignored so fictional fixtures stay
usable.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("openai-key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
]

ALLOW_MARKERS = ("EXAMPLE", "example", "not-a-real", "REDACTED", "redacted", "placeholder", "PLACEHOLDER")
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache", ".venv", "venv"}
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf", ".zip",
    ".gz", ".tar", ".whl", ".so", ".dll", ".exe", ".bin", ".pyc", ".woff",
    ".woff2", ".ttf", ".otf", ".mp3", ".mp4", ".mov", ".sqlite", ".db",
}
MAX_BYTES = 2_000_000


def iter_text_files(root: Path):
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() in BINARY_SUFFIXES:
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                continue
        except OSError:
            continue
        yield path


def scan_text(text: str, display_path: str) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for name, pattern in PATTERNS:
            match = pattern.search(line)
            if match is None:
                continue
            # Ignore only when the candidate token itself is an explicit
            # placeholder, never merely because the surrounding line mentions
            # "example".
            if any(marker in match.group(0) for marker in ALLOW_MARKERS):
                continue
            findings.append({"pattern": name, "path": display_path, "line": line_number})
    return findings


def scan_paths(paths: list[Path], root: Path | None = None) -> list[dict[str, object]]:
    findings: list[dict[str, object]] = []
    for path in paths:
        if path.is_dir():
            files = list(iter_text_files(path))
            base = root or path
        else:
            files = [path]
            base = root or path.parent
        for file_path in files:
            try:
                text = file_path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            try:
                display = str(file_path.relative_to(base))
            except ValueError:
                display = str(file_path)
            findings.extend(scan_text(text, display))
    return findings


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    paths = [Path(arg) for arg in argv] or [ROOT]
    findings = scan_paths(paths, root=ROOT)
    for finding in findings:
        print(f"ERROR {finding['pattern']} in {finding['path']}:{finding['line']}")
    print(f"secrets: {'OK' if not findings else 'FAILED'}")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
