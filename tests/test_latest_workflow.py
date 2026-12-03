"""Integrated latest-only flow and preserved execution safeguards."""
import ast
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
latest = runpy.run_path(str(SCRIPTS / "latest-publication.py"))


class LatestWorkflowTests(unittest.TestCase):
    def test_latest_snapshot_replaces_current_without_history_or_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = latest["simulate"](Path(tmp) / "evidence")
            self.assertTrue(result["latest_replaces_current"])
            self.assertTrue(result["stale_main_rejected_before_provider"])
            self.assertFalse(result["previous_archive_required"])
            self.assertFalse(result["checkpoint_or_release_required"])
            self.assertFalse(result["production_publication_performed"])
            self.assertFalse(result["human_authorization_verified"])
            self.assertEqual(result["payload_files"], 13)
            self.assertEqual(len(result["results"]), 2)
            self.assertTrue(all(item["ok"] for item in result["results"]))
            self.assertIn("deployment-reconciled", [e["state"] for e in result["results"][1]["events"]])
            self.assertTrue(result["automatic_main_requests"])

    def test_every_new_production_phase_still_rejects(self):
        for phase in ("prepare", "finalize", "publish", "verify"):
            result = subprocess.run([sys.executable, "-B", str(SCRIPTS / "latest-publication.py"),
                                     "production", "--phase", phase], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Production disabled", result.stderr)

    def test_workflow_has_no_arbitrary_revision_inputs_and_one_protected_gate(self):
        workflow = json.loads((SCRIPTS.parent / ".github/workflows/publish-latest.yml").read_text(encoding="utf-8"))
        self.assertEqual(workflow["on"]["workflow_dispatch"], {})
        self.assertEqual(workflow["permissions"], {"contents": "read", "actions": "read", "deployments": "read"})
        self.assertFalse(workflow["concurrency"]["cancel-in-progress"])
        self.assertEqual(workflow["jobs"]["publish"]["needs"], ["prepare"])
        for job in ("prepare", "publish"):
            self.assertTrue(workflow["jobs"][job]["if"].startswith("$" + "{{ false &&"))
        self.assertEqual([name for name, job in workflow["jobs"].items() if "environment" in job], ["publish"])
        self.assertEqual(workflow["jobs"]["publish"]["environment"]["name"], "framework-publication-approval")

    def test_functional_candidate_upload_binding_and_download_chain(self):
        workflow = json.loads((SCRIPTS.parent / ".github/workflows/publish-latest.yml").read_text(encoding="utf-8"))
        prepare, publish = workflow["jobs"]["prepare"], workflow["jobs"]["publish"]
        self.assertEqual(set(prepare["outputs"]), {"artifact_id", "transport_sha256", "archive_sha256",
            "manifest_sha256", "configuration_sha256", "binding_sha256"})
        stages = {step.get("id"): step for step in prepare["steps"] if "id" in step}
        self.assertIn("--phase prepare", stages["prepare"]["run"])
        self.assertIn("upload-artifact@", stages["upload"]["uses"])
        self.assertIn("--phase finalize", stages["finalize"]["run"])
        self.assertIn("steps.upload.outputs.artifact-id", stages["finalize"]["env"]["ARTIFACT_ID"])
        download = next(step for step in publish["steps"] if "download-artifact@" in step.get("uses", ""))
        self.assertEqual(download["with"]["artifact-ids"], "${{ needs.prepare.outputs.artifact_id }}")
        self.assertEqual(download["with"]["digest-mismatch"], "error")
        provider_steps = [step for step in publish["steps"] if "CLOUDFLARE_API_TOKEN" in step.get("env", {})]
        self.assertEqual(len(provider_steps), 1)
        self.assertIn("--phase publish", provider_steps[0]["run"])
        self.assertFalse(any("CLOUDFLARE_API_TOKEN" in step.get("env", {}) for step in prepare["steps"]))

    def test_latest_path_imports_no_retired_control_infrastructure(self):
        retired = {"publication_release", "publication_checkpoint", "publication_github",
                   "publication_delivery", "publication_simulation"}
        for name in ("latest-publication.py", "publication_snapshot.py", "verify-latest.py",
                     "publication_latest.py", "publication_cloudflare.py"):
            tree = ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))
            imports = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            imports |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            self.assertFalse(imports & retired, name)

    def test_delivery_target_and_configuration_are_joined_before_provider_effects(self):
        from test_cloudflare_latest import fixture
        from publication_archive import archive_files
        from publication_cloudflare import OfflineCloudflare, plan_target
        from publication_common import Invalid, digest
        from publication_latest import prepare_binding
        plan = fixture()
        manifest = json.loads(archive_files(plan.archive)["revision.json"])
        run = {"repository": manifest["source_repository"], "ref": "refs/heads/main", "event": "workflow_dispatch",
            "workflow_path": ".github/workflows/publish-latest.yml", "workflow_commit": manifest["builder_commit"],
            "workflow_sha256": digest(b"trusted fixture workflow"), "run_id": 1, "run_attempt": 1,
            "artifact_id": 1, "trigger_actor": "synthetic-operator", "target": plan_target(plan)}
        for field in ("target", "configuration"):
            changed = dict(run)
            if field == "target":
                changed["target"] = "cloudflare://" + "0"*32 + "/different-worker"
            config_digest = "0"*64 if field == "configuration" else plan.configuration_sha256
            binding = prepare_binding(plan.archive, manifest, config_digest, changed)
            provider = OfflineCloudflare()
            with self.subTest(field=field), self.assertRaisesRegex(Invalid, "Delivery target"):
                latest["publish_offline"](plan.archive, manifest, plan, binding, None, None,
                                          "2000-01-01T00:01:00Z", None, provider)
            self.assertEqual(provider.calls, [])


if __name__ == "__main__":
    unittest.main()
