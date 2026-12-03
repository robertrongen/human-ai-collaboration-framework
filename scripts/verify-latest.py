"""Independent latest-only package verifier; standard library, no renderer or builder."""
import argparse
from pathlib import Path
import posixpath
import runpy
import sys
from urllib.parse import unquote, urlsplit

from publication_common import (CURRENT_REPOSITORY, current_artifact_specs, digest, git, inventory,
                                read_json, require, safe_path, source, validate_current_manifest)

SafeHTML = runpy.run_path(str(Path(__file__).with_name("verify-publication.py")))["SafeHTML"]


class SnapshotHTML(SafeHTML):
    def __init__(self, path, expected, source_commit):
        super().__init__(CURRENT_REPOSITORY, source_commit, convert_charrefs=True)
        self.path, self.expected = path, expected

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        href = dict(attrs).get("href")
        if href is not None:
            parsed = urlsplit(href)
            if not parsed.scheme:
                decoded = unquote(parsed.path, errors="strict")
                destination = posixpath.normpath(posixpath.join(posixpath.dirname(self.path), decoded)) if decoded else self.path
                safe_path(destination)
                require(destination in self.expected, "HTML link escapes/misses current snapshot inventory")

    handle_startendtag = handle_starttag


def verify_snapshot(repo, package, expected_source, expected_builder):
    root = Path(package)
    files = inventory(root)
    manifest = validate_current_manifest(read_json(root/"revision.json"))
    require(manifest["source_commit"] == expected_source and manifest["builder_commit"] == expected_builder,
            "Snapshot source/builder differs from independently expected identity")
    require(git(repo, "config", "--get", "remote.origin.url").decode().strip() ==
            f"https://github.com/{CURRENT_REPOSITORY}.git", "Unexpected source repository remote")
    require(git(repo, "cat-file", "-t", expected_builder).strip() == b"commit", "Builder identity is not a commit")
    expected = {"index.html", "revision.json"} | {spec[1] for spec in current_artifact_specs()}
    require(files == expected, "Unexpected/missing latest snapshot files")
    for path in root.rglob("*"):
        if path.is_dir():
            require(path.relative_to(root).as_posix() == "framework", "Unexpected latest snapshot directory")
    for artifact in manifest["artifacts"]:
        data = (root/artifact["path"]).read_bytes()
        require(digest(data) == artifact["sha256"], "Latest artifact checksum mismatch")
        if artifact["kind"] == "source":
            require(data == source(repo, expected_source, artifact["document"]), "Latest Git source byte mismatch")
        else:
            checker = SnapshotHTML(artifact["path"], expected, expected_source)
            checker.feed(data.decode("utf-8"))
            checker.close()
    index = (root/"index.html").read_bytes()
    require(digest(index) == manifest["index_sha256"], "Latest index checksum mismatch")
    checker = SnapshotHTML("index.html", expected, expected_source)
    checker.feed(index.decode("utf-8"))
    checker.close()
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
