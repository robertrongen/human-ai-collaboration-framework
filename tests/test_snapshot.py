"""Latest-only scope, immutable Git input and independent verifier checks."""
import copy
from base64 import b64decode
from pathlib import Path
import posixpath
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
from publication_common import (CURRENT_DOCUMENTS, CURRENT_IMAGES, CURRENT_PUBLIC_ORIGIN, CURRENT_RENDERER,
    CURRENT_REPOSITORY, CURRENT_STYLESHEET, Invalid, current_artifact_specs, digest, encode, inventory, read_json,
    validate_current_manifest)
from publication_snapshot import build_snapshot
from publication_simulation import Fixture

verify_snapshot = runpy.run_path(str(SCRIPTS/"verify-latest.py"))["verify_snapshot"]


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="latest-snapshot-tests-")
        cls.root = Path(cls.temp.name)
        cls.fixture = Fixture(cls.root/"repo")
        cls.fixture.git("remote", "set-url", "origin", f"https://github.com/{CURRENT_REPOSITORY}.git")
        for path in CURRENT_DOCUMENTS:
            destination = cls.fixture.repo/path
            destination.parent.mkdir(parents=True, exist_ok=True)
            if path == "LICENSE":
                destination.write_bytes(b"Synthetic license\n")
            else:
                destination.write_text("# Fixture\n\n[README](" + ("../README.md" if path.startswith("framework/") else "README.md") + ")\n", encoding="utf-8")
        png = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a0AAAAABJRU5ErkJggg==")
        for path in CURRENT_IMAGES:
            destination = cls.fixture.repo/path
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(png)
        (cls.fixture.repo/CURRENT_STYLESHEET).write_bytes(b"img { max-width: 100%; }\n")
        with (cls.fixture.repo/"README.md").open("a", encoding="utf-8") as readme:
            for path in CURRENT_IMAGES:
                readme.write(f"\n![Fixture illustration]({path})\n")
        cls.source = cls.fixture.commit("current source and image fixtures", "2000-01-04T00:00:00Z")
        cls.builder = cls.fixture.builder
        cls.package = cls.root/"reference"
        cls.manifest = build_snapshot(cls.fixture.repo, cls.source, cls.builder, cls.package)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="latest-snapshot-case-")
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name)/"package"
        shutil.copytree(self.package, self.output)

    def verify(self):
        return verify_snapshot(self.fixture.repo, self.output, self.source, self.builder)

    def change_manifest(self, change):
        manifest = read_json(self.output/"revision.json")
        change(manifest)
        (self.output/"revision.json").write_bytes(encode(manifest))

    def test_exact_flat_inventory_and_no_history_contract(self):
        expected = {"index.html", "revision.json"} | {spec[1] for spec in current_artifact_specs()}
        self.assertEqual(inventory(self.output), expected)
        self.assertEqual(len(expected), 20)
        self.assertIn("framework/roles.md", expected)
        self.assertIn("framework/roles.html", expected)
        self.assertIn("project-configuration.md", expected)
        self.assertIn("project-configuration.html", expected)
        manifest = self.verify()
        self.assertEqual(manifest["documents"], list(CURRENT_DOCUMENTS))
        self.assertEqual(manifest["renderer"], CURRENT_RENDERER)
        for forbidden in ("releases", "latest", "checkpoint", "genesis", "timestamp"):
            self.assertNotIn(forbidden, manifest)
        self.assertFalse((self.output/"revisions").exists())
        index = (self.output/"index.html").read_text(encoding="utf-8")
        self.assertIn(f"<p>Source repository {CURRENT_REPOSITORY}</p>", index)
        self.assertIn(self.source, index)
        verification_tag = (
            '<meta name="google-site-verification" '
            'content="oe3arXNbhj1pJthUUW5638gJjFNX3-LToJzGbjCo66s" />'
        )
        self.assertEqual(index.count(verification_tag), 1)
        self.assertLess(index.find("<head>"), index.find(verification_tag))
        self.assertLess(index.find(verification_tag), index.find("</head>"))

    def test_public_html_has_distinct_search_metadata(self):
        pages = ["index.html", *(path for _, path, _, kind in current_artifact_specs() if kind == "html")]
        titles, descriptions = set(), set()
        for path in pages:
            with self.subTest(path=path):
                page = (self.output/path).read_text(encoding="utf-8")
                title, = re.findall(r"<title>([^<]+)</title>", page)
                description, = re.findall(r'<meta name="description" content="([^"]+)">', page)
                canonical, = re.findall(r'<link rel="canonical" href="([^"]+)">', page)
                self.assertEqual(canonical, f"{CURRENT_PUBLIC_ORIGIN}/{path}")
                titles.add(title)
                descriptions.add(description)
        self.assertEqual(len(titles), len(pages))
        self.assertEqual(len(descriptions), len(pages))

    def test_readme_images_are_inline_and_exact(self):
        readme = (self.output/"README.html").read_text(encoding="utf-8")
        self.assertIn("img-src &#x27;self&#x27;", readme)
        for path in CURRENT_IMAGES:
            self.assertIn(f'<img src="{path}" alt="Fixture illustration"', readme)
            self.assertEqual((self.output/path).read_bytes(), (self.fixture.repo/path).read_bytes())

    def test_document_stylesheet_is_exact_and_scoped(self):
        for _, path, _, kind in current_artifact_specs():
            if kind == "html":
                page = (self.output/path).read_text(encoding="utf-8")
                href = posixpath.relpath(CURRENT_STYLESHEET, posixpath.dirname(path) or ".")
                self.assertIn("style-src &#x27;self&#x27;", page)
                self.assertIn(f'<link rel="stylesheet" href="{href}">', page)
        self.assertEqual((self.output/CURRENT_STYLESHEET).read_bytes(),
                         (self.fixture.repo/CURRENT_STYLESHEET).read_bytes())
        self.assertNotIn("stylesheet", (self.output/"index.html").read_text(encoding="utf-8"))
        path = "framework/core.html"
        core = self.output/path
        changed = core.read_bytes().replace(f"../{CURRENT_STYLESHEET}".encode(), b"https://example.org/a.css")
        core.write_bytes(changed)
        self.change_manifest(lambda manifest: next(item for item in manifest["artifacts"]
            if item["path"] == path).update(sha256=digest(changed)))
        with self.assertRaisesRegex(Invalid, "document stylesheet"):
            self.verify()

    def test_readme_image_tampering_is_rejected_after_rehash(self):
        readme = (self.output/"README.html").read_bytes()
        path = CURRENT_IMAGES[0]
        for replacement in (b"https://example.org/a.png", b"assets/private.png", b""):
            with self.subTest(replacement=replacement):
                changed = readme.replace(path.encode(), replacement)
                (self.output/"README.html").write_bytes(changed)
                self.change_manifest(lambda manifest: next(item for item in manifest["artifacts"]
                    if item["path"] == "README.html").update(sha256=digest(changed)))
                with self.assertRaisesRegex(Invalid, "README image"):
                    self.verify()

    def test_cold_build_is_deterministic_and_dirty_worktree_is_ignored(self):
        original = (self.fixture.repo/"README.md").read_bytes()
        try:
            (self.fixture.repo/"README.md").write_bytes(b"# Uncommitted and unauthorized\n")
            rebuilt = Path(self.tmp.name)/"rebuilt"
            manifest = build_snapshot(self.fixture.repo, self.source, self.builder, rebuilt)
            self.assertEqual(manifest, self.manifest)
            for path in inventory(rebuilt):
                self.assertEqual((rebuilt/path).read_bytes(), (self.package/path).read_bytes())
            self.assertEqual((rebuilt/"README.md").read_bytes(), original)
        finally:
            (self.fixture.repo/"README.md").write_bytes(original)

    def test_build_and_verify_accept_checkout_origin_without_git_suffix(self):
        canonical = f"https://github.com/{CURRENT_REPOSITORY}"
        try:
            self.fixture.git("remote", "set-url", "origin", canonical)
            output = self.output.parent / "hosted"
            self.assertEqual(build_snapshot(self.fixture.repo, self.source, self.builder, output), self.manifest)
            self.assertEqual(verify_snapshot(self.fixture.repo, output, self.source, self.builder), self.manifest)
            self.fixture.git("remote", "set-url", "origin", canonical + "-other")
            with self.assertRaisesRegex(Invalid, "Unexpected source repository remote"):
                verify_snapshot(self.fixture.repo, output, self.source, self.builder)
        finally:
            self.fixture.git("remote", "set-url", "origin", canonical + ".git")

    def test_manifest_source_builder_renderer_scope_and_history_tampering(self):
        for key, value in (("source_commit", "a"*40), ("builder_commit", "b"*40),
                           ("renderer", "unreviewed"), ("source_repository", "someone/else"),
                           ("documents", ["README.md"]), ("schema_version", True), ("releases", [])):
            with self.subTest(key=key):
                manifest = copy.deepcopy(self.manifest)
                manifest[key] = value
                (self.output/"revision.json").write_bytes(encode(manifest))
                with self.assertRaises(Invalid):
                    self.verify()

    def test_changed_source_with_recomputed_hash_still_rejected(self):
        changed = b"# Not the source commit bytes\n"
        (self.output/"README.md").write_bytes(changed)
        self.change_manifest(lambda manifest: next(item for item in manifest["artifacts"]
            if item["document"] == "README.md" and item["kind"] == "source").update(sha256=digest(changed)))
        with self.assertRaises(Invalid):
            self.verify()

    def test_unsafe_html_and_unpinned_provenance_rejected_after_rehash(self):
        entry = next(item for item in self.manifest["artifacts"] if item["kind"] == "html")
        for bad in (b'<script>alert(1)</script>', b'<a href="javascript:alert(1)">bad</a>',
                    b'<a href="../../private.txt">escape</a>',
                    b'<a href="https://github.com/'+CURRENT_REPOSITORY.encode()+b'/blob/main/README.md" data-reference="github">main</a>'):
            with self.subTest(bad=bad):
                (self.output/entry["path"]).write_bytes(bad)
                manifest = copy.deepcopy(self.manifest)
                next(item for item in manifest["artifacts"] if item["path"] == entry["path"])["sha256"] = digest(bad)
                (self.output/"revision.json").write_bytes(encode(manifest))
                with self.assertRaises(Invalid):
                    self.verify()

    def test_index_hash_and_safety_checked_independently(self):
        (self.output/"index.html").write_bytes(b'<p>changed</p>')
        with self.assertRaisesRegex(Invalid, "index checksum"):
            self.verify()
        commented = (b'<!doctype html>\n<html lang="en"><head><!--'
                     b'<meta name="google-site-verification" '
                     b'content="oe3arXNbhj1pJthUUW5638gJjFNX3-LToJzGbjCo66s" />'
                     b'--></head><body></body></html>\n')
        (self.output/"index.html").write_bytes(commented)
        self.change_manifest(lambda manifest: manifest.update(index_sha256=digest(commented)))
        with self.assertRaisesRegex(Invalid, "Google verification tag"):
            self.verify()
        bad = (b'<!doctype html>\n<html lang="en"><head>'
               b'<meta name="google-site-verification" '
               b'content="oe3arXNbhj1pJthUUW5638gJjFNX3-LToJzGbjCo66s" />'
               b'</head><body><a href="https://example.com" onclick="bad()">bad</a></body></html>\n')
        (self.output/"index.html").write_bytes(bad)
        self.change_manifest(lambda manifest: manifest.update(index_sha256=digest(bad)))
        with self.assertRaisesRegex(Invalid, "attribute"):
            self.verify()

    def test_unexpected_files_and_empty_directories_rejected(self):
        extra = self.output/"private.txt"
        extra.write_bytes(b"must not enter payload")
        with self.assertRaisesRegex(Invalid, "files"):
            self.verify()
        extra.unlink()
        (self.output/"revisions").mkdir()
        with self.assertRaisesRegex(Invalid, "directory"):
            self.verify()

    def test_output_reuse_and_arbitrary_builder_alias_rejected(self):
        with self.assertRaisesRegex(Invalid, "already exists"):
            build_snapshot(self.fixture.repo, self.source, self.builder, self.output)
        with self.assertRaisesRegex(Invalid, "builder commit SHA"):
            build_snapshot(self.fixture.repo, self.source, "HEAD", Path(self.tmp.name)/"alias")

    def test_schema_helper_rejects_artifact_path_scope_and_digest_tampering(self):
        for change in (lambda manifest: manifest["artifacts"][0].update(path="source/private.md"),
                       lambda manifest: manifest["artifacts"][0].update(sha256="wrong"),
                       lambda manifest: manifest["artifacts"].reverse()):
            manifest = copy.deepcopy(self.manifest)
            change(manifest)
            with self.assertRaises(Invalid):
                validate_current_manifest(manifest)

    def test_independent_cli_runs_without_site_packages(self):
        result = subprocess.run([sys.executable, "-S", "-B", str(SCRIPTS/"verify-latest.py"),
            "--repo", str(self.fixture.repo), "--package", str(self.output),
            "--expected-source", self.source, "--expected-builder", self.builder],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("host authority is not authenticated", result.stdout)


if __name__ == "__main__":
    unittest.main()
