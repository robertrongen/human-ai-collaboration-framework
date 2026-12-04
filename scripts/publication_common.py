"""Shared input rules and Git access; no rendering or package generation here."""
import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def encode(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(value):
    require(isinstance(value, str) and value, "Expected nonempty relative path")
    require(not any(c in value for c in "\\:%?#\x00"), f"Unsafe path: {value!r}")
    require(all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) and p not in (".", "..")
                and not p.endswith(".") and p.split(".")[0].upper() not in
                {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)),
                 *(f"LPT{i}" for i in range(10))}
                for p in value.split("/")), f"Unsafe path: {value!r}")
    require(not PurePosixPath(value).is_absolute(), f"Absolute path: {value}")
    return value


def allowlist(path):
    return validate_allowlist(read_json(path))


def validate_allowlist(paths):
    require(isinstance(paths, list) and paths, "Allowlist must be a nonempty array")
    for p in paths:
        safe_path(p)
        require(p == "LICENSE" or p.endswith(".md"), f"Unsupported source type: {p}")
        require(not p.startswith(("source/", ".")), f"Forbidden source path: {p}")
    outputs = [q for p in paths for q in ([p, p[:-3]+".html"] if p.endswith(".md") else [p])]
    require(len({p.casefold() for p in outputs}) == len(outputs), "Duplicate/colliding paths")
    for p in outputs:
        require(not any(q.startswith(p + "/") for q in outputs), "File/directory collision")
    return sorted(paths)


def registry(path):
    return validate_registry(read_json(path))


def validate_registry(value):
    require(isinstance(value, dict) and set(value) == {
        "schema_version", "publication_type", "source_repository", "latest", "releases"},
        "Registry fields do not match supported schema")
    schema = value["schema_version"]
    require(type(schema) is int and schema in (2, 3),
            "Schema 2 required for local candidates, or schema 3 for production candidates; retain schema 1 separately")
    kinds = ("local-candidate", "synthetic-test") if schema == 2 else (
        "production-candidate", "synthetic-production-candidate")
    require(value["publication_type"] in kinds, "Publication type does not match schema")
    require(isinstance(value["source_repository"], str) and
            re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value["source_repository"]) and
            all(p not in (".", "..") for p in value["source_repository"].split("/")),
            "Expected owner/repository identifier")
    if value["publication_type"] == "production-candidate":
        require(value["source_repository"] == "robertrongen/human-ai-collaboration-framework",
                "Production source must be the authoritative repository")
    releases = value["releases"]
    require(isinstance(releases, list) and releases, "Registry requires releases")
    ids, commits = set(), set()
    for release in releases:
        fields = {"id", "source_commit", "timestamp", "documents"} | ({"builder_commit"} if schema == 3 else set())
        require(isinstance(release, dict) and set(release) == fields,
                "Release requires id, source_commit, timestamp, documents")
        ordered = validate_allowlist(release["documents"])
        require(release["documents"] == ordered, "Release documents must be explicitly sorted")
        require(isinstance(release["id"], str) and re.fullmatch(r"[A-Za-z0-9_-]+", release["id"]),
                "Unsafe release id")
        sha = release["source_commit"]
        require(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha),
                "Source revision must be a full lowercase 40-character commit SHA")
        if schema == 3:
            require(release["id"] == sha, "Production release id must equal source SHA")
            require(isinstance(release["builder_commit"], str) and
                    re.fullmatch(r"[0-9a-f]{40}", release["builder_commit"]), "Expected exact builder commit SHA")
        stamp = release["timestamp"]
        require(isinstance(stamp, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", stamp),
                "Timestamp must be explicit UTC YYYY-MM-DDTHH:MM:SSZ")
        datetime.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
        require(release["id"] not in ids and sha not in commits, "Duplicate release id or commit")
        ids.add(release["id"])
        commits.add(sha)
    require(isinstance(value["latest"], str) and value["latest"] in ids,
            "Latest must name an explicit release id")
    value["releases"] = sorted(releases, key=lambda r: r["id"])
    return value


def check_latest_scope(paths, reg):
    """The independent scope file constrains latest, not historical releases."""
    latest = next(r for r in reg["releases"] if r["id"] == reg["latest"])
    require(latest["documents"] == validate_allowlist(paths),
            "Latest release documents must match the supplied allowlist")


def registry_from_manifest(manifest):
    require(isinstance(manifest, dict) and manifest.get("schema_version") in (2, 3),
            "Schema 2 required (or schema 3) for history; retain schema 1 packages separately")
    result = {k: manifest[k] for k in
              ("schema_version", "publication_type", "source_repository", "latest")}
    fields = ("id", "source_commit", "timestamp", "documents") + (("builder_commit",) if manifest["schema_version"] == 3 else ())
    result["releases"] = [{k: r[k] for k in fields}
                          for r in manifest["releases"]]
    return validate_registry(result)


def git(repo, *args):
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(repo), *args],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(result.returncode == 0, "Git lookup failed: " + result.stderr.decode(errors="replace").strip())
    return result.stdout


def source(repo, sha, path):
    require(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha), "Expected exact full commit SHA")
    safe_path(path)
    require(git(repo, "cat-file", "-t", sha).strip() == b"commit", f"Not a commit: {sha}")
    # Inspect every tree component: a symlink ancestor must never be followed.
    parts = path.split("/")
    for i in range(len(parts)):
        prefix = "/".join(parts[:i+1])
        entry = git(repo, "ls-tree", sha, "--", prefix).decode().strip()
        require(bool(entry), f"Missing allowlisted file at {sha}: {path}")
        mode = entry.split()[0]
        require(mode in (("100644", "100755") if i == len(parts)-1 else ("040000",)),
                f"Symlink/submodule/non-file source rejected: {prefix}")
    return git(repo, "cat-file", "blob", f"{sha}:{path}")


def inventory(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(),
            f"Package must be an ordinary directory: {root}")
    require(all(not p.is_symlink() and not p.is_junction() for p in root.absolute().parents),
            "Package ancestors cannot be symlinks/junctions")
    files = set()
    for p in root.rglob("*"):
        require(not p.is_symlink() and not p.is_junction(), f"Symlink/junction rejected: {p}")
        if p.is_file():
            files.add(p.relative_to(root).as_posix())
        else:
            require(p.is_dir(), f"Special output rejected: {p}")
    return files


def artifact_specs(paths, sha):
    for p in paths:
        yield p, f"revisions/{sha}/{p}", "text/markdown" if p.endswith(".md") else "text/plain", "source"
        if p.endswith(".md"):
            yield p, f"revisions/{sha}/{p[:-3]}.html", "text/html", "html"


# Latest-only publication is a separate contract; legacy history helpers above
# remain unchanged. These constants carry no production authorization.
CURRENT_REPOSITORY = "robertrongen/human-ai-collaboration-framework"
CURRENT_ORIGIN = f"https://github.com/{CURRENT_REPOSITORY}"
CURRENT_PUBLIC_ORIGIN = "https://hacf-framework-publication.robert-1a0.workers.dev"
CURRENT_DOCUMENTS = tuple(sorted(("README.md", "LICENSE", "framework/core.md", "framework/practices.md",
                                  "framework/methodology.md", "framework/resources.md", "project-configuration.md")))
CURRENT_IMAGES = (
    "assets/collaboration-arrangements.png",
    "assets/document-structure.png",
    "assets/framework-implementation.png",
    "assets/getting-started-with-hacf.png",
    "assets/hacf.png",
)
CURRENT_README_STYLESHEET = "assets/readme.css"
CURRENT_RENDERER = "publication-v2+markdown-it-py-4.3.0+mdurl-0.1.2+provenance-v1+latest-v3"


def require_current_origin(repo):
    url = git(repo, "config", "--get", "remote.origin.url").decode().strip()
    require(url in (CURRENT_ORIGIN, CURRENT_ORIGIN + ".git"), "Unexpected source repository remote")


def current_artifact_specs(paths=CURRENT_DOCUMENTS):
    paths = tuple(paths)
    require(paths == CURRENT_DOCUMENTS, "Latest snapshot requires exactly the allowlisted documents")
    for path in paths:
        yield path, path, "text/markdown" if path.endswith(".md") else "text/plain", "source"
        if path.endswith(".md"):
            yield path, path[:-3]+".html", "text/html", "html"
    for path in CURRENT_IMAGES:
        yield path, path, "image/png", "source"
    yield CURRENT_README_STYLESHEET, CURRENT_README_STYLESHEET, "text/css", "source"


def validate_current_manifest(value):
    require(isinstance(value, dict) and set(value) == {
        "schema_version", "publication_type", "source_repository", "source_commit", "builder_commit",
        "renderer", "documents", "artifacts", "index_sha256"}, "Invalid latest snapshot manifest fields")
    require(type(value["schema_version"]) is int and value["schema_version"] == 1 and
            value["publication_type"] == "latest-main" and value["source_repository"] == CURRENT_REPOSITORY,
            "Invalid latest snapshot identity/version")
    for key in ("source_commit", "builder_commit"):
        require(isinstance(value[key], str) and re.fullmatch(r"[0-9a-f]{40}", value[key]),
                "Latest snapshot requires exact source and builder commits")
    require(value["renderer"] == CURRENT_RENDERER, "Unexpected latest renderer identity")
    require(value["documents"] == list(CURRENT_DOCUMENTS), "Latest snapshot scope/order changed")
    require(isinstance(value["index_sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", value["index_sha256"]),
            "Invalid latest index digest")
    specs = list(current_artifact_specs())
    require(isinstance(value["artifacts"], list) and len(value["artifacts"]) == len(specs),
            "Invalid latest artifact inventory")
    for artifact, (document, path, media, kind) in zip(value["artifacts"], specs):
        require(isinstance(artifact, dict) and set(artifact) == {"document", "path", "media_type", "kind", "sha256"},
                "Invalid latest artifact fields")
        require((artifact["document"], artifact["path"], artifact["media_type"], artifact["kind"]) ==
                (document, path, media, kind), "Latest artifact scope/order changed")
        require(isinstance(artifact["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", artifact["sha256"]),
                "Invalid latest artifact digest")
    return value
