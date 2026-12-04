"""Independent latest-only package verifier; standard library, no renderer or builder."""
import argparse
from pathlib import Path
import posixpath
import runpy
import sys
from urllib.parse import unquote, urlsplit

from publication_common import (CURRENT_IMAGES, CURRENT_PUBLIC_ORIGIN, CURRENT_REPOSITORY, CURRENT_STYLESHEET,
                                current_artifact_specs, digest, git, inventory, read_json, require,
                                require_current_origin, safe_path, source, validate_current_manifest)

SafeHTML = runpy.run_path(str(Path(__file__).with_name("verify-publication.py")))["SafeHTML"]

GOOGLE_SITE_VERIFICATION_NAME = "google-site-verification"
GOOGLE_SITE_VERIFICATION_CONTENT = "oe3arXNbhj1pJthUUW5638gJjFNX3-LToJzGbjCo66s"


class SnapshotHTML(SafeHTML):
    def __init__(self, path, expected, source_commit):
        super().__init__(CURRENT_REPOSITORY, source_commit, convert_charrefs=True)
        self.path, self.expected = path, expected
        self.in_head = False
        self.verification_tags = 0
        self.images = set()
        self.stylesheets = 0
        self.canonicals = 0
        self.descriptions = 0

    def handle_starttag(self, tag, attrs):
        if tag == "link":
            values = dict(attrs)
            if values.get("rel") == "canonical":
                require(self.in_head and len(attrs) == 2 and
                        values.get("href") == f"{CURRENT_PUBLIC_ORIGIN}/{self.path}",
                        "Unexpected canonical URL")
                self.canonicals += 1
                return
            stylesheet = posixpath.relpath(CURRENT_STYLESHEET, posixpath.dirname(self.path) or ".")
            require(self.path != "index.html" and self.in_head and len(attrs) == 2 and
                    values == {"rel": "stylesheet", "href": stylesheet}, "Unexpected document stylesheet")
            self.stylesheets += 1
            return
        if tag == "img":
            values = dict(attrs)
            require(self.path == "README.html" and len(attrs) == 2 and
                    set(values) == {"src", "alt"} and values["src"] in CURRENT_IMAGES and
                    bool(values["alt"] and values["alt"].strip()), "Unexpected README image")
            self.images.add(values["src"])
            return
        super().handle_starttag(tag, attrs)
        if tag == "head":
            self.in_head = True
        if tag == "meta" and self.in_head:
            values = dict(attrs)
            if (values.get("name") == GOOGLE_SITE_VERIFICATION_NAME and
                    values.get("content") == GOOGLE_SITE_VERIFICATION_CONTENT):
                self.verification_tags += 1
            if values.get("name") == "description":
                require(set(values) == {"name", "content"} and
                        bool((values["content"] or "").strip()), "Empty or invalid description")
                self.descriptions += 1
        href = dict(attrs).get("href")
        if href is not None:
            parsed = urlsplit(href)
            if not parsed.scheme:
                decoded = unquote(parsed.path, errors="strict")
                destination = posixpath.normpath(posixpath.join(posixpath.dirname(self.path), decoded)) if decoded else self.path
                safe_path(destination)
                require(destination in self.expected, "HTML link escapes/misses current snapshot inventory")

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False

    def check_search_metadata(self):
        require(self.canonicals == 1 and self.descriptions == 1, "Missing or duplicate HTML search metadata")


def verify_snapshot(repo, package, expected_source, expected_builder):
    root = Path(package)
    files = inventory(root)
    manifest = validate_current_manifest(read_json(root/"revision.json"))
    require(manifest["source_commit"] == expected_source and manifest["builder_commit"] == expected_builder,
            "Snapshot source/builder differs from independently expected identity")
    require_current_origin(repo)
    require(git(repo, "cat-file", "-t", expected_builder).strip() == b"commit", "Builder identity is not a commit")
    expected = {"index.html", "revision.json"} | {spec[1] for spec in current_artifact_specs()}
    require(files == expected, "Unexpected/missing latest snapshot files")
    for path in root.rglob("*"):
        if path.is_dir():
            require(path.relative_to(root).as_posix() in ("framework", "assets"),
                    "Unexpected latest snapshot directory")
    for artifact in manifest["artifacts"]:
        data = (root/artifact["path"]).read_bytes()
        require(digest(data) == artifact["sha256"], "Latest artifact checksum mismatch")
        if artifact["kind"] == "source":
            require(data == source(repo, expected_source, artifact["document"]), "Latest Git source byte mismatch")
            if artifact["media_type"] == "image/png":
                require(data.startswith(b"\x89PNG\r\n\x1a\n"), "Latest image is not a PNG")
        else:
            checker = SnapshotHTML(artifact["path"], expected, expected_source)
            checker.feed(data.decode("utf-8"))
            checker.close()
            checker.check_search_metadata()
            require(checker.stylesheets == 1, "Document stylesheet inventory mismatch")
            if artifact["path"] == "README.html":
                require(checker.images == set(CURRENT_IMAGES), "README image inventory mismatch")
    index = (root/"index.html").read_bytes()
    require(digest(index) == manifest["index_sha256"], "Latest index checksum mismatch")
    checker = SnapshotHTML("index.html", expected, expected_source)
    checker.feed(index.decode("utf-8"))
    checker.close()
    require(checker.verification_tags == 1,
            "Latest homepage Google verification tag mismatch")
    checker.check_search_metadata()
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--expected-builder", required=True)
    args = parser.parse_args(argv)
    try:
        verify_snapshot(args.repo, args.package, args.expected_source, args.expected_builder)
        print("Verified latest inventory, digests, safe HTML and exact local Git source bytes; host authority is not authenticated.")
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Latest verification failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
