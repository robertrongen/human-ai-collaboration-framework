# Local framework retrieval builder — WP1-A.2

The current approved direction is **latest approved main only**. See
[LATEST.md](LATEST.md) for the simplified snapshot, exact approval and delivery
implementation. Historical publication continuity is no longer required. Earlier
modules and reports below remain preserved research evidence; they are not
dependencies of the latest-only publication path. Production remains disabled.

WP1-B adds schema 3 production-candidate contracts, deterministic archives, mock release/deployment state handling and disabled production workflow definitions. See [RELEASES.md](RELEASES.md) for the current release-control commands, boundaries and activation guide. The schema 2 instructions and WP1-A.2 evidence below remain applicable.

This is a local-only builder and verifier for framework retrieval artifacts.
GitHub remains the authoritative source and primary human-facing documentation
location. Cloudflare retrieval, manual approval of an exact SHA and separate
OneDrive delivery are approved architectural directions; none is implemented here.
The real candidate scope remains the same six files. No package is approved for
public distribution.

## Run

Python 3.12+ and Git are required. The builder and tests also require the two
hash-pinned wheels in `publication/requirements.txt`. The independent verifier uses
only the Python standard library. Run from the repository root in PowerShell:

```powershell
python -m venv "$env:TEMP\framework-publication-env"
$pubPython = "$env:TEMP\framework-publication-env\Scripts\python.exe"
& $pubPython -m pip install --only-binary=:all: --require-hashes -r publication/requirements.txt
& $pubPython -B -m unittest discover -s tests -v
& $pubPython -B scripts/build-publication.py --repo . --allowlist publication/allowlist.json --registry publication/releases.json --output "$env:TEMP\framework-candidate-a2"
python -B scripts/verify-publication.py --repo . --allowlist publication/allowlist.json --registry publication/releases.json --package "$env:TEMP\framework-candidate-a2"
```

Choose output directories that do not exist. To extend history, supply a separate
schema 2 registry containing every previous release unchanged plus the new release,
and pass `--previous <retained-package>` to both build and verify commands. Pass
an allowlist matching the release explicitly named `latest`. Latest may remain an
older release; it is never inferred from main, timestamps or directory ordering.

Both commands return nonzero on invalid input or failed checks. Link issues are
printed and recorded in the manifest; they do not prevent a local candidate build.
Output is staged and verified, then written into an exclusively created directory.
Existing destinations, including empty directories, are rejected. A disk/write
failure during final copying may leave a partial new output; use a different
output path and retain the incomplete one for diagnosis. No files are staged in Git.
Use an ordinary local directory without concurrent adversarial writers.

## Schema 2 and release scope

The registry root has exactly `schema_version` (integer 2), `publication_type`
(`local-candidate` or `synthetic-test`), `source_repository` (`owner/repository`),
`latest` (explicit release id), and `releases`. Each release has exactly:

| Field | Meaning |
| --- | --- |
| `id` | Unique local release identifier |
| `source_commit` | Full lowercase 40-character Git commit SHA |
| `timestamp` | Explicit UTC `YYYY-MM-DDTHH:MM:SSZ` |
| `documents` | Explicit sorted, nonempty source-relative document inventory |

Each release can independently add or omit documents. Every historical inventory
remains unchanged. The separate `allowlist.json` is an independent check on the
release designated `latest`, rather than a ceiling on all historical releases.
All other release inventories are explicitly authorized inputs in the registry;
none is discovered from the checkout. The real registry and latest allowlist both
contain exactly README, LICENSE and the four framework documents. Synthetic tests
alone exercise changed scopes. One release per unique source SHA is supported;
changing scope at the same SHA would require a separately reviewed layout change.

Paths remain restricted to portable ASCII components. Absolute paths, traversal,
backslashes, Windows device names, duplicates and output collisions are rejected.
Only Markdown and LICENSE can be published. Source bytes come from exact Git
objects with replace objects disabled. Regular Git tree/file modes are required;
symlinks and submodules are rejected. Output inventory rejects symlinks, junctions,
special files and unexpected files/directories. Registry schema and duplicate JSON
keys are checked before building.

`revision.json` contains the same metadata, with each release expanded to include
`renderer`, `link_issues` and `artifacts`. Each artifact has `document`, `path`,
`kind` (`source` or `html`), `media_type`, and SHA-256 `sha256`. The root records
`renderer` and `index_sha256`. The verifier derives artifact paths independently
from each registry release's `documents`, then compares the manifest inventory,
checksums and original bytes. It does not infer a release's scope from that release's
artifact entries or the source tree. Root `index.html` has the fixed HTML media type.
The manifest cannot hash itself; a trusted external checksum is needed.

The layout is unchanged: `index.html`, `revision.json`, and
`revisions/<full-sha>/<source-relative-path>`, with an HTML sibling for every Markdown
file. LICENSE stays plain text. The real package has 13 files, including eleven
revision artifacts. JSON keys are sorted, releases sort by id, document paths sort
lexically, and original files precede their HTML derivatives. Serialization uses
ASCII escapes, two-space indentation and a final LF. Original Markdown and LICENSE
are never rewritten, including line endings.

Schema 1 packages from WP1-A remain untouched in their original local directories.
Schema 2 deliberately rejects schema 1 registries and historical packages with an
explicit migration message. There is no implicit upgrade or claimed continuity
across schemas. Rebuild a fresh schema 2 candidate from explicit metadata, retaining
the old packages and their integrity evidence. Carrying schema 1 history forward
would require a separately reviewed migration. Existing historical release metadata
is never rewritten merely to fit the new schema.

## Rendering, references and dependency choice

The old line-based renderer represented lists and tables as text. Supporting the
requested structures would have required substantial custom parsing. It has been
replaced with `markdown-it-py==4.3.0` and its sole runtime dependency
`mdurl==0.1.2`. Both are MIT licensed; their installed license files were inspected.
Versions and wheel SHA-256 values are pinned, and the renderer refuses other
installed versions. No package code is vendored into the repository. Sources:
[parser release](https://pypi.org/project/markdown-it-py/4.3.0/),
[mdurl release](https://pypi.org/project/mdurl/0.1.2/),
[parser security guidance](https://markdown-it-py.readthedocs.io/en/latest/security.html).

The CommonMark parser runs with raw HTML, linkification and typography replacement
disabled, and its built-in table rule enabled. This preserves heading hierarchy,
ordered/unordered and nested lists, tables, emphasis, inline and fenced code,
reference/inline links and block quotations. No optional parser plugins, theme,
JavaScript, styles or highlighters are installed. Table alignment uses constrained
`align` values. Fence language annotations do not create classes or a highlighter.
Images retain their description and a safe reference as a text link, without
embedding or fetching a resource.

Link tokens are filtered before HTML is emitted. Only HTTP, HTTPS and mailto external
schemes are accepted. Malformed/control-bearing URLs, protocol-relative URLs,
repository escapes and unsafe targets are reported and rendered as text. The parser
is deliberately allowed to recognize unsafe link destinations so the independent
resolver can reject and report them; unfiltered token output must never be rendered.
Raw HTML is escaped. Output has a restrictive CSP. The independent standard-library
HTML parser checks permitted tags, attributes, URL schemes and commit-specific
GitHub reference markers; it does not import the Markdown renderer.

Internal references work as follows:

- Included documents link to HTML or LICENSE in the same revision directory.
- Excluded ordinary files are read only from the exact source commit to validate
  existence and Markdown fragments, then linked to
  `https://github.com/<repository>/blob/<full-sha>/<path>`.
- GitHub references have `data-reference="github"`, an explanatory title where
  applicable and a visible `[GitHub @ <short-sha>]` label. They cannot silently
  point to `main`. Source paths are validated and URL components encoded.
- Missing/unsafe targets and missing fragments remain visible text and produce
  `link_issues`. Original Markdown links remain byte-identical.

All ten previously unresolved README occurrences now resolve to exact-commit
GitHub references, including the four adoption fragments. They refer to AGENTS,
CLAUDE, CONTRIBUTING, userguide and the two adoption documents. None of those files
is added to the package. The real six-file candidate has zero link issues.

Heading identifiers use parsed visible heading text, punctuation removal and
collision-aware suffixes. The real snapshot's fragments were checked. This is not
a complete reproduction of every GitHub Unicode/HTML heading edge case. Raw HTML
links are displayed as text, not interpreted or audited as Markdown references.
Undefined or syntactically malformed Markdown reference definitions can remain
literal text under CommonMark rules. User-authored external links are preserved
as safe URLs, not pinned or checked for HTTP reachability.

Pinned dependencies improve reproducibility but add a package supply-chain and
update obligation. Wheel hashes verify the selected bytes, not the author's
trustworthiness or absence of vulnerabilities. HTML is explicitly disabled rather
than relying on the parser's raw-HTML-enabled default. Dependency/runtime upgrades
require tests, review and a new renderer identifier. Historical HTML is copied
rather than re-rendered with upgraded dependencies.

## Preservation and verification limits

Keep the previous complete package as trusted comparison evidence and use
`--previous` for every continuation build and verification. Previous schema 2
packages are verified using their own release inventories. Existing release records,
including documents, timestamps, renderer identifiers, link reports, artifact
metadata and checksums, must remain equal. All historical artifact bytes are copied
unchanged. Adding/removing documents affects only the new release. Changing the
renderer for a new release leaves prior HTML unchanged.

Without `--previous`, a build is a fresh reconstruction, not evidence of historical
continuity. Deterministic cold builds and preservation are separate checks. Retain
Git objects, package evidence, implementation source and runtime/dependency versions.
These local tools detect mutation against retained evidence; they do not provide
immutable storage, signatures or protection against simultaneous replacement of a
package and its trust evidence. The source repository identifier is supplied by the
caller; local Git lookup does not prove upstream ownership or approval.

The verifier independently checks schema, per-release inventory, checksums, Git
source bytes, safe HTML and optional prior-package equality. Shared helpers cover
input rules, hashing, expected paths and Git reads. It never renders Markdown.
It does not prove complete semantic equivalence, report completeness, browser
behaviour, HTTP accessibility, upstream authenticity or production authorization.
The collection is small and artifacts are buffered in memory. Concurrent hostile
filesystem modification is outside the operating assumptions.

## WP1-A.2 completion evidence

Arrangement: Delegate. Approved assignment pin
`a2fd7a7d9d8b1d634f625083be0813b3d5972c8e` was rechecked: core first, then README
setup reference and practices including SP3/SP4/SP5. Repository AGENTS.md and
`origin/main` core/practices were also rechecked. The assignment pin was retained.
No canonical guidance or existing project record was changed.

Branch remains `wp1-a-publication-builder`, HEAD/source baseline
`aae5aaf0bccaaeadb48b0a41869aa1e116decbce`. The previous uncommitted implementation
was refined in place within this assignment. The unrelated untracked workspace file
and both original WP1-A candidate packages were preserved, with byte hashes checked.
Only publication documentation/configuration, the builder/verifier/helpers, tests
and the new dependency declaration were changed. No files were staged.

Validation environment: CPython 3.12.0, Windows, markdown-it-py 4.3.0 and mdurl 0.1.2.
Dependencies were installed using `--only-binary=:all: --require-hashes` in
`C:\github\wp1-a2-environment-20261202`, outside the repository. No global Python
installation was modified. The standalone verifier was also run with base Python.

Final regression command:
`C:\github\wp1-a2-environment-20261202\Scripts\python.exe -B -m unittest discover -s tests -v`.
**36 tests passed**, with no failures or skips in the final run (91.758 seconds
reported by unittest; 92.166 seconds including process startup). The full results
and measured duration are in the review archive's
`review/test-results.txt` and `review/test-execution.json`.
All 22 earlier tests remain, adapted to schema 2 and the revised reference policy.
New tests cover T23–T32, schema compatibility, independently rejected metadata and
release-removal mutations, and moving-branch GitHub markers. One initial run had
32 passes and one failure: a legacy reference-link fixture lacked the CommonMark
paragraph break. The fixture was corrected while preserving missing-fragment
coverage. This was not an unresolved product failure.

Two final cold builds were executed with identical registry/dependencies and no
`--previous`, into previously nonexistent directories:

- `C:\github\wp1-a2-review-20261202\final-a`
- `C:\github\wp1-a2-review-20261202\final-b`

Both complete inventories and every SHA-256 match: all 13 files, including HTML,
index and manifest. Exact commands, versions and every file checksum are recorded
in `review/cold-build-comparison.json`. Manifest SHA-256:
`2bd63032a7d67e7ae5cad1befa4aec36d0c21de5c16da39cb6080b1faf620fff`.
Each package also passed standalone verification against the real Git source bytes.
This cold-build evidence is independent of the synthetic historical-preservation
tests, which compare retained records and artifact bytes across changed scope and
renderer versions.

Generated HTML was inspected by reading its structure and text with HTMLParser:
README has 14 headings across h1–h4, two tables, six block quotations and inline code;
its ten GitHub references have the exact baseline SHA and retain valid fragments.
Core has its three headings, all nine CI responsibilities as list items with strong
labels, practice links and the arrangement table. Practices has all six SP sections,
the resource section, labelled guidance, emphasis and list structure. The detailed
heading, element and URL inventory is in `review/html-inspection.json`. Synthetic
fixtures separately check nested/ordered lists, full/collapsed/shortcut reference
links, duplicate headings, fenced code, alignment and unsafe inputs. No browser
visual inspection or complete semantic-equivalence proof is claimed.

The independent review archive is outside the repository:
`C:\github\wp1-a2-review-20261202.zip`.
It contains the nine implementation/configuration/documentation/test files, final
execution evidence, dependency/license evidence, and one complete representative
six-source package. `CONTENTS.sha256` enumerates and hashes every other archive
entry; its own integrity is covered by the complete ZIP checksum. The exact ZIP
SHA-256 is supplied in the handoff and adjacent `.zip.sha256` file. Workspace files,
Git metadata, environments, credentials, private records and assignment text are
excluded. The archive is local only and was not uploaded.

Next assignments must address manual production approval enforcement for an exact
SHA, durable artifact storage and trust evidence, provider headers/configuration,
and live retrieval checks. Main merges must not trigger publication. OneDrive
remains separate. No Actions, Cloudflare, OneDrive, production approval mechanism,
credential operations, permission changes or deployment were implemented.

No framework-repository commits, pushes, merges or PRs occurred. Synthetic fixture
commits were confined to temporary test repositories. Existing human work and prior
candidate outputs were not deleted or overwritten. Local side effects consist of
the authorized uncommitted implementation refinements, an isolated environment,
new candidate/evidence directories and the review archive.
