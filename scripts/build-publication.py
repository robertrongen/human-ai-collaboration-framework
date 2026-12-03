"""Build local-only candidate artifacts from exact Git commits. Never deploys."""
import argparse
import copy
import html
from pathlib import Path
import runpy
import sys
import tempfile
from publication_common import (allowlist, artifact_specs, digest, encode, read_json,
                                registry, require, source, validate_allowlist, validate_registry,
                                check_latest_scope, registry_from_manifest)
from publication_render import FORMAT, page, render

verify = runpy.run_path(str(Path(__file__).with_name("verify-publication.py")))["verify"]


def build(repo, paths, reg, output, previous=None):
    paths = validate_allowlist(paths)
    reg = validate_registry(copy.deepcopy(reg))
    check_latest_scope(paths, reg)
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink(), f"Output already exists: {output}")
    require(output.parent.is_dir(), "Output parent must already exist")
    require(all(not p.is_symlink() and not p.is_junction() for p in (output.parent, *output.parents)),
            "Output ancestors cannot be symlinks/junctions")
    manifest = copy.deepcopy(reg)
    manifest["renderer"] = FORMAT
    old_releases = {}
    if previous is not None:
        old = read_json(Path(previous) / "revision.json")
        oldreg = registry_from_manifest(old)
        oldpaths = next(r["documents"] for r in oldreg["releases"] if r["id"] == oldreg["latest"])
        verify(repo, previous, oldpaths, oldreg)
        require(old["source_repository"] == reg["source_repository"] and
                old["publication_type"] == reg["publication_type"], "Prior package identity mismatch")
        old_releases = {r["id"]: r for r in old["releases"]}
        require(set(old_releases) <= {r["id"] for r in reg["releases"]}, "Cannot remove historical releases")
    blobs = {}
    for i, release in enumerate(reg["releases"]):
        if release["id"] in old_releases:
            record = copy.deepcopy(old_releases[release["id"]])
            require(all(record[k] == v for k, v in release.items()), "Cannot alter historical metadata")
            for entry in record["artifacts"]:
                blobs[entry["path"]] = (Path(previous) / entry["path"]).read_bytes()
        else:
            documents = {p: source(repo, release["source_commit"], p) for p in release["documents"]}
            record = {**release, "renderer": FORMAT, "artifacts": [], "link_issues": []}
            for doc, dest, media, kind in artifact_specs(release["documents"], release["source_commit"]):
                if kind == "source":
                    data = documents[doc]
                else:
                    data, issues = render(documents[doc], doc, documents,
                                          lambda p: source(repo, release["source_commit"], p),
                                          reg["source_repository"], release["source_commit"])
                    record["link_issues"].extend(issues)
                blobs[dest] = data
                record["artifacts"].append({"document": doc, "path": dest, "media_type": media,
                                            "kind": kind, "sha256": digest(data)})
        manifest["releases"][i] = record
    body = '<h1>Local candidate package</h1><p>No public release approval.</p><p>Latest candidate: ' + html.escape(reg["latest"]) + '</p>'
    for r in reg["releases"]:
        for p in r["documents"]:
            target = f'revisions/{r["source_commit"]}/{p[:-3] + ".html" if p.endswith(".md") else p}'
            body += '<p><a href="' + html.escape(target, quote=True) + '">' + html.escape(r["id"] + ": " + p) + '</a></p>'
    blobs["index.html"] = page(body)
    manifest["index_sha256"] = digest(blobs["index.html"])
    blobs["revision.json"] = encode(manifest)
    # Verify a staging package before reserving a new destination. Never replace outputs.
    with tempfile.TemporaryDirectory(prefix="publication-stage-") as temp:
        stage = Path(temp)
        for p, data in blobs.items():
            dest = stage / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        verify(repo, stage, paths, reg, previous)
        output.mkdir()  # exclusive reservation; a racing pre-existing destination fails
        for p, data in blobs.items():
            dest = output / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--allowlist", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--previous", type=Path, help="Retained historical package; verified and copied byte-for-byte")
    args = parser.parse_args()
    try:
        result = build(args.repo, allowlist(args.allowlist), registry(args.registry), args.output, args.previous)
        print(f"Built LOCAL ONLY package: {args.output}")
        for release in result["releases"]:
            for issue in release["link_issues"]:
                print(f'LINK {release["id"]}: {issue["document"]}: {issue["target"]} ({issue["reason"]})')
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
