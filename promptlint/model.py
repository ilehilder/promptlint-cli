"""Dataclasses shared by the prompt linter."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

SEVERITIES = ("error", "warn", "info")


@dataclass(frozen=True)
class Issue:
    """A single finding tied to a file and a line number."""

    code: str
    severity: str
    path: str
    line: int
    message: str

    def as_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "message": self.message,
        }


@dataclass
class LintConfig:
    """Thresholds applied to every file in a run."""

    max_tokens: int = 800
    max_line: int = 120
    allow_duplicate_headings: bool = False

    def __post_init__(self) -> None:
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if self.max_line < 20:
            raise ValueError("max_line must be at least 20")


@dataclass
class FileReport:
    """Collected findings for one prompt file."""

    path: str
    tokens: int = 0
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, object]:
        return {
            "path": self.path,
            "tokens": self.tokens,
            "ok": self.ok,
            "issues": [issue.as_dict() for issue in self.issues],
        }


def count_severities(reports: Iterable[FileReport]) -> dict[str, int]:
    """Count issues per severity across a run."""
    counts = {severity: 0 for severity in SEVERITIES}
    for report in reports:
        for issue in report.issues:
            counts[issue.severity] = counts.get(issue.severity, 0) + 1
    return counts
