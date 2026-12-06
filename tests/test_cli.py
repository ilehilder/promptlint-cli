import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from promptlint.cli import main


class DirectoryScanTest(unittest.TestCase):
    def test_directory_scans_markdown_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# A\n\nbody\n", encoding="utf-8")
            (root / "notes.txt").write_text("# B\n\n## B\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([tmp, "--json"])
            payload = json.loads(buffer.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(len(payload["files"]), 1)

    def test_empty_directory_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([tmp])
        self.assertEqual(code, 2)


class FailOnTest(unittest.TestCase):
    def test_warn_threshold_fails_on_long_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "long.md"
            path.write_text("# T\n\n" + "y" * 60 + "\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(path), "--max-line", "30", "--fail-on", "warn"])
        self.assertEqual(code, 1)

    def test_never_threshold_keeps_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dup.md"
            path.write_text("# T\n\n## A\n\nx\n\n## A\n\ny\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(path), "--fail-on", "never"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
