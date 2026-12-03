# Controlled publication contracts — WP1-B

> Historical WP1-B research. The current service follows [LATEST.md](LATEST.md).
> The earlier manual workflow and its activation procedure are retired.

WP1-B is implemented locally. **63 tests passed**: the accepted 36-test regression
suite, B01–B24, and three additional release-control tests. Both workflow definitions
passed actionlint 1.7.12. All releases, reviewers, attestations, deployments and HTTP
responses exercised here were synthetic. No production source SHA is approved.

## Context and implementation

Arrangement: Delegate. The approved framework pin remains
`a2fd7a7d9d8b1d634f625083be0813b3d5972c8e`. Core, README setup guidance and relevant
practices (including SP3/SP4/SP5) were retrieved from Git at that pin. Repository
AGENTS.md and origin/main core/practices were also rechecked. Branch remains
`wp1-a-publication-builder`, with HEAD/source baseline
`aae5aaf0bccaaeadb48b0a41869aa1e116decbce`. Existing implementation changes remain
unstaged and uncommitted. No canonical guidance or project records were edited.

The implementation reuses the accepted builder, renderer and independent verifier.
New files are `scripts/publication_archive.py`, `scripts/publication_release.py`,
`scripts/publication_simulation.py`, `scripts/release-control.py`,
`tests/test_release_control.py`, `publication/production-policy.example.json`, this
report, and the two workflow definitions. `publication_common.py` adds schema 3;
README points here. The renderer dependencies and real six-file scope are unchanged.

## Run locally

Use the existing isolated environment, or install the hash-pinned requirements
as described in README. Run from the repository root:

```powershell
$pubPython = 'C:\github\wp1-a2-environment-20261202\Scripts\python.exe'
& $pubPython -B -m unittest discover -s tests -v
& $pubPython -B scripts/release-control.py simulate --output "$env:TEMP\wp1-b-simulation-new"
```

The output must not already exist. Simulation creates its source repository in a
temporary directory and removes that fixture afterward. Its output contains only
candidate assets, mock release assets, state/live evidence and a review summary.
No external service is contacted by the simulation. `disabled-production --phase`
returns nonzero for every phase and performs no remote operation.

The Python release API separates `prepare`, candidate/approval validation, archive
creation/verification, state transitions and deployment verification. CLI promotion
is intentionally simulation-only. An actual production adapter cannot be enabled
by supplying a JSON approval or setting an environment variable.

## Schema, identity and time

Schema 2 remains supported without changing its layout or local-candidate metadata.
Schema 3 is the smallest release-specific extension: it adds `builder_commit` to
each release and introduces `production-candidate` and
`synthetic-production-candidate` publication types. In either schema 3 type, release
id equals the full source SHA. Real production-candidate metadata requires the
configured authoritative repository, and the release policy fixes the initial six
source paths. Schema 3 still describes a candidate intended for production, not a
claim that it has been approved or deployed.

The registry explicitly identifies latest and contains every release's documents,
source SHA, builder SHA and timestamp. For a new controlled release, timestamp is
preparation time. Approval time is in the separate approval record; deployment and
live observation times are in the state/HTTP evidence. Deployment results are never
inserted into immutable package bytes after approval. Schema 2/3 histories remain
separate; there is no silent migration of accepted schema 2 candidates to production.
The original schema 1 and schema 2 local packages are preserved.

Production id/repository rules are syntax/contract checks, not human authorization.
The example policy has production disabled, no trusted builder commit, no target,
no checkpoint location and no genesis authorization. It records no approved source
revision. The uncommitted implementation cannot yet have a truthful production
builder commit identity. Synthetic fixtures use a distinct committed identity to
exercise the binding; that fixture commit does not contain this implementation.

## Preparation and historical trust

Preparation requires an exact source commit, trusted implementation identity/context,
explicit inventory and a separately supplied trusted checkpoint. It checks the
configured Git origin and requires source ancestry in the authoritative main history.
The workflow checks out the builder at its own trusted main SHA; historical source
files are retrieved as Git objects. Historical scripts, workflows and dependency
files are data and are never executed or installed.

A checkpoint records mode, status, latest, cumulative archive SHA-256, manifest
SHA-256 and the complete immutable release records/inventories/checksums. It must
come from an independently trusted store, not from a package's checksum sidecar.
The in-memory mock store models that separate authority. A real store, its access
policy, durable atomic update mechanism and administrative recovery process are
not implemented or claimed to be validated.

Genesis requires an explicit empty checkpoint and an explicit authorization contract
binding repository, target, source, preparation id and checkpoint digest. Failure to
retrieve history never implies genesis. Continuation requires a live-verified prior
checkpoint plus its complete previous ZIP. Digest, manifest, release identity,
metadata, inventories and source bytes are verified before reuse. Exactly one new
release is permitted, and it must be explicitly designated latest. Missing/extra
revisions, altered historical inventories or an unapproved new scope are rejected.
Every historical artifact and immutable record is preserved by the existing verifier.

## Deterministic archives and release assets

Each candidate provides four assets:

- `hacf-publication.zip`: the complete cumulative publication directory.
- `hacf-publication.zip.sha256`: independently recorded archive digest.
- `revision.json`: exact manifest bytes from the ZIP.
- `release-evidence.json`: preparation/approval evidence appropriate to that phase.

The tag is `publication-<full-source-sha>`. ZIP entries have sorted names, fixed UTC
metadata, fixed regular-file permissions and deterministic compression settings.
The archive digest is separate from document checksums. Reproducibility requires
the same source, metadata, builder, Python/dependencies and zlib implementation.

Archive inspection validates all entries before extraction: portable relative paths,
original filename normalization/NUL differences, duplicates/case collisions,
file/directory collisions, symlinks/non-file modes and encrypted entries are rejected.
Limits are 1,000 entries, 16 MiB per file and 64 MiB total/archive bytes. Extraction
uses a new directory, checks ancestors and resolved boundaries, and opens files
exclusively. Package verification then rejects unexpected or missing artifacts.

## Approval, archival and ordering

The approval contract binds the complete candidate evidence: source SHA, builder
SHA, document inventory, archive SHA-256, expected prior checkpoint digest, target,
preparation/run identifier, preparation time and approval deadline. The default local
contract permits approval for 24 hours after preparation. Approval cannot predate
preparation, be in the future, be rejected or refer to changed evidence. The binding
and archive are checked again before archival. Archival checks the current checkpoint
under a mock lock, independently of workflow concurrency.

The simulated gate is separate from the approval JSON. Both require explicit
simulation mode and a synthetic reviewer. Neither represents independently verified
human authorization. Real promotion fails closed. Production enforcement must come
from an actual protected GitHub environment and authorized reviewer, coupled to the
reviewed candidate's immutable identity and current trusted checkpoint.

The mock release store refuses replacement of an existing tag/assets. It requires
immutable protection and a simulated attestation, verifies the tag's source commit,
all four asset bytes/metadata and the simulated attestation before deployment.
A failed/uncertain archive operation leaves a pending checkpoint and prevents new
releases until reconciliation. No automatic deletion or asset replacement exists.

GitHub documents settings for future immutable releases and commands to verify them:
[immutability settings](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes),
[release/asset verification](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity).
A future adapter must verify actual release protection, tag identity and downloaded
asset bytes, using `gh release verify` and `gh release verify-asset` where supported.
The mock's attestation is labelled SIMULATED and is not a Sigstore verification.
Keep independent backups and trusted checkpoints: immutability is not a complete
answer to administrative deletion, repository/account loss or service loss.

## State and recovery

The explicit transitions are prepared → approved → archived → deployment-attempted
→ deployed → live-verified. Archival can instead become archive-failed or
archive-unverified. A deployment can become failed-deployment; failed live checks
become uncertain-deployment. Invalid transitions are rejected.

The accepted checkpoint is pending from archival until successful live verification.
An archived release is not reported as live. Failed or uncertain deployment retains
the approved archive and blocks later releases. An explicit controlled retry decision
can deploy the same immutable archived bytes again; it does not rebuild or remove
historical revisions. The simulator demonstrates that path and records both identical
attempted archive payloads.

State and checkpoint mutation are in-memory mock operations, protected by a local
lock. Process-crash resumption, durable pending-operation records and transactional
remote checkpoint updates remain integration work. Unknown external outcomes must
be reconciled before resuming; there is no automatic rollback or invented success.

## Workflows and non-operational boundary

The workflow files use JSON-compatible YAML, allowing structural checks with the
standard library as well as actionlint. No additional YAML dependency is needed.

`validate-publication.yml` runs relevant PRs and pushes to main. It has only
`contents: read`, installs hash-pinned wheels, runs all tests, builds the six-file
local candidate and verifies it. It has no production environments, credentials,
release creation or deployment. It does not use pull_request_target.

`publish-framework.yml` has only workflow_dispatch. Its preparation job checks the
authoritative repository, trusted main ref/workflow identity, exact builder checkout,
source SHA availability/ancestry, checkpoint digest format and mock target. Inputs
are passed through environment variables to Python, never interpolated into shell
code. It runs tests and produces clearly labelled synthetic lifecycle evidence for
review. The requested real source is validated but is not published or used as the
synthetic source; the supplied checkpoint digest is format-checked, not accepted as
a discovered production checkpoint. No operational production preparation is claimed.

The intended production sequence is explicit in the disabled jobs:
production_prepare → approve → archive → deploy → verify_live → record_outcome.
Each has a literal `false &&` condition and an always-rejecting production CLI step.
Approval/archive/deployment reference separate environments. Only the disabled
archive job requests `contents: write`; deploy has read permission and no Cloudflare
secret reference. All other jobs are read-only. Workflow concurrency serializes
promotions with cancel-in-progress false; the checkpoint compare-and-set contract
remains necessary for ordering and stale-run rejection.

The currently verified action pins are checkout 7.0.1
`3d3c42e5aac5ba805825da76410c181273ba90b1`, setup-python 7.1.0
`6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`, and upload-artifact 7.0.2
`cf430e030ddbb5b0abf93d22962f4752f3646cd9`. They were checked against official
upstream release tags. Hosted-runner runtime compatibility still needs an actual
Actions run. Python is pinned to 3.12.0; renderer wheel versions/hashes are unchanged.

## Future human configuration and WP1-C

These are instructions for a later authorized phase, not actions performed here:

1. Review and approve the implementation, then separately authorize committing and
   pushing it to trusted main. Record that actual builder SHA. Protect main and
   review changes to workflows, policy and release code before privileged use.
2. Confirm account-plan support for required reviewers. In Settings → Environments,
   create `framework-publication-approval`, `framework-publication-archive` and
   `framework-publication-deploy` before enabling their jobs. Configure authorized
   reviewers, prevent self-review as appropriate, disallow administrator bypass where
   supported, and allow only the main branch. Do not rely on an auto-created,
   unprotected environment. [GitHub environment controls](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments).
3. In repository Settings → General → Releases, enable release immutability for new
   releases. Independently verify the configuration and a synthetic/test immutable
   release in an appropriately authorized test context before trusting it.
4. Approve an exact source SHA and the unchanged six-document inventory. Select the
   real Cloudflare retrieval target and approve a separately trusted genesis record
   establishing empty production history. Configure independent checkpoint storage,
   backup ownership, pending-state recovery and read/write access before genesis.
5. Implement/review the GitHub adapter: create a draft with all four approved assets,
   verify tag→source SHA and assets, finalize under actual immutable-release protection,
   verify release/asset attestations and retain the independent checkpoint evidence.
   Never deploy before archive verification; never replace a historical release.
6. Wire read-only production preparation to the selected source and actual checkpoint.
   Carry the exact candidate archive, digest and run identity across jobs. Consume
   same-run artifact identity, verify its own ZIP digest after download, and recheck
   the current checkpoint immediately before promotion. Transport-artifact digests
   and publication-ZIP digests are different and must not be conflated.
7. Integrate actual protected-environment authorization and capture the authorized
   review event/run identity. A JSON assertion alone must never pass the real gate.
   Bind the review summary to the exact candidate and apply the expiry/retry policy.
8. Implement the Cloudflare adapter in the later authorized WP1-C phase. Grant its
   narrowly scoped credentials only to the deploy environment; keep the GitHub writer
   role separate. Deploy the approved archive's extracted artifacts without rebuilding,
   rendering or installing dependencies from the source commit. Do not configure or
   contact the existing test Worker as part of this assignment.
9. Implement durable live/outcome records and checkpoint compare-and-set, reconcile
   failed/uncertain deployments, and prove that subsequent runs remain blocked until
   reconciliation. Enable production only after removing BOTH disabled workflow
   conditions and hard CLI rejection through explicit reviewed code changes. Setting
   a repository variable or adding credentials does not enable this implementation.
10. Execute authorized GitHub Actions and live integration checks. Record actual
    reviewer enforcement, token scopes, artifact transfer, immutable/attestation
    behaviour, runner compatibility and cache/retrieval observations. None has been
    established by these local tests.

## Deployment-verification interface

A future deploy adapter accepts verified archived bytes and returns a deployment id.
A fetch adapter accepts each expected package-relative URL and returns HTTP status,
response bytes and headers. `verify_live` requires the exact manifest/latest/history
and every expected artifact, including all historical URLs and root index. It records
status, observed byte hash, Cache-Control, Age, ETag, Last-Modified, CF-Cache-Status,
Date and Content-Type, plus deployment id and explicit observation time. A mismatch,
missing URL or retrieval failure makes verification fail and leaves promotion pending.
Tests use synthetic HTTPResponse objects; no network endpoint is contacted.

WP1-C must specify trusted base URL/redirect policy, byte-preserving retrieval,
timeouts and bounded reconciliation, cache policy for mutable manifest/index versus
immutable revision paths, actual deployment identity and global observation limits.
A single successful sample does not prove propagation to every edge. Cloudflare
separates Worker versions from active deployments; default deploy both creates and
activates a version. [Cloudflare deployment model](https://developers.cloudflare.com/workers/configuration/versions-and-deployments/).
Its configuration and live response behaviour have not been verified in this account.

## Evidence, report and limits

Full regression/acceptance command:
`C:\github\wp1-a2-environment-20261202\Scripts\python.exe -B -m unittest discover -s tests -v`.
Result: 63 passed, no final failures or skips, 170.341 seconds reported by unittest
(171.554 seconds including process startup). B01–B24 cover genesis/history/identity,
archive integrity/paths, approval binding, target/ref safety, failed archival/deployment,
exact-byte retry, live byte mismatches, ordering and complete simulated publication.
After the full run, archived evidence verification was tightened to require exact
JSON asset bytes, including whitespace. Targeted B15 (tampered evidence rejection)
and B24 (successful cumulative lifecycle) both passed after that change; their log
is `post-review-checks.txt`. Extra tests cover expiry/missing gate, immutable protection/invalid transitions and
uncertain-live recovery. The initial focused run had 26 passes and one ZIP-fixture
failure; the Windows filename normalization case was corrected and the original-name
check added before the successful full run.

Actionlint 1.7.12 passed both final workflows with `-shellcheck=` (ShellCheck was not
run). Its downloaded official binary ZIP was checked against upstream SHA-256
checksums. Static tests also inspect triggers, permissions, action SHA pins, disabled
production jobs and absence of direct shell input interpolation. No remote Actions
run was started, so platform behaviour and actual environment enforcement remain
unverified. Dependency/runtime/zlib versions are recorded with the local evidence.

Local evidence lives at `C:\github\wp1-b-review-20261202`; the independent source/review
archive is `C:\github\wp1-b-review-20261202.zip`. The archive contains all relevant
untracked implementation/workflow files, tests, dependencies, this report and
representative synthetic evidence, with file inventory and CONTENTS.sha256. It has
no Git metadata, unrelated workspace, credentials, private records or virtualenv.
The archive checksum is supplied in the handoff and adjacent .sha256 file. A fresh
schema 2 build also retained all 13 file hashes from the accepted WP1-A.2 package.

The later user instruction authorizes storing the report and results in the specified
Drive folder. A results-only bundle and report may therefore be uploaded there;
the source/review ZIP and generated publication ZIPs remain local. No existing Drive
files or sharing settings are changed. This bounded evidence-storage instruction
does not authorize GitHub publication or Cloudflare deployment.

Implementation choices made within delegated scope: schema 3 per-release builder
identity, a 24-hour candidate approval window, source ancestry in authoritative main,
explicitly separate synthetic mode, bounded ZIP sizes, conservative pending-state
reservation after archive uncertainty, and JSON-compatible YAML for workflow files.
Real deployment approval/retry policy and the checkpoint backend require human review
before activation. No production security or durable-storage claim rests on mocks.

All changes are unstaged/uncommitted. No framework-repository commits, pushes, merges,
PRs, releases, remote tags, repository settings, environment configuration, credential
operations, infrastructure changes or deployments occurred. Synthetic fixture commits
were confined to temporary local repositories. Prior candidate packages and human
workspace bytes were preserved. Remote reads were limited to official documentation,
action release metadata/pins, the verified lint-tool download and the requested Drive
folder; authorized report/result uploads are separately recorded in the handoff.
