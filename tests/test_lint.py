import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from promptlint.cli import main
from promptlint.lint import estimate_tokens, lint_text
from promptlint.model import LintConfig

SAMPLE = """# RPC helper prompt

Route requests to the right endpoint.

## Tools

## Tools

Use the retry wrapper for 429 responses.
"""


class LintRulesTest(unittest.TestCase):
    def test_duplicate_heading_reported(self):
        report = lint_text("prompts/rpc.md", SAMPLE, LintConfig())
        codes = [issue.code for issue in report.issues]
        self.assertIn("PL002", codes)

    def test_empty_section_reported(self):
        report = lint_text("prompts/rpc.md", SAMPLE, LintConfig())
        messages = [issue.message for issue in report.issues]
        self.assertTrue(any("Tools" in message for message in messages))

    def test_long_line_reported(self):
        text = "# Title\n\n" + "x" * 60 + "\n"
        report = lint_text("prompts/long.md", text, LintConfig(max_line=40))
        self.assertIn("PL003", [issue.code for issue in report.issues])

    def test_token_budget_reported(self):
        text = "# Title\n\n" + ("word " * 400) + "\n"
        report = lint_text("prompts/big.md", text, LintConfig(max_tokens=50))
        self.assertIn("PL004", [issue.code for issue in report.issues])

    def test_placeholder_reported(self):
        text = "# Title\n\nCall [[RPC_URL]] before the run.\n"
        report = lint_text("prompts/ph.md", text, LintConfig())
        self.assertIn("PL005", [issue.code for issue in report.issues])

    def test_fenced_heading_is_ignored(self):
        text = "# Title\n\n```\n## Tools\n```\n\nbody\n"
        report = lint_text("prompts/fence.md", text, LintConfig())
        self.assertNotIn("PL002", [issue.code for issue in report.issues])

    def test_clean_file_has_no_issues(self):
        report = lint_text("prompts/ok.md", "# Title\n\nShort body.\n", LintConfig())
        self.assertEqual(report.issues, [])
        self.assertTrue(report.ok)

    def test_estimate_tokens_rounds_up(self):
        self.assertEqual(estimate_tokens("abcde"), 2)
        self.assertEqual(estimate_tokens(""), 0)


class CliTest(unittest.TestCase):
    def test_clean_file_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ok.md"
            path.write_text("# Title\n\nBody.\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(path)])
        self.assertEqual(code, 0)

    def test_json_report_lists_issues(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dup.md"
            path.write_text("# T\n\nintro\n\n## A\n\nfirst\n\n## A\n\nsecond\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(path), "--json"])
            payload = json.loads(buffer.getvalue())
        self.assertEqual(code, 1)
        self.assertEqual(payload["summary"]["error"], 1)

    def test_missing_path_exits_two(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(["/nonexistent/prompt.md"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
