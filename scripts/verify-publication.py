"""Independent package checks: never import or invoke the renderer/builder."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from publication_common import (Invalid, allowlist, artifact_specs, digest, inventory,
                                read_json, registry, require, safe_path, source, validate_allowlist, validate_registry,
                                check_latest_scope, registry_from_manifest)


class SafeHTML(HTMLParser):
    def __init__(self, repository=None, sha=None, **kwargs):
        super().__init__(**kwargs)
        self.repository, self.sha = repository, sha

    def handle_starttag(self, tag, attrs):
        allowed = {"html": {"lang"}, "head": set(), "meta": {"charset", "http-equiv", "name", "content"},
                   "title": set(), "body": set(), "p": set(), "pre": set(), "code": set(),
                   "a": {"href", "title", "data-reference"}, "ul": set(), "ol": {"start"}, "li": set(),
                   "blockquote": set(), "table": set(), "thead": set(), "tbody": set(), "tr": set(),
                   "th": {"align"}, "td": {"align"}, "em": set(), "strong": set(), "hr": set(), "br": set(),
                   **{f"h{i}": {"id"} for i in range(1, 7)}}
        require(tag in allowed, f"Unexpected HTML tag: {tag}")
        require(len(dict(attrs)) == len(attrs), "Duplicate HTML attributes")
        if dict(attrs).get("data-reference") == "github":
            href = dict(attrs).get("href", "")
            prefix = f"https://github.com/{self.repository}/blob/{self.sha}/"
            require(self.repository is not None and self.sha is not None and href.startswith(prefix),
                    "GitHub reference does not match exact source repository/revision")
        for key, value in attrs:
            require(key in allowed[tag], f"Unexpected HTML attribute: {key}")
            if key == "align":
                require(value in ("left", "right", "center"), "Unexpected table alignment")
            if key == "start":
                require(value is not None and re.fullmatch(r"\d{1,9}", value), "Invalid ordered list start")
            if key == "data-reference":
                require(value == "github", "Invalid reference classification")
            if key == "href":
                require(value is not None and not any(ord(c) < 33 for c in value) and
                        "\\" not in value and not value.startswith("/") and
                        urlsplit(value).scheme.lower() in ("", "https", "http", "mailto"),
                        "Unsafe HTML link")
            if tag == "meta" and key == "http-equiv":
                require(value.lower() == "content-security-policy", "Unsafe meta directive")

    handle_startendtag = handle_starttag


def verify(repo, package, paths, reg, previous=None):
    paths = validate_allowlist(paths)
    reg = validate_registry(reg)
    check_latest_scope(paths, reg)
    root = Path(package)
    files = inventory(root)
    manifest = read_json(root / "revision.json")
    require(isinstance(manifest, dict) and set(manifest) == set(reg) | {"renderer", "index_sha256"},
            "Manifest fields do not match schema")
    for key in set(reg) - {"releases"}:
        require(type(manifest[key]) is type(reg[key]) and manifest[key] == reg[key], f"Manifest registry mismatch: {key}")
    require(isinstance(manifest["renderer"], str) and manifest["renderer"], "Missing renderer identifier")
    require(isinstance(manifest["releases"], list) and len(manifest["releases"]) == len(reg["releases"]),
            "Release count mismatch")
    expected = {"revision.json", "index.html"}
    for actual, release in zip(manifest["releases"], reg["releases"]):
        require(isinstance(actual, dict) and set(actual) == set(release) | {"artifacts", "link_issues", "renderer"},
                "Release manifest schema mismatch")
        for key, value in release.items():
            require(actual[key] == value, f"Release metadata mismatch: {key}")
        require(isinstance(actual["renderer"], str) and actual["renderer"], "Invalid release renderer")
        require(isinstance(actual["link_issues"], list), "Invalid link report")
        for issue in actual["link_issues"]:
            require(isinstance(issue, dict) and set(issue) == {"document", "target", "reason"} and
                    issue["document"] in release["documents"] and all(isinstance(v, str) for v in issue.values()) and
                    issue["reason"] in {"unsafe-url", "missing-or-unsafe-target", "missing-fragment"},
                    "Invalid link issue schema")
        specs = list(artifact_specs(release["documents"], release["source_commit"]))
        artifacts = actual["artifacts"]
        require(isinstance(artifacts, list) and len(artifacts) == len(specs), "Artifact count mismatch")
        originals = {doc: source(repo, release["source_commit"], doc) for doc in release["documents"]}
        for entry, (doc, path, media, kind) in zip(artifacts, specs):
            require(isinstance(entry, dict) and set(entry) == {"document", "path", "media_type", "sha256", "kind"},
                    "Invalid artifact schema")
            require((entry["document"], entry["path"], entry["media_type"], entry["kind"]) ==
                    (doc, path, media, kind), "Artifact inventory/order mismatch")
            safe_path(path)
            expected.add(path)
            require(path in files, f"Missing artifact: {path}")
            data = (root / path).read_bytes()
            require(isinstance(entry["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]) and
                    digest(data) == entry["sha256"], f"Checksum mismatch: {path}")
            if kind == "source":
                require(data == originals[doc], f"Source byte mismatch: {path}")
            else:
                SafeHTML(reg["source_repository"], release["source_commit"], convert_charrefs=True).feed(data.decode("utf-8"))
    require(expected == files, f"Unexpected/missing output files: {sorted(files ^ expected)}")
    # Reject unexpected empty directories as well as files.
    directories = {str(Path(p).parent).replace("\\", "/") for p in expected}
    permitted = {"."}
    for d in directories:
        while d != ".":
            permitted.add(d)
            d = str(Path(d).parent).replace("\\", "/")
    for p in root.rglob("*"):
        if p.is_dir():
            require(p.relative_to(root).as_posix() in permitted, f"Unexpected directory: {p}")
    require(digest((root / "index.html").read_bytes()) == manifest["index_sha256"], "Index checksum mismatch")
    SafeHTML().feed((root / "index.html").read_text(encoding="utf-8"))
    if previous is not None:
        old = read_json(Path(previous) / "revision.json")
        oldreg = registry_from_manifest(old)
        oldpaths = next(r["documents"] for r in oldreg["releases"] if r["id"] == oldreg["latest"])
        verify(repo, previous, oldpaths, oldreg)
        require(old["source_repository"] == manifest["source_repository"] and
                old["publication_type"] == manifest["publication_type"], "Historical package identity changed")
        now = {r["id"]: r for r in manifest["releases"]}
        for release in old["releases"]:
            require(now.get(release["id"]) == release, "Historical manifest changed or release removed")
            for entry in release["artifacts"]:
                p = entry["path"]
                require((root/p).read_bytes() == (Path(previous)/p).read_bytes(), f"Historical bytes changed: {p}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--allowlist", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    try:
        verify(args.repo, args.package, allowlist(args.allowlist), registry(args.registry), args.previous)
        print("Verified inventory, checksums, HTML safety and exact Git source bytes." +
              (" Historical package comparison passed." if args.previous else " No prior-package comparison requested."))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
