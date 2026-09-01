"""Structural rules applied to prompt markdown files."""

from __future__ import annotations

import math
import re
from pathlib import Path

from .model import FileReport, Issue, LintConfig

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
PLACEHOLDER_RE = re.compile(r"\[\[[A-Z][A-Z0-9_]*\]\]")


def estimate_tokens(text: str) -> int:
    """Rough token estimate of four characters per token."""
    return math.ceil(len(text) / 4)


def collect_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Return (line number, level, title) for ATX headings outside fences."""
    headings: list[tuple[int, int, str]] = []
    in_fence = False
    for number, line in enumerate(lines, start=1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            headings.append((number, len(match.group(1)), match.group(2).strip()))
    return headings


def find_empty_sections(
    lines: list[str], headings: list[tuple[int, int, str]]
) -> list[tuple[int, str]]:
    """Find headings with no content before the next heading."""
    empty: list[tuple[int, str]] = []
    for index, (number, _level, title) in enumerate(headings):
        if index + 1 < len(headings):
            stop = headings[index + 1][0] - 1
        else:
            stop = len(lines)
        body = [line for line in lines[number:stop] if line.strip()]
        if not body:
            empty.append((number, title))
    return empty


def find_duplicate_headings(
    headings: list[tuple[int, int, str]], config: LintConfig
) -> list[tuple[int, str]]:
    """Report repeated titles after case and whitespace normalization."""
    if config.allow_duplicate_headings:
        return []
    seen: dict[str, int] = {}
    duplicates: list[tuple[int, str]] = []
    for number, _level, title in headings:
        key = " ".join(title.lower().split())
        if key in seen:
            duplicates.append((number, title))
        else:
            seen[key] = number
    return duplicates


def find_long_lines(lines: list[str], config: LintConfig) -> list[tuple[int, int]]:
    """Report lines above the configured width."""
    return [
        (number, len(line))
        for number, line in enumerate(lines, start=1)
        if len(line) > config.max_line
    ]


def find_placeholders(lines: list[str]) -> list[tuple[int, str]]:
    """Report unfilled [[TOKEN]] markers."""
    found: list[tuple[int, str]] = []
    for number, line in enumerate(lines, start=1):
        for match in PLACEHOLDER_RE.finditer(line):
            found.append((number, match.group(0)))
    return found


def lint_text(path: str, text: str, config: LintConfig) -> FileReport:
    """Run every rule against one prompt file."""
    lines = text.splitlines()
    report = FileReport(path=path, tokens=estimate_tokens(text))
    headings = collect_headings(lines)
    for number, title in find_empty_sections(lines, headings):
        report.issues.append(Issue("PL001", "error", path, number, f"empty section: {title}"))
    for number, title in find_duplicate_headings(headings, config):
        report.issues.append(Issue("PL002", "error", path, number, f"duplicate heading: {title}"))
    for number, length in find_long_lines(lines, config):
        report.issues.append(Issue("PL003", "warn", path, number, f"line has {length} characters"))
    if report.tokens > config.max_tokens:
        message = f"{report.tokens} tokens exceed budget {config.max_tokens}"
        report.issues.append(Issue("PL004", "error", path, 1, message))
    for number, token in find_placeholders(lines):
        report.issues.append(Issue("PL005", "warn", path, number, f"unresolved placeholder: {token}"))
    report.issues.sort(key=lambda issue: (issue.line, issue.code))
    return report


def lint_path(path: str | Path, config: LintConfig) -> FileReport:
    """Read a file from disk and lint it."""
    target = Path(path)
    return lint_text(str(target), target.read_text(encoding="utf-8"), config)
