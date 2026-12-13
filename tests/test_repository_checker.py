"""Offline tests; no plugin imports or external service requests."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import check_repository


class RepositoryCheckerTests(unittest.TestCase):
    def run_fixture(self, files):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, content in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with patch.object(check_repository, "ROOT", root):
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    result = check_repository.main()
            return result, stdout.getvalue(), stderr.getvalue()

    def test_valid_repository(self):
        result, output, errors = self.run_fixture({
            "app.py": "x = 1\n",
            "README.md": "[License](LICENSE)\n",
            "LICENSE": "fixture\n",
        })
        self.assertEqual(result, 0)
        self.assertIn("1 Python files and 1 relative", output)
        self.assertEqual(errors, "")

    def test_syntax_error(self):
        result, _, errors = self.run_fixture({"bad.py": "def broken(\n"})
        self.assertEqual(result, 1)
        self.assertIn("bad.py", errors)

    def test_missing_link(self):
        result, _, errors = self.run_fixture({"README.md": "[Missing](missing.md)\n"})
        self.assertEqual(result, 1)
        self.assertIn("missing missing.md", errors)

    def test_image_and_nested_link(self):
        result, _, errors = self.run_fixture({
            "docs/README.md": '<img src="../assets/banner.png">\n[Notes](notes.md#intro)',
            "assets/banner.png": "",
            "docs/notes.md": "# Intro\n",
        })
        self.assertEqual(result, 0)
        self.assertEqual(errors, "")

    def test_malformed_url(self):
        result, _, errors = self.run_fixture({
            "README.md": "[Malformed](https://[invalid)\n",
        })
        self.assertEqual(result, 1)
        self.assertIn("malformed URL", errors)

    def test_invalid_utf8_documentation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_bytes(b"\xff")
            stderr = io.StringIO()
            with patch.object(check_repository, "ROOT", root):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                    self.assertEqual(check_repository.main(), 1)
            self.assertIn("unreadable documentation", stderr.getvalue())

    def test_skip_external_links_and_venv(self):
        result, output, _ = self.run_fixture({
            "README.md": "[External](https://example.com/)\n[Anchor](#intro)",
            ".venv/broken.py": "def bad(\n",
        })
        self.assertEqual(result, 0)
        self.assertIn("0 Python files and 0 relative", output)


if __name__ == "__main__":
    unittest.main()
