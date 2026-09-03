"""Command line entry point for the prompt linter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .lint import lint_path
from .model import FileReport, LintConfig, count_severities

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the promptlint command."""
    parser = argparse.ArgumentParser(
        prog="promptlint",
        description="Lint prompt markdown files for structural problems.",
    )
    parser.add_argument("paths", nargs="+", help="prompt files or directories")
    parser.add_argument("--max-tokens", type=int, default=800, help="token budget per file")
    parser.add_argument("--max-line", type=int, default=120, help="maximum line width")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument(
        "--fail-on",
        choices=("error", "warn", "never"),
        default="error",
        help="lowest severity that makes the run exit non-zero",
    )
    return parser


def collect_files(raw_paths: list[str]) -> tuple[list[Path], list[str]]:
    """Split arguments into markdown files and missing paths."""
    files: list[Path] = []
    missing: list[str] = []
    for raw in raw_paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.rglob("*.md")))
        elif path.is_file():
            files.append(path)
        else:
            missing.append(raw)
    return files, missing


def decide_exit(counts: dict[str, int], fail_on: str) -> int:
    """Translate severity counts into a process exit code."""
    if fail_on == "never":
        return EXIT_OK
    if fail_on == "warn":
        triggered = counts.get("error", 0) + counts.get("warn", 0)
    else:
        triggered = counts.get("error", 0)
    return EXIT_FINDINGS if triggered else EXIT_OK


def print_text(reports: list[FileReport]) -> None:
    """Print one line per issue plus a per-file summary."""
    for report in reports:
        for issue in report.issues:
            print(f"{issue.path}:{issue.line}: {issue.code} {issue.message}")
        print(f"{report.path}: {len(report.issues)} issue(s), {report.tokens} tokens")


def print_json(reports: list[FileReport]) -> None:
    """Print the machine readable report."""
    payload = {
        "summary": count_severities(reports),
        "files": [report.as_dict() for report in reports],
    }
    print(json.dumps(payload, indent=2))


def main(argv: list[str] | None = None) -> int:
    """Run the linter and return the process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = LintConfig(max_tokens=args.max_tokens, max_line=args.max_line)
    except ValueError as exc:
        print(f"promptlint: {exc}", file=sys.stderr)
        return EXIT_USAGE
    files, missing = collect_files(args.paths)
    for item in missing:
        print(f"promptlint: no such file or directory: {item}", file=sys.stderr)
    if missing:
        return EXIT_USAGE
    if not files:
        print("promptlint: no markdown files matched", file=sys.stderr)
        return EXIT_USAGE
    reports = [lint_path(path, config) for path in files]
    if args.json:
        print_json(reports)
    else:
        print_text(reports)
    return decide_exit(count_severities(reports), args.fail_on)


if __name__ == "__main__":
    raise SystemExit(main())
