"""Synthetic repositories only; fixture commits never touch the framework repository."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from html.parser import HTMLParser

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from publication_common import Invalid, allowlist, digest, encode, registry
from publication_render import render
build = runpy.run_path(str(SCRIPTS / "build-publication.py"))["build"]
verify = runpy.run_path(str(SCRIPTS / "verify-publication.py"))["verify"]


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="publication-tests-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "core.autocrlf", "false")
        (self.repo / "README.md").write_bytes(b"# First\r\n\r\n[Self](README.md#first)\r\n[Gap](missing.md)\r\n")
        (self.repo / "LICENSE").write_bytes(b"Synthetic license\n")
        (self.repo / "excluded.md").write_bytes(b"# Excluded\n\n## Detail\n")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture one")
        self.sha1 = self.git("rev-parse", "HEAD").strip()
        (self.repo / "README.md").write_bytes(b"# Second\n\n<script>alert(1)</script>\n[Bad](javascript:alert)\n")
        (self.repo / "EXTRA.md").write_bytes(b"# Extra\n\nAdditional synthetic document.\n")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture two")
        self.sha2 = self.git("rev-parse", "HEAD").strip()
        self.paths = ["LICENSE", "README.md"]
        self.reg = {"schema_version": 2, "publication_type": "synthetic-test", "source_repository": "fixture/test",
                    "latest": "one", "releases": [{"id": "one", "source_commit": self.sha1, "timestamp": "2000-01-01T00:00:00Z", "documents": self.paths.copy()}]}
        self.out = self.root / "out"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE).decode()

    def make(self, output=None, reg=None, previous=None):
        return build(self.repo, self.paths, reg or self.reg, output or self.out, previous)

    def check(self, reg=None, previous=None):
        return verify(self.repo, self.out, self.paths, reg or self.reg, previous)

    def two(self):
        reg = copy.deepcopy(self.reg)
        reg["releases"].append({"id": "two", "source_commit": self.sha2, "timestamp": "2000-01-02T00:00:00Z", "documents": self.paths.copy()})
        return reg

    def test_T01_exact_commit(self):
        self.make()
        self.check()

    def test_T02_invalid_unavailable(self):
        for sha in ("main", "a" * 40, "a" * 39, self.git("rev-parse", "HEAD:README.md").strip()):
            reg = copy.deepcopy(self.reg)
            reg["releases"][0]["source_commit"] = sha
            file = self.root / "registry.json"
            file.write_bytes(encode(reg))
            with self.assertRaises((Invalid, ValueError)):
                self.make(reg=registry(file))

    def test_T03_dirty_source_T07_exact_bytes(self):
        (self.repo / "README.md").write_bytes(b"PRIVATE UNCOMMITTED CONTENT")
        self.make()
        self.check()
        self.assertEqual((self.out / f"revisions/{self.sha1}/README.md").read_bytes(),
                         self.git("show", f"{self.sha1}:README.md").encode())

    def test_T04_missing_source(self):
        self.paths.append("missing.md")
        self.reg["releases"][0]["documents"] = sorted(self.paths)
        with self.assertRaises(Invalid):
            self.make()
        self.assertFalse(self.out.exists())

    def test_T05_unexpected_output(self):
        self.make()
        (self.out / "extra.txt").write_text("extra")
        with self.assertRaises(Invalid):
            self.check()

    def test_T06_traversal_and_git_symlink(self):
        for p in ("../secret.md", "/secret.md", "C:/secret.md", "a\\b.md", "a/../b.md", "CON.md", "a//b.md"):
            file = self.root / "allow.json"
            file.write_text(json.dumps([p]))
            with self.assertRaises(Invalid):
                allowlist(file)
        blob = self.git("rev-parse", "HEAD:README.md").strip()
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob},link.md")
        self.git("commit", "-qm", "synthetic symlink")
        reg = copy.deepcopy(self.reg)
        reg["releases"][0]["source_commit"] = self.git("rev-parse", "HEAD").strip()
        self.paths.append("link.md")
        reg["releases"][0]["documents"] = sorted(self.paths)
        with self.assertRaises(Invalid):
            self.make(reg=reg)

    def test_T08_unsafe_html_urls(self):
        reg = self.two()
        self.make(reg=reg)
        self.check(reg=reg)
        data = (self.out / f"revisions/{self.sha2}/README.html").read_text()
        self.assertNotIn("<script>", data)
        self.assertNotIn('href="javascript:', data)
        for target in ("javascript:bad", "data:text/html,bad", "//host/path", "file:///x", "\\host\\x"):
            data, issues = render(f"[Bad]({target})".encode(), "README.md", {"README.md": b"# Title"})
            self.assertNotIn(b"<a ", data)
            self.assertTrue(issues)

    def test_T09_history_T11_latest(self):
        self.make()
        previous = self.out
        self.out = self.root / "new"
        reg = self.two()  # explicitly keep older release latest
        self.make(reg=reg, previous=previous)
        manifest = self.check(reg=reg, previous=previous)
        self.assertEqual(manifest["latest"], "one")
        self.assertEqual(len(manifest["releases"]), 2)

    def test_T10_history_mutation(self):
        self.make()
        previous = self.out
        self.out = self.root / "new"
        reg = self.two()
        self.make(reg=reg, previous=previous)
        path = f"revisions/{self.sha1}/README.html"
        (self.out / path).write_bytes(b"<p>changed</p>")
        manifest = json.loads((self.out / "revision.json").read_text())
        next(a for a in manifest["releases"][0]["artifacts"] if a["path"] == path)["sha256"] = digest((self.out/path).read_bytes())
        (self.out / "revision.json").write_bytes(encode(manifest))
        self.check(reg=reg)  # checksums alone cannot establish historical immutability
        with self.assertRaises(Invalid):
            self.check(reg=reg, previous=previous)

    def test_T12_invalid_latest(self):
        reg = self.two()
        reg["latest"] = "absent"
        file = self.root / "bad.json"
        file.write_bytes(encode(reg))
        with self.assertRaises(Invalid):
            registry(file)

    def test_T13_checksum(self):
        self.make()
        (self.out / f"revisions/{self.sha1}/README.md").write_bytes(b"tamper")
        with self.assertRaises(Invalid):
            self.check()

    def test_T14_deterministic(self):
        self.make(reg=self.two())
        other = self.root / "repeat"
        self.make(output=other, reg=self.two())
        self.assertEqual({p.relative_to(self.out).as_posix(): digest(p.read_bytes()) for p in self.out.rglob("*") if p.is_file()},
                         {p.relative_to(other).as_posix(): digest(p.read_bytes()) for p in other.rglob("*") if p.is_file()})

    def test_T15_existing_output(self):
        self.out.mkdir()
        sentinel = self.out / "human.txt"
        sentinel.write_bytes(b"preserve")
        with self.assertRaises(Invalid):
            self.make()
        self.assertEqual(sentinel.read_bytes(), b"preserve")

    def test_history_metadata_and_removal_rejected(self):
        self.make()
        reg = self.two()
        reg["releases"][0]["timestamp"] = "2000-01-03T00:00:00Z"
        with self.assertRaises(Invalid):
            self.make(output=self.root / "new", reg=reg, previous=self.out)

    def test_source_mismatch_even_with_updated_checksum(self):
        self.make()
        file = self.out / f"revisions/{self.sha1}/README.md"
        file.write_bytes(b"forged")
        manifest = json.loads((self.out / "revision.json").read_text())
        next(a for a in manifest["releases"][0]["artifacts"] if a["path"].endswith("README.md"))["sha256"] = digest(file.read_bytes())
        (self.out / "revision.json").write_bytes(encode(manifest))
        with self.assertRaises(Invalid):
            self.check()

    def test_unexpected_empty_directory(self):
        self.make()
        (self.out / "extra").mkdir()
        with self.assertRaises(Invalid):
            self.check()


    def test_T16_real_framework_snapshot(self):
        repo = SCRIPTS.parent
        paths = allowlist(repo / "publication/allowlist.json")
        reg = registry(repo / "publication/releases.json")
        output = self.root / "real"
        manifest = build(repo, paths, reg, output)
        verify(repo, output, paths, reg)
        self.assertEqual(len(manifest["releases"][0]["artifacts"]), 11)
        self.assertEqual(manifest["releases"][0]["link_issues"], [])
        data = (output / f"revisions/{reg['releases'][0]['source_commit']}/README.html").read_text(encoding="utf-8")
        self.assertEqual(data.count('data-reference="github"'), 10)


    def test_cli_failure_is_nonzero(self):
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "verify-publication.py"),
                                 "--repo", str(self.repo), "--allowlist", str(self.root / "missing"),
                                 "--registry", str(self.root / "missing"), "--package", str(self.out)],
                                capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"Verification failed", result.stderr)

    def test_unsafe_html_tamper_even_with_rehashed_manifest(self):
        self.make()
        file = self.out / f"revisions/{self.sha1}/README.html"
        file.write_bytes(b'<script>alert(1)</script>')
        manifest = json.loads((self.out / "revision.json").read_text())
        next(a for a in manifest["releases"][0]["artifacts"] if a["path"].endswith("README.html"))["sha256"] = digest(file.read_bytes())
        (self.out / "revision.json").write_bytes(encode(manifest))
        with self.assertRaises(Invalid):
            self.check()

    def test_history_release_removal_rejected(self):
        self.make(reg=self.two())
        with self.assertRaises(Invalid):
            self.make(output=self.root / "new", previous=self.out)

    def test_invalid_registry_shapes(self):
        for change in ({"publication_type": "approved"}, {"schema_version": True},
                       {"latest": "absent"}, {"releases": []}):
            reg = {**self.reg, **change}
            with self.assertRaises((Invalid, ValueError)):
                self.make(reg=reg)

    def test_missing_fragment_and_reference_link(self):
        data, issues = render(b'[ref][key]\n\n[key]: README.md#absent\n', "README.md", {"README.md": b"# Existing"})
        self.assertIn("missing-fragment", {i["reason"] for i in issues})
        self.assertNotIn(b'<a ', data)


    def scoped_two(self, documents):
        reg = self.two()
        reg["latest"] = "two"
        reg["releases"][1]["documents"] = sorted(documents)
        return reg

    def assert_historical_bytes(self, previous, manifest):
        old = json.loads((previous / "revision.json").read_text())
        self.assertEqual(manifest["releases"][0], old["releases"][0])
        for entry in old["releases"][0]["artifacts"]:
            self.assertEqual((self.out / entry["path"]).read_bytes(), (previous / entry["path"]).read_bytes())

    def test_T23_new_release_adds_document(self):
        self.make()
        previous = self.out
        self.out = self.root / "added"
        self.paths = sorted(self.paths + ["EXTRA.md"])
        reg = self.scoped_two(self.paths)
        self.make(reg=reg, previous=previous)
        manifest = self.check(reg=reg, previous=previous)
        self.assert_historical_bytes(previous, manifest)
        self.assertTrue((self.out / f"revisions/{self.sha2}/EXTRA.html").exists())
        self.assertFalse((self.out / f"revisions/{self.sha1}/EXTRA.md").exists())

    def test_T24_new_release_removes_document(self):
        self.make()
        previous = self.out
        self.out = self.root / "removed"
        self.paths = ["README.md"]
        reg = self.scoped_two(self.paths)
        self.make(reg=reg, previous=previous)
        manifest = self.check(reg=reg, previous=previous)
        self.assert_historical_bytes(previous, manifest)
        self.assertTrue((self.out / f"revisions/{self.sha1}/LICENSE").exists())
        self.assertFalse((self.out / f"revisions/{self.sha2}/LICENSE").exists())

    def test_T25_historical_inventory_mutation(self):
        self.make()
        previous = self.out
        self.out = self.root / "mutated"
        reg = self.scoped_two(self.paths)
        self.make(reg=reg, previous=previous)
        reg["releases"][0]["documents"] = ["README.md"]
        manifest = json.loads((self.out / "revision.json").read_text())
        manifest["releases"][0]["documents"] = ["README.md"]
        manifest["releases"][0]["artifacts"] = [a for a in manifest["releases"][0]["artifacts"] if a["document"] != "LICENSE"]
        (self.out / f"revisions/{self.sha1}/LICENSE").unlink()  # only synthetic output owned by this test
        (self.out / "revision.json").write_bytes(encode(manifest))
        with self.assertRaises(Invalid):
            self.check(reg=reg, previous=previous)
        with self.assertRaises(Invalid):
            self.make(output=self.root / "rebuild", reg=reg, previous=previous)

    def test_T26_excluded_existing_document(self):
        raw = b'[Excluded](excluded.md#detail) and [Local](README.md#first)'
        from publication_common import source
        data, issues = render(raw, "README.md", {"README.md": b"# First"},
                              lambda p: source(self.repo, self.sha1, p), "fixture/test", self.sha1)
        text = data.decode()
        self.assertEqual(issues, [])
        self.assertIn(f'https://github.com/fixture/test/blob/{self.sha1}/excluded.md#detail', text)
        self.assertIn('data-reference="github"', text)
        self.assertIn('[GitHub @ ', text)
        self.assertIn('href="README.html#first"', text)
        self.assertNotIn('/main/', text)

    def test_T27_missing_unsafe_malformed_targets(self):
        from publication_common import source
        for target in ('missing.md', '../escape.md', '%2e%2e/escape.md', '%5csecret.md',
                       'http://[bad', 'README.md%ZZ', 'https:bad', '//host/path', 'javascript:bad'):
            with self.subTest(target=target):
                raw = f'[Bad]({target})'.encode()
                data, issues = render(raw, "README.md", {"README.md": b"# First"},
                                      lambda p: source(self.repo, self.sha1, p), "fixture/test", self.sha1)
                self.assertTrue(issues)
                self.assertNotIn(b'<a ', data)

    def test_T28_semantic_markdown_structures(self):
        raw = b"""# Heading *one*

## Child `code`

- First
  - Nested **strong**

3. Ordered
4. Again

> Quoted *emphasis* with `inline()`.

| Column A | Column B |
| :--- | ---: |
| cell | value |

~~~python
if x < 3:
    print("literal")
~~~

[full][target] [target][] [target]

[target]: README.md#heading-one

## Child `code`
"""
        data, issues = render(raw, "README.md", {"README.md": raw})
        text = data.decode()
        for snippet in ('<h1 id="heading-one">', '<h2 id="child-code">', '<h2 id="child-code-1">',
                        '<ul>', '<ol start="3">', '<li>', '<strong>strong</strong>', '<em>emphasis</em>',
                        '<code>inline()</code>', '<blockquote>', '<table>', '<thead>', '<tbody>',
                        '<th align="left">Column A</th>', '<td align="right">value</td>',
                        '<pre><code>if x &lt; 3:'):
            self.assertIn(snippet, text)
        self.assertEqual(text.count('<ul>'), 2)
        self.assertEqual(text.count('href="README.html#heading-one"'), 3)
        self.assertEqual(issues, [])
        runpy.run_path(str(SCRIPTS / "verify-publication.py"))["SafeHTML"]().feed(text)

    def test_T29_no_active_content(self):
        from publication_render import CSP
        raw = b"""<script>alert(1)</script>

<iframe src="https://remote.invalid"></iframe>

[bad](javascript:alert(1)) [data](data:text/html,test) ![alt](https://remote.invalid/x.png)

[entity](jav&#x61;script:bad) [tab](java&#x09;script:bad)
"""
        data, issues = render(raw, "README.md", {"README.md": raw})
        text = data.decode()
        for bad in ('<script', '<iframe', '<img', 'href="javascript:', 'href="data:', 'style='):
            self.assertNotIn(bad, text)
        self.assertIn('Image: alt', text)
        self.assertGreaterEqual(len(issues), 4)
        self.assertIn("default-src &#x27;none&#x27;", text)
        runpy.run_path(str(SCRIPTS / "verify-publication.py"))["SafeHTML"]().feed(text)

    def test_T30_two_independent_cold_builds(self):
        self.make(reg=self.two())
        other = self.root / "independent-cold"
        self.make(output=other, reg=self.two())
        hashes = lambda root: {p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
        self.assertEqual(hashes(self.out), hashes(other))
        self.assertIn("index.html", hashes(other))
        self.assertIn("revision.json", hashes(other))

    def test_T31_renderer_changes_only_new_release(self):
        self.make()
        previous = self.out
        self.out = self.root / "renderer-change"
        original_render = build.__globals__["render"]
        def changed_render(*args):
            data, issues = original_render(*args)
            return data.replace(b'</body>', b'<p>Synthetic renderer change</p></body>'), issues
        reg = self.scoped_two(self.paths)
        with patch.dict(build.__globals__, {"FORMAT": "synthetic-renderer-next", "render": changed_render}):
            self.make(reg=reg, previous=previous)
        manifest = self.check(reg=reg, previous=previous)
        self.assert_historical_bytes(previous, manifest)
        self.assertEqual(manifest["releases"][1]["renderer"], "synthetic-renderer-next")
        self.assertNotEqual(manifest["releases"][0]["renderer"], "synthetic-renderer-next")
        self.assertIn(b'Synthetic renderer change', (self.out / f"revisions/{self.sha2}/README.html").read_bytes())
        self.assertNotIn(b'Synthetic renderer change', (self.out / f"revisions/{self.sha1}/README.html").read_bytes())

    def test_T32_real_candidate_scope_and_references(self):
        repo = SCRIPTS.parent
        paths = allowlist(repo / "publication/allowlist.json")
        reg = registry(repo / "publication/releases.json")
        output = self.root / "real-refinement"
        manifest = build(repo, paths, reg, output)
        verify(repo, output, paths, reg)
        self.assertEqual(len(paths), 6)
        self.assertEqual(manifest["releases"][0]["documents"], paths)
        self.assertEqual(manifest["releases"][0]["link_issues"], [])
        sha = reg["releases"][0]["source_commit"]
        text = (output / f"revisions/{sha}/README.html").read_text(encoding="utf-8")
        self.assertEqual(text.count(f'https://github.com/robertrongen/human-ai-collaboration-framework/blob/{sha}/'), 10)
        self.assertFalse((output / f"revisions/{sha}/userguide.md").exists())

    def test_schema1_rejected_with_migration_message(self):
        from publication_common import validate_registry
        reg = copy.deepcopy(self.reg)
        reg["schema_version"] = 1
        with self.assertRaisesRegex(Invalid, "Schema 2 required"):
            validate_registry(reg)


    def test_historical_metadata_mutation_fails_verification(self):
        self.make()
        previous = self.out
        self.out = self.root / "metadata-mutation"
        reg = self.scoped_two(self.paths)
        self.make(reg=reg, previous=previous)
        manifest = json.loads((self.out / "revision.json").read_text())
        reg["releases"][0]["timestamp"] = "2000-01-03T00:00:00Z"
        manifest["releases"][0]["timestamp"] = "2000-01-03T00:00:00Z"
        (self.out / "revision.json").write_bytes(encode(manifest))
        with self.assertRaises(Invalid):
            self.check(reg=reg, previous=previous)

    def test_removed_historical_release_fails_verification(self):
        self.make()
        previous = self.out
        self.out = self.root / "release-removal"
        reg = self.scoped_two(self.paths)
        self.make(reg=reg, previous=previous)
        manifest = json.loads((self.out / "revision.json").read_text())
        removed = manifest["releases"].pop(0)
        reg["releases"].pop(0)
        for entry in removed["artifacts"]:
            (self.out / entry["path"]).unlink()
        (self.out / f"revisions/{self.sha1}").rmdir()
        (self.out / "revision.json").write_bytes(encode(manifest))
        # Index is unchanged but its links are not an inventory/continuity authority.
        with self.assertRaises(Invalid):
            self.check(reg=reg, previous=previous)

    def test_github_marker_rejects_moving_reference(self):
        inspector = runpy.run_path(str(SCRIPTS / "verify-publication.py"))["SafeHTML"]("fixture/test", self.sha1)
        with self.assertRaises(Invalid):
            inspector.feed('<a data-reference="github" href="https://github.com/fixture/test/blob/main/excluded.md">moving</a>')


if __name__ == "__main__":
    unittest.main()
