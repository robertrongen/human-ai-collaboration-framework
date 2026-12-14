# Publish current framework documentation

The canonical repository owner authorizes publication by manually dispatching
`publish-latest.yml` on reviewed `main`, or by explicitly permitting the
implementation agent to dispatch it under [AGENTS.md](../AGENTS.md).
Only the first attempt can publish. The
single job builds from the dispatch SHA, verifies the snapshot, and
checks that the SHA is still current immediately before deploying that directory
with pinned Wrangler. The read-only CI workflow runs tests and a Wrangler dry
run without deployment credentials. The earlier approval, transfer and provider
implementation remains in Git history.

The snapshot contains README, LICENSE, the project configuration, the five
framework documents, their seven styled HTML derivatives, a shared stylesheet,
the README's two allowlisted PNG illustrations, index.html and revision.json.
The images and stylesheet load from the publication origin and are checked against exact Git
source bytes. The manifest and HTML identify the canonical source and its full
SHA. Each rendered page has its own title, description and canonical URL. The
workflow adds the checked-in `sitemap.xml` listing those URLs after verifying
the snapshot.
After deployment, the job checks the root redirect to `/index.html`, every
public file, MIME/cache/security headers and missing paths. It
tries at most three read-only verification passes. A failed or timed-out
deployment command or an unverified response fails the run and requires owner
inspection before another dispatch. A successful content check alone does not
resolve an uncertain deployment command. The run summary records the source,
available Worker version ID and verification outcome. The owner's dispatch, or
the owner's explicit permission for an agent dispatch, is the approval event.
No separate review time or inferred publication time is recorded.

## Owner configuration after separate activation approval

1. Independently verify the effective GitHub controls before enabling execution.
   Protect `main` and require reviewed changes to the publication workflow,
   scripts, dependencies and target configuration. Verify who can modify or
   bypass those controls. Configure a GitHub environment named
   `framework-publication` restricted to the selected branch `main` (no tags).
   No required deployment reviewer is needed. The job checks the canonical
   repository and owner account ID `37987463`; reverify the controls after changes.
2. Select the Cloudflare account with an enabled Workers subdomain, and reserve
   the dedicated Worker name `hacf-framework-publication`. In that GitHub
   environment set variables `CLOUDFLARE_ACCOUNT_ID` and
   `CLOUDFLARE_WORKERS_SUBDOMAIN` (the subdomain label only). Set the environment
   secret `CLOUDFLARE_API_TOKEN` to an API token restricted to that account
   with Workers Scripts edit permission. The deployment is verified at
   `https://hacf-framework-publication.<subdomain>.workers.dev`.
3. After the owner authorizes activation and the controls have been verified,
   the owner merges the activation change and dispatches the workflow on a
   reviewed `main` commit.

[GitHub environments](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
and [Cloudflare CI credentials](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/)
describe the native settings.
