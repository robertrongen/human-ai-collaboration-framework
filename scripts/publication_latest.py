"""Latest-main approval bindings and offline control fixtures; no production issuer.

No network, credential, release API, checkpoint journal or historical state exists
here. The injected main reader must later authenticate the fixed GitHub endpoint.
"""
import copy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import re

from publication_archive import archive_files
from publication_common import (CURRENT_DOCUMENTS, CURRENT_REPOSITORY, digest, encode,
                                require, validate_current_manifest)

REPOSITORY = CURRENT_REPOSITORY
WORKFLOW = '.github/workflows/publish-latest.yml'
DOCUMENTS = list(CURRENT_DOCUMENTS)
RUN_FIELDS = {'repository', 'ref', 'event', 'workflow_path', 'workflow_commit', 'workflow_sha256',
              'run_id', 'run_attempt', 'artifact_id', 'trigger_actor', 'target'}
CONTROL_FLAGS = ('protected_main', 'reviewed_privileged_code', 'pinned_scripts_and_actions',
                 'no_untrusted_execution', 'main_only_environment', 'admin_bypass_disabled',
                 'github_read_only', 'cloudflare_environment_only', 'no_repository_write')


def _hex(value, size):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{' + str(size) + '}', value),
            'Invalid exact commit or digest')
    return value


def _time(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value),
            'Explicit UTC timestamp required')
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def main_ref_request():
    return {'method': 'GET', 'host': 'api.github.com',
            'path': '/repos/' + REPOSITORY + '/git/ref/heads/main'}


def resolve_main(read_ref):
    """Resolve only the fixed authoritative main ref, never a dispatch source SHA."""
    response = read_ref(main_ref_request())
    require(isinstance(response, dict) and response.get('ref') == 'refs/heads/main' and
            response.get('url') == 'https://api.github.com/repos/' + REPOSITORY + '/git/refs/heads/main' and
            isinstance(response.get('object'), dict) and response['object'].get('type') == 'commit',
            'Unexpected authoritative main-ref response')
    return _hex(response['object'].get('sha'), 40)


def _validate_binding(binding):
    require(isinstance(binding, dict) and set(binding) == {'schema_version', 'type',
            'source_repository', 'source_commit', 'builder_commit', 'documents',
            'archive_sha256', 'manifest_sha256', 'provider_config_sha256', 'run'} and
            type(binding['schema_version']) is int and binding['schema_version'] == 1 and
            binding['type'] == 'latest-main-approval' and
            binding['source_repository'] == REPOSITORY and binding['documents'] == DOCUMENTS,
            'Invalid latest-main binding')
    for field in ('source_commit', 'builder_commit'):
        _hex(binding[field], 40)
    for field in ('archive_sha256', 'manifest_sha256', 'provider_config_sha256'):
        _hex(binding[field], 64)
    run = binding['run']
    require(isinstance(run, dict) and set(run) == RUN_FIELDS and
            run['repository'] == REPOSITORY and run['ref'] == 'refs/heads/main' and
            run['event'] == 'workflow_dispatch' and run['workflow_path'] == WORKFLOW and
            run['workflow_commit'] == binding['builder_commit'], 'Untrusted privileged workflow identity')
    _hex(run['workflow_sha256'], 64)
    require(all(type(run[k]) is int and run[k] > 0 for k in ('run_id', 'run_attempt', 'artifact_id')) and
            isinstance(run['trigger_actor'], str) and run['trigger_actor'], 'Invalid run or artifact identity')
    require(isinstance(run['target'], str) and re.fullmatch(
        r'cloudflare://[0-9a-f]{32}/[a-z0-9][a-z0-9-]{0,62}', run['target']),
        'Exact Cloudflare account and Worker target required')


def prepare_binding(archive, manifest, provider_config_digest, run):
    """Bind previously independently verified snapshot bytes; this does not approve them."""
    validate_current_manifest(manifest)
    files = archive_files(archive)
    require('revision.json' in files and json.loads(files['revision.json']) == manifest,
            'Snapshot manifest differs from supplied bytes')
    binding = {'schema_version': 1, 'type': 'latest-main-approval',
               'source_repository': REPOSITORY, 'source_commit': manifest['source_commit'],
               'builder_commit': manifest['builder_commit'], 'documents': list(DOCUMENTS),
               'archive_sha256': digest(archive), 'manifest_sha256': digest(files['revision.json']),
               'provider_config_sha256': provider_config_digest, 'run': copy.deepcopy(run)}
    _validate_binding(binding)
    return binding


def binding_digest(binding):
    _validate_binding(binding)
    return digest(encode(binding))


def verify_main_current(binding, read_ref):
    _validate_binding(binding)
    require(resolve_main(read_ref) == binding['source_commit'],
            'Main advanced: retain approved bytes and prepare a new package/approval')
    return binding['source_commit']


def production_gate(*_args, **_kwargs):
    require(False, 'Production disabled: no authenticated protected-human-approval issuer exists')


@dataclass(frozen=True)
class PolicyProposal:
    approval_seconds: int
    retry_attempts: int
    retry_seconds: int

    def __post_init__(self):
        require(all(type(v) is int and v > 0 for v in
                    (self.approval_seconds, self.retry_attempts, self.retry_seconds)),
                'Explicit positive proposed limits required')


@dataclass(frozen=True)
class OfflineApproval:
    binding_sha256: str
    reviewer: str
    approved_at: str
    deadline: str
    policy_sha256: str
    mechanism: str = 'OFFLINE-FIXTURE-NOT-HUMAN-AUTHORIZATION'


def _policy_digest(policy):
    require(type(policy) is PolicyProposal, 'Explicit proposed policy required')
    return digest(encode({'status': 'PROPOSED-NOT-PRODUCTION-POLICY', **policy.__dict__}))


def observe_offline_approval(binding, review, controls, policy, now):
    """Exercise synthetic host observations, never accept them as real authority."""
    _validate_binding(binding)
    _policy_digest(policy)
    require(controls.get('observation') == 'OFFLINE-FIXTURE' and
            all(controls.get(k) is True for k in CONTROL_FLAGS) and
            controls.get('workflow_sha256') == binding['run']['workflow_sha256'] and
            controls.get('workflow_commit') == binding['builder_commit'] and
            bool(controls.get('environment')) and type(controls.get('prevent_self_review')) is bool,
            'Privileged workflow or environment protection missing from fixture')
    require(review.get('observation') == 'OFFLINE-FIXTURE' and review.get('state') == 'approved' and
            review.get('bypassed') is False and review.get('environment') == controls['environment'] and
            all(review.get(k) == binding['run'][k] for k in ('repository', 'run_id', 'run_attempt')) and
            review.get('binding_sha256') == binding_digest(binding), 'Rejected or substituted review')
    reviewer = review.get('reviewer')
    require(isinstance(reviewer, str) and reviewer.startswith('synthetic-') and
            reviewer in controls.get('reviewers', []) and
            (not controls['prevent_self_review'] or reviewer != binding['run']['trigger_actor']),
            'Unauthorized synthetic reviewer or prohibited self-review')
    approved = _time(review['reviewed_at'])
    deadline = approved + timedelta(seconds=policy.approval_seconds)
    require(approved <= _time(now) <= deadline, 'Expired or invalid approval')
    return OfflineApproval(binding_digest(binding), reviewer, review['reviewed_at'],
                           deadline.strftime('%Y-%m-%dT%H:%M:%SZ'), _policy_digest(policy))


def validate_promotion(archive, manifest, binding, approval, policy, now, read_ref):
    """Offline preflight rechecks unchanged approved bytes and freshly resolved main."""
    require(type(approval) is OfflineApproval and
            approval.mechanism == 'OFFLINE-FIXTURE-NOT-HUMAN-AUTHORIZATION' and
            approval.binding_sha256 == binding_digest(binding) and
            approval.policy_sha256 == _policy_digest(policy) and
            _time(approval.approved_at) <= _time(now) <= _time(approval.deadline),
            'Offline approval missing, expired or changed')
    require(prepare_binding(archive, manifest, binding['provider_config_sha256'], binding['run']) == binding,
            'Approved snapshot bytes changed')
    verify_main_current(binding, read_ref)
    return archive


def permitted_retry(policy, approval, binding, now, first_attempt_at, attempt, outcome):
    require(type(approval) is OfflineApproval and
            approval.mechanism == 'OFFLINE-FIXTURE-NOT-HUMAN-AUTHORIZATION' and
            approval.binding_sha256 == binding_digest(binding) and
            approval.policy_sha256 == _policy_digest(policy) and
            outcome == 'reconciled-not-published' and type(attempt) is int and
            1 <= attempt <= policy.retry_attempts and
            _time(approval.approved_at) <= _time(first_attempt_at) <= _time(now) <= _time(approval.deadline) and
            _time(now) - _time(first_attempt_at) <= timedelta(seconds=policy.retry_seconds),
            'Retry requires known reconciliation and unexpired explicit proposed limits')
    return True
