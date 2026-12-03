"""Publication-time semantics without post-approval package mutation."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from publication_common import Invalid
from publication_latest import binding_digest
from publication_observation import make_observation
import test_latest_control as controls_fixture


class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        controls_fixture.LatestControlTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        controls_fixture.LatestControlTests.tearDownClass()

    def setUp(self):
        fixture = controls_fixture.LatestControlTests()
        fixture.setUp()
        self.binding = fixture.binding
        self.approval = {"binding_sha256": binding_digest(self.binding),
                         "mechanism": "github-protected-environment", "reviewer": "named-reviewer",
                         "reviewed_at": None}
        self.provider = {"ok": True, "archive_sha256": self.binding["archive_sha256"],
                         "configuration_sha256": self.binding["provider_config_sha256"],
                         "deployment_id": "observed-deployment", "published_at": "2026-12-03T13:00:00Z",
                         "published_at_source": "cloudflare.deployment.created_on"}

    def observe(self):
        return make_observation(self.binding, self.approval, self.provider, {"ok": True},
                                "2026-12-03T13:01:00Z")

    def test_actual_provider_time_and_verified_time_are_distinct(self):
        before = copy.deepcopy(self.binding)
        result = self.observe()
        self.assertEqual(result["publication"]["published_at"], "2026-12-03T13:00:00Z")
        self.assertEqual(result["verification"]["observed_at"], "2026-12-03T13:01:00Z")
        self.assertIsNone(result["approval"]["reviewed_at"])
        self.assertEqual(self.binding, before)
        self.assertNotIn("research_pin", result)

    def test_missing_publication_time_is_not_invented_from_verification_time(self):
        self.provider.pop("published_at")
        result = self.observe()
        self.assertIsNone(result["publication"]["published_at"])
        self.assertEqual(result["publication"]["published_at_source"], "unavailable")

    def test_failed_delivery_does_not_claim_verified_publication(self):
        self.provider["ok"] = False
        result = self.observe()
        self.assertEqual(result["publication"]["status"], "unverified-or-failed")
        self.assertFalse(result["verification"]["content_verified"])

    def test_mismatched_candidate_and_false_timestamp_source_rejected(self):
        self.approval["binding_sha256"] = "0"*64
        with self.assertRaises(Invalid):
            self.observe()
        self.approval["binding_sha256"] = binding_digest(self.binding)
        self.provider["published_at_source"] = "candidate-build-time"
        with self.assertRaises(Invalid):
            self.observe()

    def test_naive_observation_time_rejected(self):
        with self.assertRaises(Invalid):
            make_observation(self.binding, self.approval, self.provider, {"ok": True}, "2026-12-03T13:01:00")


if __name__ == "__main__":
    unittest.main()
