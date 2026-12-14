"""Assemble the public HACF source documents at an exact Git commit."""
import argparse
from pathlib import Path
import re
import subprocess


REPOSITORY = "https://github.com/robertrongen/human-ai-collaboration-framework"
SOURCE_PATHS = (
    "README.md",
    "project-configuration.md",
    "framework/core.md",
    "framework/practices.md",
    "framework/methodology.md",
    "framework/resources.md",
    "framework/roles.md",
    "LICENSE",
)


def git(repo, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repo), *args],
        check=True, capture_output=True,
    ).stdout


def build(repo, commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or git(repo, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("Expected a full Git commit SHA")

    date = git(repo, "show", "-s", "--format=%cI", commit).decode("ascii").strip()
    contents = "\n".join(f"- `{path}`" for path in SOURCE_PATHS)
    sections = [(
        "# Human–AI Collaboration Framework (HACF)\n\n"
        f"- Canonical repository: <{REPOSITORY}>\n"
        f"- Source commit: `{commit}`\n"
        f"- Source commit date: {date}\n\n"
        "Apply the core instructions in `framework/core.md` and consult the remaining guidance selectively. "
        "Resolve relative links in the context of each original document path at the source commit.\n\n"
        "This consolidated document is a derived distribution artifact. It does not establish a separate "
        "authority or an explicit revision pin. Preserve any applicable explicit pins.\n\n"
        "## Contents\n\n"
        f"{contents}\n"
    ).encode("utf-8")]

    for path in SOURCE_PATHS:
        entry = git(repo, "ls-tree", commit, "--", path)
        if not entry.startswith((b"100644 blob ", b"100755 blob ")):
            raise ValueError(f"Required source is missing or is not a regular Git file: {path}")
        data = git(repo, "cat-file", "blob", f"{commit}:{path}")
        data.decode("utf-8")
        sections.extend((f"\n\n---\n\n## Source: `{path}`\n\n".encode("utf-8"), data))

    return b"".join(sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="Full SHA of the source commit")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Path to the Git checkout")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="Directory for HACF.md")
    args = parser.parse_args()
    try:
        data = build(args.repo, args.commit)
        (args.output_dir / "HACF.md").write_bytes(data)
    except subprocess.CalledProcessError as exc:
        parser.exit(1, f"Git could not read the specified revision or its sources: {exc.stderr.decode(errors='replace').strip()}\n")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
