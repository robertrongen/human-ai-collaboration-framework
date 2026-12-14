"""Build the current documentation snapshot from supplied exact Git objects.

This low-level function is not a source-selection CLI or production permission.
The trusted caller selects authoritative main. No history or registry is consumed.
"""
import html
from pathlib import Path
import posixpath
import re
import runpy
import tempfile

from publication_common import (CURRENT_DOCUMENTS, CURRENT_IMAGES, CURRENT_PUBLIC_ORIGIN, CURRENT_RENDERER,
    CURRENT_REPOSITORY, CURRENT_STYLESHEET, current_artifact_specs, digest, encode, git, require,
    require_current_origin, source)
from publication_render import page, render

verify_snapshot = runpy.run_path(str(Path(__file__).with_name("verify-latest.py")))["verify_snapshot"]

GOOGLE_SITE_VERIFICATION_TAG = (
    b'<meta name="google-site-verification" '
    b'content="oe3arXNbhj1pJthUUW5638gJjFNX3-LToJzGbjCo66s" />'
)

SEARCH_DESCRIPTIONS = {
    "index.html": ("Published documents",
                   "Browse the current Human-AI Collaboration Framework publication, including the user guide, "
                   "project configuration, core instructions, practices and resources."),
    "README.html": ("User guide and setup",
                    "Learn how to collaborate with AI using HACF and set up a project in your AI environment "
                    "while preserving human decision authority."),
    "project-configuration.html": ("Project configuration template",
                                   "Copy the HACF project template to define project purpose, authoritative "
                                   "information, authority, constraints and how collaboration starts."),
    "framework/core.html": ("Core instructions",
                            "Read the nine HACF obligations for human-AI collaboration, including decision "
                            "authority, revision selection, information governance and assurance."),
    "framework/methodology.html": ("Collaboration methodology reference",
                                   "Find the canonical HACF collaboration methodology in the core instructions "
                                   "and selective practices."),
    "framework/practices.html": ("Selective practices",
                                 "Use HACF practices for exploration, experimentation, delegation, evaluation, "
                                 "project continuity and continuous improvement."),
    "framework/resources.html": ("Resource register",
                                 "Find optional methods and resources for HACF practices, with selection cues, "
                                 "fallbacks and evidence limits."),
    "framework/roles.html": ("Assignment roles",
                             "Explore HACF responsibilities for research, coding, auditing, reviewing and coordination."),
}


def search_metadata(path):
    title, description = SEARCH_DESCRIPTIONS[path]
    return f"{title} | Human-AI Collaboration Framework (HACF)", description, f"{CURRENT_PUBLIC_ORIGIN}/{path}"


def build_snapshot(repo, source_commit, builder_commit, output):
    require(isinstance(builder_commit, str) and re.fullmatch(r"[0-9a-f]{40}", builder_commit),
            "Expected exact full builder commit SHA")
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),
            "Latest snapshot output already exists")
    require(output.parent.is_dir() and all(not p.is_symlink() and not p.is_junction()
            for p in output.parents), "Unsafe latest snapshot output ancestor")
    require_current_origin(repo)
    require(git(repo, "cat-file", "-t", builder_commit).strip() == b"commit", "Builder identity is not a commit")
    documents = {path: source(repo, source_commit, path) for path in CURRENT_DOCUMENTS}
    manifest = {"schema_version": 1, "publication_type": "latest-main", "source_repository": CURRENT_REPOSITORY,
        "source_commit": source_commit, "builder_commit": builder_commit, "renderer": CURRENT_RENDERER,
        "documents": list(CURRENT_DOCUMENTS), "artifacts": []}
    blobs = {}
    for document, path, media, kind in current_artifact_specs():
        if kind == "source":
            data = documents[document] if document in documents else source(repo, source_commit, document)
        else:
            data, _issues = render(documents[document], document, documents,
                lambda p: source(repo, source_commit, p), CURRENT_REPOSITORY, source_commit,
                publication_type="production-candidate",
                inline_images=CURRENT_IMAGES if document == "README.md" else (),
                stylesheet=posixpath.relpath(CURRENT_STYLESHEET, posixpath.dirname(path) or "."),
                search_metadata=search_metadata(path))
        blobs[path] = data
        manifest["artifacts"].append({"document": document, "path": path, "media_type": media,
                                     "kind": kind, "sha256": digest(data)})
    body = ('<h1>Framework current snapshot</h1>'
            '<p>Source repository ' + html.escape(manifest["source_repository"]) + '</p>'
            '<p>Source commit: ' + html.escape(source_commit) +
            '</p><p>Delivery status is recorded separately.</p>')
    for document in CURRENT_DOCUMENTS:
        path = document[:-3]+".html" if document.endswith(".md") else document
        body += '<p><a href="'+html.escape(path, quote=True)+'">'+html.escape(document)+'</a></p>'
    index = page(body, search_metadata=search_metadata("index.html"))
    index = index.replace(b"<head>", b"<head>" + GOOGLE_SITE_VERIFICATION_TAG, 1)
    blobs["index.html"] = index
    manifest["index_sha256"] = digest(blobs["index.html"])
    blobs["revision.json"] = encode(manifest)
    with tempfile.TemporaryDirectory(prefix="latest-snapshot-stage-") as temporary:
        stage = Path(temporary)
        for path, data in blobs.items():
            destination = stage/path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        verify_snapshot(repo, stage, source_commit, builder_commit)
        output.mkdir()
        for path, data in blobs.items():
            destination = output/path
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(data)
    return manifest
