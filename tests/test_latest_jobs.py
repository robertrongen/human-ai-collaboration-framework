"""Functional job controllers with injected GitHub/provider boundaries; no network."""
import copy
import json
from pathlib import Path
import runpy
import shutil
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import publication_cloudflare as cloudflare
import publication_hosted as hosted
from publication_archive import archive_files
from publication_common import CURRENT_REPOSITORY, Invalid, digest
from publication_latest import WORKFLOW, binding_digest

latest = runpy.run_path(str(SCRIPTS / "latest-publication.py"))


class LatestJobTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="latest-job-controllers-")
        cls.root = Path(cls.temp.name)
        cls.repo = cls.root / "repo"
        _, cls.source, cls.builder = latest["_fixture"](cls.repo)
        workflow = cls.repo / WORKFLOW
        workflow.parent.mkdir(parents=True, exist_ok=True)
        workflow.write_bytes((SCRIPTS.parent / WORKFLOW).read_bytes())
        cls.context = {"repository": CURRENT_REPOSITORY, "ref": "refs/heads/main", "event": "workflow_dispatch",
            "workflow_path": WORKFLOW, "workflow_commit": cls.builder, "workflow_sha256": digest(workflow.read_bytes()),
            "run_id": 321, "run_attempt": 1, "trigger_actor": "operator"}
        cls.policy = {"schema_version": 1, "enabled": True,
            "provider": {"schema_version": 1, "enabled": True, "mode": "production",
                "target": {"account_id": "0" * 32, "worker_name": "fixture-worker"},
                "base_url": "https://fixture-worker.example.invalid", "compatibility_date": "2026-12-03",
                "toolchain_id": "reviewed-fixture-v1"},
            "approval": {"environment": "framework-publication-approval", "authorized_reviewers": ["reviewer"],
                "prevent_self_review": True, "approval_seconds": 3600}, "retry": {"attempts": 2, "seconds": 120}}
        cls.client = SimpleNamespace(token="fixture-not-a-credential")
        cls.candidate = cls.root / "candidate"
        with patch.object(hosted, "verify_hosted_context"), patch.object(hosted, "fetch_source_commit"), \
             patch.object(hosted, "authenticated_main", return_value=cls.source):
            cls.prepared = latest["prepare_runtime"](cls.repo, cls.candidate, cls.policy, cls.context,
                                                     cls.client, "2000-01-01T00:00:00Z")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.policy = copy.deepcopy(type(self).policy)
        self.context = dict(type(self).context)
        self.transport_hash = "1" * 64
        self.calls = []

    def artifact(self, client, context, artifact_id, archive, manifest, archive_hash, manifest_hash):
        self.assertEqual(artifact_id, 789)
        self.assertEqual(context["artifact_id"], artifact_id)
        self.assertEqual(digest(archive), archive_hash)
        self.assertEqual(digest(manifest), manifest_hash)
        return {"artifact_id": artifact_id, "transport_sha256": self.transport_hash}

    def native_approval(self, client, binding, policy, context, now):
        self.assertEqual(context, binding["run"])
        return {"mechanism": "GITHUB-NATIVE-PROTECTED-ENVIRONMENT", "reviewer": "reviewer",
                "reviewed_at": None, "binding_sha256": binding_digest(binding),
                "deadline": "2100-01-01T00:00:00Z"}

    def finalized(self):
        with patch.object(hosted, "verify_hosted_context"), \
             patch.object(hosted, "authenticated_main", return_value=self.source), \
             patch.object(hosted, "fetch_source_commit"), \
             patch.object(hosted, "verify_candidate_artifact", side_effect=self.artifact):
            return latest["finalize_runtime"](self.repo, self.candidate, self.policy, self.context,
                789, self.client, "2000-01-01T00:01:00Z", self.transport_hash)

    def expected(self, finalized):
        return {key: finalized["binding"][key] for key in
            ("archive_sha256", "manifest_sha256", "provider_config_sha256")} | {
                "binding_sha256": finalized["binding_sha256"], "transport_sha256": self.transport_hash}

    def provider(self, plan):
        self.calls.append(plan)
        return object()

    def execution(self, plan, provider, **limits):
        before_deploy = limits.pop("before_deploy")
        self.assertTrue(callable(before_deploy))
        before_deploy()
        self.assertEqual(limits, {"retries": 1, "retry_seconds": 120, "deadline": "2100-01-01T00:00:00Z"})
        self.assertEqual(plan.archive, (self.candidate / "candidate.zip").read_bytes())
        return {"ok": True, "archive_sha256": plan.archive_sha256,
                "configuration_sha256": plan.configuration_sha256,
                "deployment_id": "fixture-observed-deployment", "verification": {"ok": True}}

    def publish(self, expected, main=None):
        with patch.object(hosted, "verify_hosted_context"), \
             patch.object(hosted, "verify_candidate_artifact", side_effect=self.artifact), \
             patch.object(hosted, "observe_native_approval", side_effect=self.native_approval), \
             patch.object(hosted, "authenticated_main", return_value=main or self.source), \
             patch.object(hosted, "fetch_source_commit"), \
             patch.object(cloudflare, "execute_cloudflare", side_effect=self.execution):
            return latest["publish_runtime"](self.repo, self.candidate, self.policy, self.context,
                789, expected, self.client, self.provider, "2000-01-01T00:02:00Z")

    def test_prepare_finalized_after_real_upload_identity_then_publish_unchanged(self):
        finalized = self.finalized()
        before = (self.candidate / "candidate.zip").read_bytes()
        observation = self.publish(self.expected(finalized))
        self.assertTrue(observation["verification"]["content_verified"])
        self.assertEqual((self.candidate / "candidate.zip").read_bytes(), before)
        self.assertEqual(len(self.calls), 1)
        self.assertIsNone(observation["publication"]["published_at"])
        self.assertEqual(observation["source_commit"], self.source)

    def test_same_run_output_substitution_stops_before_provider(self):
        for field in ("archive_sha256", "manifest_sha256", "provider_config_sha256", "binding_sha256", "transport_sha256"):
            expected = self.expected(self.finalized())
            expected[field] = "9" * 64
            with self.subTest(field=field), self.assertRaises(Invalid):
                self.publish(expected)
        self.assertEqual(self.calls, [])

    def test_unknown_provider_outcome_retains_unverified_observation_without_invented_time(self):
        expected = self.expected(self.finalized())
        self.execution = lambda plan, provider, **limits: {"ok": False,
            "archive_sha256": plan.archive_sha256, "configuration_sha256": plan.configuration_sha256,
            "deployment_id": None, "errors": ["Provider outcome uncertain"]}
        observation = self.publish(expected)
        self.assertFalse(observation["verification"]["content_verified"])
        self.assertEqual(observation["publication"]["status"], "unverified-or-failed")
        self.assertIsNone(observation["publication"]["published_at"])

    def test_main_change_after_native_review_stops_before_provider(self):
        with self.assertRaisesRegex(Invalid, "Main advanced"):
            self.publish(self.expected(self.finalized()), "f" * 40)
        self.assertEqual(self.calls, [])

    def test_new_runner_fetches_only_authenticated_main_before_independent_source_verification(self):
        order = []
        functions = latest["finalize_runtime"].__globals__
        with patch.object(hosted, "verify_hosted_context"), \
             patch.object(hosted, "authenticated_main", side_effect=lambda client: order.append("main") or self.source), \
             patch.object(hosted, "fetch_source_commit", side_effect=lambda *args: order.append("fetch")), \
             patch.object(hosted, "verify_candidate_artifact", side_effect=self.artifact), \
             patch.dict(functions, {"_verify_source": lambda *args: order.append("verify")}):
            latest["finalize_runtime"](self.repo, self.candidate, self.policy, self.context,
                789, self.client, "2000-01-01T00:01:00Z", self.transport_hash)
        self.assertEqual(order, ["main", "fetch", "verify"])

    def test_native_approval_failure_stops_before_provider(self):
        expected = self.expected(self.finalized())
        with patch.object(hosted, "verify_hosted_context"), \
             patch.object(hosted, "verify_candidate_artifact", side_effect=self.artifact), \
             patch.object(hosted, "authenticated_main", return_value=self.source), \
             patch.object(hosted, "fetch_source_commit"), \
             patch.object(hosted, "observe_native_approval", side_effect=Invalid("Native approval denied")):
            with self.assertRaisesRegex(Invalid, "Native approval denied"):
                latest["publish_runtime"](self.repo, self.candidate, self.policy, self.context,
                    789, expected, self.client, self.provider, "2000-01-01T00:02:00Z")
        self.assertEqual(self.calls, [])

    def test_policy_requires_separate_controller_and_provider_enablement(self):
        for part in ("controller", "provider"):
            policy = copy.deepcopy(self.policy)
            if part == "controller":
                policy["enabled"] = False
            else:
                policy["provider"]["enabled"] = False
            with self.subTest(part=part), self.assertRaisesRegex(Invalid, "explicitly enabled"):
                latest["_policy"](policy)
        self.policy["retry"]["attempts"] = None
        with self.assertRaisesRegex(Invalid, "unconfigured"):
            latest["_policy"](self.policy)

    def test_hosted_fixture_transfer_uses_actual_id_and_separate_transport_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copyfile(self.candidate / "candidate.zip", root / "approved-current.zip")
            archive = (root / "approved-current.zip").read_bytes()
            metadata = {"id": 789, "name": "latest-fixture-321-1", "expired": False,
                "digest": "sha256:" + self.transport_hash, "workflow_run": {"id": 321, "head_sha": self.builder}}
            observed = {"id": 321, "run_attempt": 1, "repository": {"full_name": CURRENT_REPOSITORY}, "head_sha": self.builder}
            client = SimpleNamespace(get=lambda path: metadata if "/artifacts/" in path else observed)
            result = latest["fixture_job"]("consume", root, client, self.context, 789,
                {"archive_sha256": digest(archive), "manifest_sha256": digest(archive_files(archive)["revision.json"]),
                 "transport_sha256": self.transport_hash})
            self.assertTrue(result["ok"])
            self.assertEqual(set(result["rejected_negative_controls"]), {"archive", "manifest", "attempt"})
            self.assertNotEqual(result["artifact_transport_digest"], "sha256:" + result["archive_sha256"])

    def test_new_validation_workflow_never_has_provider_secret_or_environment(self):
        path = SCRIPTS.parent / ".github/workflows/validate-latest.yml"
        text = path.read_text(encoding="utf-8")
        definition = json.loads(text)
        self.assertIn("pull_request", definition["on"])
        self.assertIn("push", definition["on"])
        self.assertEqual(len(definition["jobs"]), 2)
        self.assertNotIn("CLOUDFLARE_API_TOKEN", text)
        self.assertNotIn("secrets.", text)
        self.assertTrue(all("environment" not in j for j in definition["jobs"].values()))
        self.assertEqual(set(definition["permissions"].values()), {"read"})
        consumer = definition["jobs"]["fixture_consumer"]
        download = next(step for step in consumer["steps"] if "download-artifact@" in step.get("uses", ""))
        self.assertIn("artifact-ids", download["with"])
        self.assertIn("run-id", download["with"])
        self.assertEqual(download["with"]["digest-mismatch"], "error")


if __name__ == "__main__":
    unittest.main()
