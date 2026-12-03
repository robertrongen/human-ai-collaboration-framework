"""Latest-only jobs and fixture validation, with unconditional production CLI stops."""
import argparse
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

from publication_archive import archive_files, extract_archive, make_archive
from publication_common import CURRENT_DOCUMENTS, CURRENT_REPOSITORY, Invalid, digest, encode, read_json, require
from publication_cloudflare import (make_cloudflare_plan, execute_offline, OfflineCloudflare,
                                    plan_target, request_plan, verify_current)
from publication_latest import (CONTROL_FLAGS, WORKFLOW, PolicyProposal, binding_digest, main_ref_request,
    observe_offline_approval, prepare_binding, production_gate, resolve_main, validate_promotion)
from publication_snapshot import build_snapshot


def publish_offline(archive, manifest, plan, binding, approval, policy, now, read_ref, provider):
    """Single offline promotion boundary; join target/configuration before any side effect."""
    require(plan.archive == archive and plan_target(plan) == binding["run"]["target"] and
            plan.configuration_sha256 == binding["provider_config_sha256"],
            "Delivery target, bytes or configuration differs from the approved binding")
    validate_promotion(archive, manifest, binding, approval, policy, now, read_ref)
    return execute_offline(plan, provider, retries=0)


def _fixture(root):
    """Synthetic Git history only; framework repository refs/configuration are never written."""
    root.mkdir()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE).decode().strip()
    git("init", "-q")
    for key, value in (("user.name", "Latest Offline Fixture"), ("user.email", "fixture@example.invalid"),
                       ("core.autocrlf", "false"), ("remote.origin.url",
                        "https://github.com/" + CURRENT_REPOSITORY + ".git")):
        git("config", key, value)
    for document in CURRENT_DOCUMENTS:
        path = root / document
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Synthetic license.\n" if document == "LICENSE" else "# Fixture\n\nVersion one.\n",
                        encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=Latest Offline Fixture", "commit", "-qm", "Synthetic first snapshot")
    first = git("rev-parse", "HEAD")
    (root / "README.md").write_text("# Fixture\n\nVersion two, replacing the current publication.\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "Synthetic second snapshot")
    second = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", first)
    return git, first, second


def simulate(output):
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),
            "Latest evidence output already exists")
    require(output.parent.is_dir() and all(not p.is_symlink() and not p.is_junction() for p in output.parents),
            "Unsafe latest evidence ancestor")
    output.mkdir()
    provider = OfflineCloudflare()
    policy = PolicyProposal(3600, 2, 300)  # Test proposals, not adopted production settings.
    config = {"schema_version": 1, "enabled": False, "mode": "offline",
              "target": {"account_id": "0"*32, "worker_name": "latest-fixture"},
              "base_url": "https://latest-fixture.example.invalid", "compatibility_date": "2026-12-03",
              "toolchain_id": "offline-api-fixture-v1"}
    workflow = (Path(__file__).resolve().parents[1] / WORKFLOW).read_bytes()
    results, main_reads = [], []
    with tempfile.TemporaryDirectory(prefix="latest-main-acceptance-") as tmp:
        git, first, second = _fixture(Path(tmp) / "repo")
        repo = Path(tmp) / "repo"
        def read_ref(request):
            require(request == main_ref_request(), "Unexpected reference lookup")
            main_reads.append(copy.deepcopy(request))
            return {"ref": "refs/heads/main", "url": "https://api.github.com/repos/" + CURRENT_REPOSITORY +
                    "/git/refs/heads/main", "object": {"type": "commit",
                        "sha": git("rev-parse", "refs/remotes/origin/main")}}
        def prepare(number):
            source = resolve_main(read_ref)
            package = output / f"candidate-{number}"
            manifest = build_snapshot(repo, source, second, package)
            archive = make_archive(package)
            plan = make_cloudflare_plan(archive, digest(archive),
                digest(archive_files(archive)["revision.json"]), config)
            run = {"repository": CURRENT_REPOSITORY, "ref": "refs/heads/main", "event": "workflow_dispatch",
                "workflow_path": WORKFLOW, "workflow_commit": second, "workflow_sha256": digest(workflow),
                "run_id": number, "run_attempt": 1, "artifact_id": number, "trigger_actor": "synthetic-operator",
                "target": "cloudflare://" + config["target"]["account_id"] + "/" + config["target"]["worker_name"]}
            binding = prepare_binding(archive, manifest, plan.configuration_sha256, run)
            return manifest, archive, plan, binding
        def approve(binding):
            controls = {key: True for key in CONTROL_FLAGS}
            controls.update(observation="OFFLINE-FIXTURE", environment="synthetic-protected-environment",
                prevent_self_review=True, reviewers=["synthetic-reviewer"],
                workflow_commit=second, workflow_sha256=digest(workflow))
            review = {"observation": "OFFLINE-FIXTURE", "state": "approved", "bypassed": False,
                "environment": controls["environment"], "repository": CURRENT_REPOSITORY,
                "run_id": binding["run"]["run_id"], "run_attempt": 1, "reviewer": "synthetic-reviewer",
                "binding_sha256": binding_digest(binding), "reviewed_at": "2000-01-01T00:01:00Z"}
            return observe_offline_approval(binding, review, controls, policy, "2000-01-01T00:01:00Z")
        first_candidate = prepare(1)
        manifest, archive, plan, binding = first_candidate
        approval = approve(binding)
        before = archive
        result = publish_offline(archive, manifest, plan, binding, approval, policy,
                                 "2000-01-01T00:02:00Z", read_ref, provider)
        require(result["ok"] and archive == before, "First fixture delivery failed or rebuilt bytes")
        results.append(result)
        git("update-ref", "refs/remotes/origin/main", second)
        calls = len(provider.calls)
        try:
            publish_offline(archive, manifest, plan, binding, approval, policy,
                            "2000-01-01T00:03:00Z", read_ref, provider)
        except Invalid:
            stale_rejected = True
        else:
            raise Invalid("An old approval unexpectedly passed after main advanced")
        require(len(provider.calls) == calls, "Stale candidate reached the provider")
        manifest, archive, plan, binding = prepare(2)  # No previous package argument or checkpoint.
        approval = approve(binding)
        require(manifest["source_commit"] == second and "history" not in manifest and "releases" not in manifest,
                "Current snapshot unexpectedly carries historical metadata")
        provider.fail_once["/deployments"] = "timeout-after"
        result = publish_offline(archive, manifest, plan, binding, approval, policy,
                                 "2000-01-01T00:02:00Z", read_ref, provider)
        require(result["ok"], "Lost deployment response was not reconciled")
        results.append(result)
        require(verify_current(plan, provider.fetch)["ok"], "Current public fixture bytes failed")
        require(provider.fetch("README.md").body == archive_files(archive)["README.md"],
                "Current path did not replace previous content")
        (output / "approved-current.zip").write_bytes(archive)
        (output / "candidate-binding.json").write_bytes(encode(binding))
        (output / "provider-plan.json").write_bytes(encode({"target": binding["run"]["target"],
            "archive_sha256": plan.archive_sha256, "configuration_sha256": plan.configuration_sha256,
            "upload_manifest": request_plan(plan)["upload_manifest"]}))
    report = {"mode": "OFFLINE-FIXTURE-NOT-PUBLICATION", "production_publication_performed": False,
              "human_authorization_verified": False, "provider_account_accessed": False,
              "automatic_main_requests": main_reads, "stale_main_rejected_before_provider": stale_rejected,
              "latest_replaces_current": True, "previous_archive_required": False,
              "checkpoint_or_release_required": False, "payload_files": len(archive_files(archive)),
              "results": results, "current_source_commit": manifest["source_commit"]}
    (output / "acceptance.json").write_bytes(encode(report))
    return report


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _outputs(values, destination):
    if destination:
        require(all(isinstance(v, (str, int)) and not any(c in str(v) for c in "\r\n")
                    for v in values.values()), "Unsafe job output")
        with Path(destination).open("a", encoding="utf-8") as stream:
            for key, value in values.items():
                stream.write(f"{key}={value}\n")


def _context(environ, target=None, artifact_id=None):
    context = {"repository": environ["GITHUB_REPOSITORY"], "ref": environ["GITHUB_REF"],
        "event": environ["GITHUB_EVENT_NAME"], "workflow_path": WORKFLOW,
        "workflow_commit": environ["GITHUB_SHA"],
        "workflow_sha256": digest((Path(__file__).resolve().parents[1] / WORKFLOW).read_bytes()),
        "run_id": int(environ["GITHUB_RUN_ID"]), "run_attempt": int(environ["GITHUB_RUN_ATTEMPT"]),
        "trigger_actor": environ["GITHUB_ACTOR"]}
    if target is not None:
        context["target"] = target
    if artifact_id is not None:
        context["artifact_id"] = int(artifact_id)
    return context


def _policy(policy):
    require(isinstance(policy, dict) and set(policy) == {"schema_version", "enabled", "provider", "approval", "retry"}
            and type(policy["schema_version"]) is int and policy["schema_version"] == 1 and policy["enabled"] is True and
            policy["provider"].get("enabled") is True and policy["provider"].get("mode") == "production",
            "Reviewed operational policy and provider must both be explicitly enabled")
    approval, retry = policy["approval"], policy["retry"]
    require(set(approval) == {"environment", "authorized_reviewers", "prevent_self_review", "approval_seconds"}
            and approval["environment"] == "framework-publication-approval" and
            isinstance(approval["authorized_reviewers"], list) and approval["authorized_reviewers"] and
            type(approval["prevent_self_review"]) is bool and type(approval["approval_seconds"]) is int and
            approval["approval_seconds"] > 0 and set(retry) == {"attempts", "seconds"} and
            all(type(retry[k]) is int and retry[k] > 0 for k in retry), "Operational review/retry policy is unconfigured")
    return policy


def _candidate(directory):
    root = Path(directory)
    require(root.is_dir() and not root.is_symlink() and not root.is_junction(), "Unsafe candidate directory")
    expected = {"candidate.zip", "revision.json", "preparation.json"}
    require({p.name for p in root.iterdir()} == expected and
            all(p.is_file() and not p.is_symlink() and not p.is_junction() for p in root.iterdir()),
            "Unexpected candidate staging inventory")
    archive = (root / "candidate.zip").read_bytes()
    manifest, preparation = read_json(root / "revision.json"), read_json(root / "preparation.json")
    require(archive_files(archive)["revision.json"] == (root / "revision.json").read_bytes() and
            preparation["archive_sha256"] == digest(archive) and
            preparation["manifest_sha256"] == digest((root / "revision.json").read_bytes()),
            "Candidate staging bytes changed")
    return archive, manifest, preparation


def _verify_source(repo, archive, manifest):
    verifier = runpy.run_path(str(Path(__file__).with_name("verify-latest.py")))["verify_snapshot"]
    with tempfile.TemporaryDirectory(prefix="latest-source-verify-") as temporary:
        package = extract_archive(archive, Path(temporary) / "snapshot")
        verifier(repo, package, manifest["source_commit"], manifest["builder_commit"])


def prepare_runtime(repo, output, policy, context, client, now):
    """Functional job body, reachable from production CLI only after its hard guard."""
    from publication_hosted import authenticated_main, fetch_source_commit, verify_hosted_context
    _policy(policy)
    workflow = (Path(repo) / WORKFLOW).read_bytes()
    verify_hosted_context(client, context, workflow)
    source = authenticated_main(client)
    fetch_source_commit(repo, source, client.token)
    output = Path(output)
    require(not output.exists(), "Candidate output already exists")
    output.mkdir()
    with tempfile.TemporaryDirectory(prefix="latest-prepare-job-") as temporary:
        snapshot = Path(temporary) / "snapshot"
        manifest = build_snapshot(repo, source, context["workflow_commit"], snapshot)
        archive = make_archive(snapshot)
    plan = make_cloudflare_plan(archive, digest(archive),
                               digest(archive_files(archive)["revision.json"]), policy["provider"])
    preparation = {"source_commit": source, "builder_commit": context["workflow_commit"],
        "archive_sha256": digest(archive), "manifest_sha256": digest(archive_files(archive)["revision.json"]),
        "configuration_sha256": plan.configuration_sha256, "prepared_at": now,
        "run_id": context["run_id"], "run_attempt": context["run_attempt"],
        "artifact_name": f'latest-candidate-{context["run_id"]}-{context["run_attempt"]}'}
    (output / "candidate.zip").write_bytes(archive)
    (output / "revision.json").write_bytes(archive_files(archive)["revision.json"])
    (output / "preparation.json").write_bytes(encode(preparation))
    return preparation


def finalize_runtime(repo, directory, policy, context, artifact_id, client, now, expected_transport_sha256=None):
    """Bind the immutable upload ID before the protected human gate becomes ready."""
    from publication_hosted import (authenticated_main, fetch_source_commit,
                                    verify_candidate_artifact, verify_hosted_context)
    _policy(policy)
    verify_hosted_context(client, context, (Path(repo) / WORKFLOW).read_bytes())
    archive, manifest, preparation = _candidate(directory)
    source = authenticated_main(client)
    require(source == manifest["source_commit"], "Main advanced: a new package and approval are required")
    fetch_source_commit(repo, source, client.token)
    _verify_source(repo, archive, manifest)
    plan = make_cloudflare_plan(archive, preparation["archive_sha256"], preparation["manifest_sha256"], policy["provider"])
    require(plan.configuration_sha256 == preparation["configuration_sha256"], "Provider configuration changed after preparation")
    run = {**context, "artifact_id": int(artifact_id), "target": plan_target(plan)}
    binding = prepare_binding(archive, manifest, plan.configuration_sha256, run)
    artifact = verify_candidate_artifact(client, run, int(artifact_id), archive,
        archive_files(archive)["revision.json"], preparation["archive_sha256"], preparation["manifest_sha256"])
    if expected_transport_sha256 is not None:
        require(artifact["transport_sha256"] == expected_transport_sha256,
                "Artifact transport digest differs from the trusted upload output")
    return {"binding": binding, "binding_sha256": binding_digest(binding), "artifact": artifact,
            "prepared_at": preparation["prepared_at"], "finalized_at": now}


def publish_runtime(repo, directory, policy, context, artifact_id, expected, client, provider_factory, now):
    from publication_hosted import authenticated_main, observe_native_approval
    from publication_cloudflare import execute_cloudflare
    from publication_observation import make_observation
    archive, manifest, preparation = _candidate(directory)
    require(digest(archive) == expected["archive_sha256"] and
            digest(archive_files(archive)["revision.json"]) == expected["manifest_sha256"],
            "Transferred candidate differs from trusted prepare outputs")
    finalized = finalize_runtime(repo, directory, policy, context, artifact_id, client, now,
                                 expected.get("transport_sha256"))
    binding = finalized["binding"]
    require(all(binding[k] == expected[k] for k in
                ("archive_sha256", "manifest_sha256", "provider_config_sha256")) and
            finalized["binding_sha256"] == expected["binding_sha256"], "Same-run candidate outputs were substituted")
    archive, manifest, preparation = _candidate(directory)
    approval = observe_native_approval(client, binding, policy["approval"], binding["run"], now)
    source = authenticated_main(client)
    require(source == binding["source_commit"], "Main advanced: a new package and approval are required")
    plan = make_cloudflare_plan(archive, binding["archive_sha256"], binding["manifest_sha256"], policy["provider"])
    provider = provider_factory(plan)
    # Recheck after verification and immediately before the first provider effect.
    approval = observe_native_approval(client, binding, policy["approval"], binding["run"], utc_now())
    require(authenticated_main(client) == binding["source_commit"], "Main advanced before promotion")
    def before_deploy():
        require(authenticated_main(client) == binding["source_commit"], "Main advanced before deployment activation")
    result = execute_cloudflare(plan, provider, retries=policy["retry"]["attempts"] - 1,
                               retry_seconds=policy["retry"]["seconds"], deadline=approval["deadline"],
                               before_deploy=before_deploy)
    verification = result.get("verification", {"ok": False, "errors": ["Provider outcome is unverified"]})
    receipt = make_observation(binding, approval, result, verification, utc_now())
    return receipt


def fixture_transfer_check(directory, expected_archive_sha256, expected_manifest_sha256,
                           metadata, run_id, run_attempt):
    root = Path(directory)
    archive = (root / "approved-current.zip").read_bytes()
    manifest = archive_files(archive)["revision.json"]
    require(digest(archive) == expected_archive_sha256 and digest(manifest) == expected_manifest_sha256,
            "Fixture candidate ZIP/manifest transfer digest mismatch")
    require(metadata.get("expired") is False and metadata.get("name") == f"latest-fixture-{run_id}-{run_attempt}" and
            metadata.get("workflow_run", {}).get("id") == run_id, "Fixture artifact run/attempt identity mismatch")
    return {"mode": "HOSTED-FIXTURE-TRANSFER-NOT-PUBLICATION", "ok": True,
            "archive_sha256": digest(archive), "manifest_sha256": digest(manifest),
            "artifact_transport_digest": metadata.get("digest"), "artifact_id": metadata["id"]}


def fixture_job(phase, directory, client, context, artifact_id=None, expected=None):
    """Authorized hosted tests: synthetic content and read-only GitHub observations only."""
    from publication_hosted import authenticated_main
    root = Path(directory)
    if phase == "prepare":
        simulate(root)
        main = authenticated_main(client)
        (root / "authenticated-main-read.json").write_bytes(encode({"repository": CURRENT_REPOSITORY,
            "source_commit": main, "observed_at": utc_now(), "purpose": "READ-ONLY-FEASIBILITY-NOT-CANDIDATE-SOURCE"}))
        archive = (root / "approved-current.zip").read_bytes()
        return {"archive_sha256": digest(archive), "manifest_sha256": digest(archive_files(archive)["revision.json"]),
                "artifact_name": f'latest-fixture-{context["run_id"]}-{context["run_attempt"]}'}
    require(type(artifact_id) is int and artifact_id > 0, "Exact uploaded artifact ID required")
    metadata = client.get(f"/repos/{CURRENT_REPOSITORY}/actions/artifacts/{artifact_id}")
    require(metadata.get("id") == artifact_id, "Artifact ID substitution")
    observed_run = client.get(f'/repos/{CURRENT_REPOSITORY}/actions/runs/{context["run_id"]}/attempts/{context["run_attempt"]}')
    require(observed_run.get("id") == context["run_id"] and observed_run.get("run_attempt") == context["run_attempt"] and
            observed_run.get("repository", {}).get("full_name") == CURRENT_REPOSITORY and
            metadata.get("workflow_run", {}).get("head_sha") == observed_run.get("head_sha"),
            "Artifact belongs to another authenticated workflow attempt/source")
    receipt = fixture_transfer_check(root, expected["archive_sha256"], expected["manifest_sha256"], metadata,
                                     context["run_id"], context["run_attempt"])
    require(isinstance(expected.get("transport_sha256"), str) and
            metadata.get("digest") == "sha256:" + expected["transport_sha256"],
            "Fixture artifact transport digest differs from upload output")
    if phase == "consume":
        checks = []
        for mutation in ("archive", "manifest", "attempt"):
            try:
                fixture_transfer_check(root,
                    "0" * 64 if mutation == "archive" else expected["archive_sha256"],
                    "0" * 64 if mutation == "manifest" else expected["manifest_sha256"], metadata,
                    context["run_id"], context["run_attempt"] + (mutation == "attempt"))
            except Invalid:
                checks.append(mutation)
        require(len(checks) == 3, "Hosted fixture transfer negative control unexpectedly passed")
        receipt["rejected_negative_controls"] = checks
    return receipt


def _summary(finalized, destination):
    if not destination:
        return
    b = finalized["binding"]
    summary = ("## Exact latest-main candidate awaiting human approval\n\n"
        f"Source commit: `{b['source_commit']}`\n\nBuilder commit: `{b['builder_commit']}`\n\n"
        f"Candidate ZIP SHA-256: `{b['archive_sha256']}`\n\nManifest SHA-256: `{b['manifest_sha256']}`\n\n"
        f"Provider configuration SHA-256: `{b['provider_config_sha256']}`\n\n"
        f"Approval binding SHA-256: `{finalized['binding_sha256']}`\n\n"
        f"Artifact ID: `{b['run']['artifact_id']}`; run: `{b['run']['run_id']}`; attempt: `{b['run']['run_attempt']}`\n\n"
        f"Target: `{b['run']['target']}`\n\n"
        "Scope: README.md, LICENSE and the four framework documents. No GitHub release or history store.\n\n"
        "Approval authorizes these exact bytes and target; a later main commit requires a new candidate and approval.\n")
    with Path(destination).open("a", encoding="utf-8") as stream:
        stream.write(summary)


def _dispatch_runtime(args):
    """No CLI route reaches this function while production_gate rejects."""
    from publication_hosted import GitHubClient
    client = GitHubClient(os.environ.get("GITHUB_TOKEN", ""))
    policy = read_json(args.policy)
    context = _context(os.environ)
    require(args.directory is not None, "Candidate staging directory required")
    if args.phase == "prepare":
        result = prepare_runtime(args.repo, args.directory, policy, context, client, utc_now())
        _outputs(result, os.environ.get("GITHUB_OUTPUT"))
        return
    require(args.artifact_id is not None, "Same-run uploaded artifact ID required")
    if args.phase == "finalize":
        require(args.transport_sha256, "Trusted artifact transport digest required")
        result = finalize_runtime(args.repo, args.directory, policy, context, args.artifact_id, client, utc_now(),
                                   args.transport_sha256)
        _outputs({"binding_sha256": result["binding_sha256"]}, os.environ.get("GITHUB_OUTPUT"))
        _summary(result, os.environ.get("GITHUB_STEP_SUMMARY"))
        return
    require(args.receipt is not None, "Separate outcome receipt path required")
    if args.phase == "publish":
        from publication_cloudflare_http import CloudflareHTTP
        expected = {"archive_sha256": args.archive_sha256, "manifest_sha256": args.manifest_sha256,
                    "provider_config_sha256": args.configuration_sha256, "binding_sha256": args.binding_sha256,
                    "transport_sha256": args.transport_sha256}
        require(args.transport_sha256, "Trusted artifact transport digest required")
        result = publish_runtime(args.repo, args.directory, policy, context, args.artifact_id, expected,
            client, lambda plan: CloudflareHTTP(plan, os.environ.get("CLOUDFLARE_API_TOKEN", "")), utc_now())
        Path(args.receipt).write_bytes(encode(result))
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as stream:
                stream.write("\n## Delivery observation\n\n```json\n" + encode(result).decode() + "```\n")
        require(result["verification"]["content_verified"], "Provider delivery or fresh retrieval verification failed; receipt retained")
        return
    from publication_cloudflare_http import public_current_fetcher
    _policy(policy)
    archive, manifest, preparation = _candidate(args.directory)
    plan = make_cloudflare_plan(archive, preparation["archive_sha256"], preparation["manifest_sha256"], policy["provider"])
    receipt = read_json(args.receipt)
    require(receipt.get("archive_sha256") == digest(archive), "Outcome receipt differs from candidate")
    result = verify_current(plan, public_current_fetcher(policy["provider"]["base_url"]))
    require(result["ok"], "Independent public retrieval verification failed")
    Path(str(args.receipt) + ".reverified.json").write_bytes(encode({"observed_at": utc_now(), "verification": result}))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("simulate")
    demo.add_argument("--output", type=Path, required=True)
    production = sub.add_parser("production")
    production.add_argument("--phase", choices=("prepare", "finalize", "publish", "verify"), required=True)
    production.add_argument("--repo", type=Path, default=Path("."))
    production.add_argument("--directory", type=Path)
    production.add_argument("--policy", type=Path, default=Path("publication/latest-policy.example.json"))
    production.add_argument("--artifact-id", type=int)
    production.add_argument("--binding-sha256")
    production.add_argument("--archive-sha256")
    production.add_argument("--manifest-sha256")
    production.add_argument("--configuration-sha256")
    production.add_argument("--transport-sha256")
    production.add_argument("--receipt", type=Path)
    fixture = sub.add_parser("hosted-fixture")
    fixture.add_argument("--phase", choices=("prepare", "finalize", "consume"), required=True)
    fixture.add_argument("--directory", type=Path, required=True)
    fixture.add_argument("--artifact-id", type=int)
    fixture.add_argument("--archive-sha256")
    fixture.add_argument("--manifest-sha256")
    fixture.add_argument("--transport-sha256")
    fixture.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "production":
            production_gate()
            _dispatch_runtime(args)
        elif args.command == "hosted-fixture":
            from publication_hosted import GitHubClient
            result = fixture_job(args.phase, args.directory,
                GitHubClient(os.environ.get("GITHUB_TOKEN", "")), _context(os.environ), args.artifact_id,
                {"archive_sha256": args.archive_sha256, "manifest_sha256": args.manifest_sha256,
                 "transport_sha256": args.transport_sha256})
            if args.phase == "prepare":
                _outputs(result, os.environ.get("GITHUB_OUTPUT"))
            if args.receipt:
                args.receipt.write_bytes(encode(result))
        else:
            simulate(args.output)
            print("OFFLINE ONLY: current snapshot, exact approval, stale-main rejection and deployment reconciliation passed.")
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f"Latest publication rejected: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
