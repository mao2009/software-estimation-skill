#!/usr/bin/env python3
"""Validate the repository structure of the Agent Skill.

Checks required files, SKILL.md frontmatter, JSON syntax, empty directories,
and the shape of the example directories. No third-party dependencies.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "SKILL.md",
    "README.md",
    "README.ja.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "references/estimation-methodology.md",
    "references/cognitive-effort.md",
    "references/complexity-assessment.md",
    "references/risk-assessment.md",
    "references/quality-assurance.md",
    "references/pricing-policy.md",
    "references/localization.md",
    "references/security.md",
    "schemas/estimation-policy.schema.json",
    "schemas/estimate.schema.json",
    "templates/estimation-policy.example.json",
    "templates/internal-estimate.md",
    "templates/customer-estimate.md",
    "scripts/validate_estimate.py",
    "scripts/validate_structure.py",
    "scripts/check_markdown.py",
    "scripts/check_secrets.py",
    ".github/workflows/ci.yml",
]

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache"}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    block = text[4:end]
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if not line or line.startswith((" ", "\t", "#")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields, text[end + 5 :]


def iter_files(root: Path):
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            yield path


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    for relative in REQUIRED_FILES:
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"missing required file: {relative}")
        elif path.stat().st_size == 0:
            errors.append(f"required file is empty: {relative}")

    skill_path = ROOT / "SKILL.md"
    if skill_path.is_file():
        fields, _ = parse_frontmatter(skill_path.read_text(encoding="utf-8"))
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not NAME_RE.fullmatch(name) or len(name) > 64:
            errors.append(f"SKILL.md: invalid name {name!r}")
        if not description:
            errors.append("SKILL.md: description is required")
        elif len(description) > 1024:
            errors.append("SKILL.md: description exceeds 1024 characters")
        if "license" not in fields:
            warnings.append("SKILL.md: no license field")
        if "metadata" not in fields:
            warnings.append("SKILL.md: no metadata field")

    for path in iter_files(ROOT):
        relative = path.relative_to(ROOT)
        if path.suffix == ".json":
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append(f"{relative}: invalid JSON: {exc}")

    for directory in sorted(p for p in ROOT.rglob("*") if p.is_dir()):
        if any(part in SKIP_DIRS for part in directory.parts):
            continue
        if not any(directory.iterdir()):
            errors.append(f"empty directory: {directory.relative_to(ROOT)}")

    for language in ("en", "ja", "de", "mixed-language"):
        directory = ROOT / "examples" / language
        if not directory.is_dir():
            errors.append(f"missing example directory: examples/{language}")
            continue
        for name in ("request.md", "policy.json"):
            if not (directory / name).is_file():
                errors.append(f"missing examples/{language}/{name}")
    if not (ROOT / "examples" / "en" / "estimate.json").is_file():
        errors.append("missing examples/en/estimate.json")

    for schema_name in ("estimation-policy.schema.json", "estimate.schema.json"):
        schema_path = ROOT / "schemas" / schema_name
        if schema_path.is_file():
            try:
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            for key in ("$schema", "$id", "title", "type"):
                if key not in schema:
                    errors.append(f"schemas/{schema_name}: missing {key}")

    for message in warnings:
        print(f"WARN  {message}")
    for message in errors:
        print(f"ERROR {message}")
    print(f"structure: {'OK' if not errors else 'FAILED'}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
