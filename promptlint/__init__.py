"""Structural linter for prompt markdown files."""

from .lint import estimate_tokens, lint_path, lint_text
from .model import FileReport, Issue, LintConfig

__all__ = [
    "FileReport",
    "Issue",
    "LintConfig",
    "estimate_tokens",
    "lint_path",
    "lint_text",
]
__version__ = "0.1.0"
