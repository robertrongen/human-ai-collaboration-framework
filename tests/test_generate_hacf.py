"""Exercise the consolidated download CLI with exact synthetic Git blobs."""
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GENERATOR = Path(__file__).resolve().parents[1] / "scripts" / "generate-hacf.py"
SOURCES = (
    "README.md",
    "project-configuration.md",
    "framework/core.md",
    "framework/practices.md",
    "framework/methodology.md",
    "framework/resources.md",
    "framework/roles.md",
    "LICENSE",
)
DATE = "2026-12-01T10:15:00+00:00"


class GenerateHacfTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        self.output = root / "HACF.md"
        self.git("init", "--quiet")
        self.git("config", "core.autocrlf", "false")
        self.contents = {path: f"# {path} — original\r\n\r\nExact source".encode() for path in SOURCES}
        for path, data in self.contents.items():
            destination = self.repo / path
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(data)
        (self.repo / "source").mkdir()
        (self.repo / "source" / "private.md").write_bytes(b"private project record")
        (self.repo / "OTHER.md").write_bytes(b"other non-allowlisted text")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "Fixture")
        self.commit = self.git("rev-parse", "HEAD").decode().strip()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.repo, env=self.git_env(),
        )

    @staticmethod
    def git_env():
        return {**os.environ, "GIT_AUTHOR_DATE": DATE, "GIT_COMMITTER_DATE": DATE}

    def generate(self, revision):
        return subprocess.run(
            [sys.executable, "-B", str(GENERATOR), "--repo", str(self.repo),
             "--commit", revision, "--output-dir", str(self.output.parent)],
            capture_output=True,
        )

    def test_exact_content_order_provenance_and_allowlist(self):
        result = self.generate(self.commit)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = self.output.read_bytes()
        header, _, _ = output.partition(b"\n\n---\n\n")
        self.assertIn(self.commit.encode(), header)
        date_line = next(line for line in header.decode().splitlines() if line.startswith("- Source commit date: "))
        self.assertEqual(datetime.fromisoformat(date_line.removeprefix("- Source commit date: ")), datetime.fromisoformat(DATE))
        self.assertIn(b"https://github.com/robertrongen/human-ai-collaboration-framework", header)
        contents = "\n".join(f"- `{path}`" for path in SOURCES).encode()
        self.assertIn(b"## Contents\n\n" + contents, header)
        expected = b"".join(
            f"\n\n---\n\n## Source: `{path}`\n\n".encode() + self.contents[path]
            for path in SOURCES
        )
        self.assertEqual(output[len(header):], expected)
        self.assertNotIn(b"private project record", output)
        self.assertNotIn(b"other non-allowlisted text", output)

    def test_repeated_build_uses_commit_even_with_unpublished_changes(self):
        first = self.generate(self.commit)
        self.assertEqual(first.returncode, 0, first.stderr)
        original = self.output.read_bytes()
        (self.repo / "README.md").write_bytes(b"unpublished revision")
        (self.repo / "framework" / "roles.md").unlink()
        second = self.generate(self.commit)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.output.read_bytes(), original)

    def test_rejects_invalid_revision_or_missing_required_file(self):
        (self.repo / "LICENSE").unlink()
        self.git("add", "-u")
        self.git("commit", "--quiet", "-m", "Remove required source")
        incomplete = self.git("rev-parse", "HEAD").decode().strip()
        blob = self.git("rev-parse", "HEAD:README.md").decode().strip()
        for revision, diagnostic in (
            ("main", b"full Git commit SHA"),
            ("0" * 40, b"Git could not read"),
            (blob, b"full Git commit SHA"),
            (incomplete, b"LICENSE"),
        ):
            with self.subTest(revision=revision):
                result = self.generate(revision)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr)
                self.assertFalse(self.output.exists())
