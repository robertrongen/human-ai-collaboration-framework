"""Outcome reporting outside approved content; never an approval or publication issuer."""
from datetime import datetime, timezone

from publication_common import require
from publication_latest import binding_digest


def _utc(value):
    require(isinstance(value, str), "Timestamp must be an explicit timezone-qualified string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.tzinfo is not None, "Naive timestamp is not publication evidence")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def make_observation(binding, native_approval, provider_result, verification, observed_at):
    """Combine authenticated controller observations without mutating its candidate.

    The producer owns authenticating each observation. This function validates
    identity consistency and distinguishes unavailable metadata from known facts.
    """
    identity = binding_digest(binding)
    require(isinstance(native_approval, dict) and isinstance(provider_result, dict) and
            isinstance(verification, dict), "Explicit outcome observations required")
    require(native_approval.get("binding_sha256") == identity, "Approval observation belongs to another candidate")
    require(provider_result.get("archive_sha256") == binding["archive_sha256"] and
            provider_result.get("configuration_sha256") == binding["provider_config_sha256"],
            "Provider observation belongs to another candidate/configuration")
    verified_at = _utc(observed_at)
    published_at = provider_result.get("published_at")
    source = provider_result.get("published_at_source")
    require(published_at is None or source == "cloudflare.deployment.created_on",
            "Publication time must be an observed provider deployment time")
    published_at = _utc(published_at) if published_at is not None else None
    reviewed_at = native_approval.get("reviewed_at")
    reviewed_at = _utc(reviewed_at) if reviewed_at is not None else None
    verified = provider_result.get("ok") is True and verification.get("ok") is True
    run = binding["run"]
    limitations = ["HTTP observations establish the checked responses, not an instantaneous global rollout.",
                   "Publication identity does not override an approved assignment or project pin."]
    if published_at is None:
        limitations.append("Actual provider publication time was unavailable; build/approval/verification time is not a substitute.")
    if reviewed_at is None:
        limitations.append("GitHub review history supplies no review timestamp; reviewed_at is unavailable.")
    return {"schema_version": 1, "type": "latest-publication-observation",
        "source_repository": binding["source_repository"], "source_commit": binding["source_commit"],
        "builder_commit": binding["builder_commit"], "archive_sha256": binding["archive_sha256"],
        "manifest_sha256": binding["manifest_sha256"],
        "provider_configuration_sha256": binding["provider_config_sha256"], "target": run["target"],
        "run_url": f"https://github.com/{run['repository']}/actions/runs/{run['run_id']}",
        "run_id": run["run_id"], "run_attempt": run["run_attempt"],
        "approval": {"mechanism": native_approval.get("mechanism"), "reviewer": native_approval.get("reviewer"),
                     "reviewed_at": reviewed_at},
        "publication": {"status": "delivery-verified" if verified else "unverified-or-failed",
                        "deployment_id": provider_result.get("deployment_id"),
                        "published_at": published_at,
                        "published_at_source": source if published_at is not None else "unavailable"},
        "verification": {"content_verified": verified, "observed_at": verified_at,
                         "method": "direct HTTP byte/header comparison", "details": verification},
        "limitations": limitations}
