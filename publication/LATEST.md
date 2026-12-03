# Latest approved main publication

This is the current implementation direction. Historical publication continuity,
research-specific revisions, OneDrive and alternative retrieval are outside its
scope. Prior implementation and evidence remain preserved as research; the new
runtime does not consume their release registries, checkpoints or archives.

Governing framework pin:
`a2fd7a7d9d8b1d634f625083be0813b3d5972c8e`.
Accepted repository main remains
`424fe38d5387b9f77f28e089c909fd0ebbea2a03`.
This integration is unmerged and **production remains disabled**.

## Current snapshot contract

The trusted caller resolves the authoritative GitHub main reference automatically.
There is no source-SHA dispatch input. Source bytes come from the resolved commit's
Git objects, never unpublished checkout content. The approved scope remains README,
LICENSE and the four framework documents. The flat snapshot contains these six
originals, five HTML derivatives, index.html and revision.json: thirteen files.
The source and builder SHA, renderer and exact artifact checksums are recorded
in a current manifest. There is no release list, historical URL layout, predecessor,
genesis decision or cumulative package input.

`publication_snapshot.build_snapshot` reuses the established renderer and exact
Git reads. `verify-latest.py` independently checks expected source/builder,
inventory, hashes, source bytes, safe HTML and local link destinations. It uses
the standard library and the existing independent HTML checker; it never
imports the renderer or builder. A configured local remote URL alone does not
authenticate GitHub or prove that main was freshly queried.

## One exact approval and one target

`publication_latest.resolve_main(read_ref)` validates the fixed canonical GitHub
main-ref response. `publication_hosted.authenticated_main` supplies it through
`publication_http.SafeHTTP`: fixed API hosts only, no proxy or redirects, bounded
bodies, duplicate-key rejection and redacted errors. `fetch_source_commit` then
fetches only that exact commit with an ephemeral credential header. Candidate approval
binds the snapshot/manifest digests, exact source and builder, six-file scope,
target and provider configuration, workflow commit/bytes, run, attempt and artifact
identity. A freshly changed main invalidates the pending candidate before
promotion; new bytes need a new candidate and approval.

Synthetic approvals are labelled `OFFLINE-FIXTURE-NOT-HUMAN-AUTHORIZATION`.
Production approval always rejects. For a later authorized run,
`verify_hosted_context` requires a first-attempt main dispatch with exact
workflow bytes, read-only permissions, SHA-pinned actions and protected main.
`verify_candidate_artifact` binds the same-run artifact name, ID, expiry,
transport digest and inner ZIP/manifest digests. `observe_native_approval`
reads the GitHub environment and run review history. It requires main-only
deployment, no admin bypass and exactly one required-reviewer rule matching
policy. It also requires the self-review rule, job ordering, an unexpired
deadline from prepare completion and one approval by an authorized human.
Main is re-read after approval and immediately before deployment activation.
These checks are tested against recorded API shapes only. The real environment,
reviewers and policy values are not configured.
Privileged workflow, policy, verification code and dependencies must be protected
too. GitHub needs read access only; no App, release writer or checkpoint identity
is needed. Proposed expiry/retry values remain explicit fixture policy,
not adopted production settings.

## Cloudflare adapter and integrity

`publication_cloudflare` models concrete asset-upload-session, asset upload,
version creation and 100% current-version deployment requests. Configuration,
asset routing and the exact headers module are digest-bound before approval.
The integration joins the candidate target and configuration to this plan
before any provider effect. It never rebuilds an approved candidate.

`simulate` uses an in-memory fixture transport. `publication_cloudflare_http`
is the wire adapter for a later authorized run. It sends the bearer token only
to the fixed account and Worker API paths and validates each response shape. It
deploys only the acknowledged version at 100%. Server errors are treated as
unknown outcomes that require reconciliation. Its public reader makes
uncredentialed HTTPS GETs to one configured origin. Asset-cache keys are provider protocol identifiers, distinct from
integrity SHA-256. The provider may retain versions internally; this service does
not preserve or serve historical publications as a product requirement.

Delivery verification checks every current byte, MIME/cache/security headers,
metadata non-disclosure and missing-path 404s; it refetches the manifest and
checks the current deployment after probes to detect rollout drift. Deployment
propagation is not an instantaneous global transaction. Failures are retained as
observations, not reported as success.

Known rejected transient requests can be retried under explicit bounded policy.
Unknown version/deployment responses require inspecting provider state before
further mutation. An ambiguous result stops. No custom checkpoint chain, separate
control repository, historical archive or historical backup is required.
If an approved artifact is unavailable, create a fresh candidate and approval.

Official provider references:

- [Direct asset uploads](https://developers.cloudflare.com/workers/static-assets/direct-upload/)
- [Worker versions and headers modules](https://developers.cloudflare.com/api/typescript/resources/workers/)
- [Deployment API](https://developers.cloudflare.com/api/resources/workers/subresources/scripts/subresources/deployments/methods/create/)

The adapter is tested against recorded API shapes only. Real account, API
compatibility, upload authorization, protected review provenance and edge
behaviour remain unverified.

## Publication time and outcome receipt

Each delivered snapshot identifies the source repository and full commit SHA in
`revision.json` and in each HTML page. The approved package is never changed
after approval, so the publication time cannot be added to it.
`publication_observation.make_observation` writes a separate receipt instead.
It carries the source, builder, digests, target and run identity. It records the
approval mechanism and reviewer, and the deployment ID and `published_at`. It
also records the time of HTTP verification. `published_at` is accepted only from
the Cloudflare deployment `created_on` value. It is otherwise reported as
unavailable rather than replaced by a build, approval or verification time.
GitHub supplies no review timestamp, so `reviewed_at` is unavailable. The
receipt is retained as a separate workflow artifact. It does not change an
approved assignment or a project's framework pin.

A consumer-visible publication time is deferred for the initial service by
human decision. Delivered content keeps the machine-readable source repository,
full commit SHA and content digests, and is not modified to expose a timestamp.

## Run permitted checks

Reuse Python 3.12 and the existing hash-pinned renderer dependencies:

```powershell
& $pubPython -B -m unittest discover -s tests -v
& $pubPython -B scripts/latest-publication.py simulate --output C:\\path\\new-latest-evidence
```

The simulation makes temporary synthetic Git commits outside the framework
repository, automatically resolves a fixture main, builds and approves a current
candidate, replaces it with a fresh current snapshot, rejects an obsolete approval
before provider contact, and reconciles a lost deployment response. No previous
archive or checkpoint is consumed. Fixture builder SHAs are model identities,
not attestations of the uncommitted software running the test.

`publish-latest.yml` has read-only offline validation, and its preparation and
publication jobs are wired to the runtime. It has one human environment gate and
workflow serialization. Both operational jobs have literal false guards, and
all production CLI phases independently reject. The existing six disabled
production jobs and the disabled example policy are unchanged.

`validate-latest.yml` runs on pushes and pull requests with a read-only token.
It makes no provider contact. It runs the tests, builds a synthetic candidate,
and authenticates a read-only main query. It then uploads the candidate and
checks the real artifact metadata and transport digest. A second job downloads
the artifact by ID and verifies the exact bytes. It also rejects substituted
archive, manifest and run-attempt values.

## Remaining authorized-phase boundary

The integration connects authenticated main reads, same-run artifact transfer,
protected approval observation, provider transport and the publication receipt.
Only the read-only GitHub paths run hosted. Before real publication, a separately
authorized phase must configure the chosen target, credentials, reviewers and
policy values. It must also rehearse delivery and failure recovery on a named,
isolated target.
The current workflow deliberately cannot become operational by flipping a variable
or adding a token. Production activation and approval of the first exact candidate
remain separate human decisions.

Existing evidence, local records and approved project framework pins are not
deleted or rewritten. The central coordination plan is unchanged.
