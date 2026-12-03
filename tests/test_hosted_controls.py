"""Injected GitHub API observations; no token discovery or operational requests."""
import base64
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
from publication_common import CURRENT_DOCUMENTS, CURRENT_REPOSITORY, Invalid, digest, encode
from publication_hosted import (GitHubClient, PREPARE_JOB, PUBLISH_JOB, ROOT, authenticated_main,
    fetch_source_commit, observe_native_approval, uploaded_artifact, verify_candidate_artifact, verify_hosted_context)
from publication_http import HTTPFailure
from publication_latest import WORKFLOW


class FakeHTTP:
    host = 'api.github.com'
    def __init__(self, responses):
        self.responses, self.calls = responses, []

    def json_request(self, method, path, headers=None):
        self.calls.append((method, path, headers))
        return copy.deepcopy(self.responses[path])


class HostedControlsTests(unittest.TestCase):
    def setUp(self):
        self.source, self.builder = 'a'*40, 'b'*40
        self.environment = 'framework-publication-approval'
        self.workflow = encode({'permissions': {'contents': 'read', 'actions': 'read', 'deployments': 'read'},
            'jobs': {'prepare': {'name': PREPARE_JOB, 'steps': [{'uses': 'actions/checkout@'+'c'*40}]},
                'publish': {'name': PUBLISH_JOB, 'needs': ['prepare'], 'environment': {'name': self.environment},
                            'steps': [{'uses': 'actions/checkout@'+'c'*40}]}}})
        self.context = {'repository': CURRENT_REPOSITORY, 'ref': 'refs/heads/main', 'event': 'workflow_dispatch',
            'workflow_path': WORKFLOW, 'workflow_commit': self.builder, 'workflow_sha256': digest(self.workflow),
            'run_id': 123, 'run_attempt': 1, 'artifact_id': 456, 'trigger_actor': 'operator',
            'target': 'cloudflare://'+'0'*32+'/framework'}
        manifest_bytes = b'{"fixture":"transport only, not a source verification claim"}\n'
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('revision.json', manifest_bytes)
        self.archive, self.manifest_bytes = buffer.getvalue(), manifest_bytes
        self.binding = {'schema_version': 1, 'type': 'latest-main-approval',
            'source_repository': CURRENT_REPOSITORY, 'source_commit': self.source, 'builder_commit': self.builder,
            'documents': list(CURRENT_DOCUMENTS), 'archive_sha256': digest(self.archive),
            'manifest_sha256': digest(manifest_bytes), 'provider_config_sha256': 'd'*64,
            'run': copy.deepcopy(self.context)}
        self.repo = {'id': 42, 'full_name': CURRENT_REPOSITORY, 'name': CURRENT_REPOSITORY.split('/')[1],
                     'owner': {'login': CURRENT_REPOSITORY.split('/')[0]}}
        self.run = {'id': 123, 'run_attempt': 1, 'event': 'workflow_dispatch', 'path': WORKFLOW,
            'head_branch': 'main', 'head_sha': self.builder, 'repository': self.repo,
            'head_repository': self.repo, 'actor': {'login': 'operator'}, 'status': 'in_progress'}
        self.main = {'ref': 'refs/heads/main', 'url': 'https://api.github.com'+ROOT+'/git/refs/heads/main',
            'object': {'type': 'commit', 'sha': self.source,
                       'url': 'https://api.github.com'+ROOT+'/git/commits/'+self.source}}
        self.artifact = {'id': 456, 'name': 'latest-candidate-123-1', 'expired': False,
            'url': 'https://api.github.com'+ROOT+'/actions/artifacts/456', 'digest': 'sha256:'+'e'*64,
            'created_at': '2000-01-01T00:00:30Z', 'workflow_run': {'id': 123, 'head_sha': self.builder,
                'head_branch': 'main', 'repository_id': 42, 'head_repository_id': 42}}
        self.protection = {'enforce_admins': {'enabled': True}, 'required_pull_request_reviews': {
            'required_approving_review_count': 1, 'dismiss_stale_reviews': True,
            'bypass_pull_request_allowances': {'users': [], 'teams': [], 'apps': []}},
            'allow_force_pushes': {'enabled': False}, 'allow_deletions': {'enabled': False}}
        self.actual_environment = {'id': 77, 'name': self.environment, 'can_admins_bypass': False,
            'deployment_branch_policy': {'protected_branches': False, 'custom_branch_policies': True},
            'protection_rules': [{'type': 'required_reviewers', 'prevent_self_review': True,
                'reviewers': [{'type': 'User', 'reviewer': {'id': 99, 'login': 'reviewer'}}]}]}
        self.review = {'state': 'approved', 'comment': 'Approved the visible exact candidate',
            'environments': [{'id': 77, 'name': self.environment}],
            'user': {'id': 99, 'login': 'reviewer', 'type': 'User'}}
        self.jobs = {'total_count': 2, 'jobs': [
            {'id': 11, 'run_id': 123, 'head_sha': self.builder, 'name': PREPARE_JOB,
             'status': 'completed', 'conclusion': 'success', 'started_at': '2000-01-01T00:00:00Z',
             'completed_at': '2000-01-01T00:01:00Z'},
            {'id': 12, 'run_id': 123, 'head_sha': self.builder, 'name': PUBLISH_JOB,
             'status': 'in_progress', 'conclusion': None, 'started_at': '2000-01-01T00:02:00Z'}]}
        self.responses = {ROOT: self.repo, ROOT+'/git/ref/heads/main': self.main,
            ROOT+'/actions/runs/123': self.run, ROOT+'/branches/main': {'name': 'main', 'protected': True},
            ROOT+'/branches/main/protection': self.protection,
            ROOT+'/contents/'+WORKFLOW+'?ref='+self.builder: {'type': 'file', 'path': WORKFLOW,
                'encoding': 'base64', 'content': base64.b64encode(self.workflow).decode()},
            ROOT+'/actions/artifacts/456': self.artifact,
            ROOT+'/environments/'+self.environment: self.actual_environment,
            ROOT+'/environments/'+self.environment+'/deployment-branch-policies?per_page=100': {
                'total_count': 1, 'branch_policies': [{'id': 88, 'name': 'main', 'type': 'branch'}]},
            ROOT+'/actions/runs/123/attempts/1/jobs?per_page=100': self.jobs,
            ROOT+'/actions/runs/123/approvals': [self.review]}
        self.http = FakeHTTP(self.responses)
        self.client = GitHubClient('existing-runtime-test-token', http=self.http)
        self.policy = {'environment': self.environment, 'authorized_reviewers': ['reviewer'],
                       'prevent_self_review': True, 'approval_seconds': 3600}

    def approve(self, now='2000-01-01T00:03:00Z'):
        return observe_native_approval(self.client, self.binding, self.policy, self.context, now)

    def artifact_receipt(self):
        return verify_candidate_artifact(self.client, self.context, 456, self.archive, self.manifest_bytes,
                                         digest(self.archive), digest(self.manifest_bytes))

    def test_authenticated_main_uses_exact_host_repository_and_bearer_only_in_headers(self):
        self.assertEqual(authenticated_main(self.client), self.source)
        self.assertEqual([call[1] for call in self.http.calls], [ROOT, ROOT+'/git/ref/heads/main'])
        self.assertTrue(all(call[0] == 'GET' and call[2]['Authorization'] == 'Bearer existing-runtime-test-token'
                            for call in self.http.calls))
        with self.assertRaises(Invalid):
            self.client.get('/repos/untrusted/repository')
        with self.assertRaises(Invalid):
            self.client.get(ROOT+'/%2e%2e/%2e%2e/untrusted')
        with self.assertRaises(Invalid):
            GitHubClient('existing-token', http=type('WrongHost', (), {'host': 'api.cloudflare.com'})())

    def test_uploaded_artifact_retries_only_bounded_not_found(self):
        class Lagging(FakeHTTP):
            def __init__(self, responses, failures):
                super().__init__(responses)
                self.failures = list(failures)
            def json_request(self, method, path, headers=None):
                if self.failures:
                    self.calls.append((method, path, headers))
                    raise HTTPFailure(self.failures.pop(0))
                return super().json_request(method, path, headers)
        path, sleeps = ROOT+'/actions/artifacts/456', []
        http = Lagging(self.responses, [404, 404])
        self.assertEqual(uploaded_artifact(GitHubClient('t', http=http), 456, sleep=sleeps.append), self.artifact)
        self.assertEqual([call[1] for call in http.calls], [path]*3)
        self.assertEqual(len(sleeps), 2)
        for failures in ([404]*6, [403]):
            http, sleeps = Lagging(self.responses, failures), []
            with self.assertRaises(HTTPFailure):
                uploaded_artifact(GitHubClient('t', http=http), 456, sleep=sleeps.append)
            self.assertEqual(len(http.calls), len(failures))
            self.assertEqual(len(sleeps), len(failures) - 1)

    def test_main_rejects_wrong_owner_ref_commit_type_or_short_sha(self):
        for field in ('owner', 'ref', 'type', 'sha', 'url'):
            original = copy.deepcopy(self.responses)
            if field == 'owner':
                self.repo['owner']['login'] = 'someone-else'
            elif field == 'ref':
                self.main['ref'] = 'refs/heads/candidate'
            elif field == 'type':
                self.main['object']['type'] = 'tag'
            else:
                self.main['object'][field] = 'invalid'
            with self.subTest(field=field), self.assertRaises(Invalid):
                authenticated_main(self.client)
            self.setUp()

    def test_hosted_context_binds_builder_workflow_protection_and_read_only_permissions(self):
        self.assertEqual(verify_hosted_context(self.client, self.context, self.workflow)['id'], 123)
        for flag in ('enforce_admins', 'allow_force_pushes', 'allow_deletions'):
            original = self.protection[flag]['enabled']
            self.protection[flag]['enabled'] = not original
            with self.subTest(flag=flag), self.assertRaises(Invalid):
                verify_hosted_context(self.client, self.context, self.workflow)
            self.protection[flag]['enabled'] = original
        with self.assertRaisesRegex(Invalid, 'Local workflow'):
            verify_hosted_context(self.client, self.context, b'changed trusted code')

    def test_non_main_wrong_run_and_rerun_history_are_rejected(self):
        for key, value in (('ref', 'refs/heads/feature'), ('event', 'pull_request_target'),
                           ('workflow_commit', 'c'*40), ('run_attempt', 2)):
            context = {**self.context, key: value}
            with self.subTest(key=key), self.assertRaises(Invalid):
                verify_hosted_context(self.client, context, self.workflow)

    def test_native_gate_receipt_has_no_invented_review_time_and_conservative_expiry(self):
        receipt = self.approve()
        self.assertEqual(receipt['mechanism'], 'GITHUB-NATIVE-PROTECTED-ENVIRONMENT')
        self.assertIsNone(receipt['reviewed_at'])
        self.assertEqual(receipt['approved_at'], '2000-01-01T00:01:00Z')
        self.assertEqual(receipt['deadline'], '2000-01-01T01:01:00Z')
        self.assertEqual(receipt['job_id'], 12)
        with self.assertRaisesRegex(Invalid, 'expired'):
            self.approve('2000-01-01T02:00:00Z')

    def test_environment_missing_requiredreviewers_bypass_or_extra_branches_fail_closed(self):
        for mutation in ('reviewers', 'bypass', 'self_review', 'branch'):
            if mutation == 'reviewers':
                self.actual_environment['protection_rules'] = []
            elif mutation == 'bypass':
                self.actual_environment['can_admins_bypass'] = True
            elif mutation == 'self_review':
                self.actual_environment['protection_rules'][0]['prevent_self_review'] = False
            else:
                self.responses[ROOT+'/environments/'+self.environment+'/deployment-branch-policies?per_page=100'][
                    'branch_policies'][0]['name'] = '*'
            with self.subTest(mutation=mutation), self.assertRaises(Invalid):
                self.approve()
            self.setUp()

    def test_review_must_be_actual_authorized_single_native_event(self):
        for mutation in ('missing', 'duplicate', 'rejected', 'foreign_user', 'bot'):
            if mutation == 'missing':
                self.responses[ROOT+'/actions/runs/123/approvals'] = []
            elif mutation == 'duplicate':
                self.responses[ROOT+'/actions/runs/123/approvals'].append(copy.deepcopy(self.review))
            elif mutation == 'rejected':
                self.review['state'] = 'rejected'
            elif mutation == 'foreign_user':
                self.review['user']['id'] = 999
            else:
                self.review['user']['type'] = 'Bot'
            with self.subTest(mutation=mutation), self.assertRaises(Invalid):
                self.approve()
            self.setUp()

    def test_native_job_dependency_preparation_success_and_artifact_window_checked(self):
        for mutation in ('prepare_failed', 'job_not_running', 'wrong_job', 'artifact_old', 'source_advanced'):
            if mutation == 'prepare_failed':
                self.jobs['jobs'][0]['conclusion'] = 'failure'
            elif mutation == 'job_not_running':
                self.jobs['jobs'][1]['status'] = 'queued'
            elif mutation == 'wrong_job':
                self.jobs['jobs'][1]['run_id'] = 999
            elif mutation == 'artifact_old':
                self.artifact['created_at'] = '1999-12-31T23:59:00Z'
            else:
                self.main['object']['sha'] = 'e'*40
                self.main['object']['url'] = 'https://api.github.com'+ROOT+'/git/commits/'+'e'*40
            with self.subTest(mutation=mutation), self.assertRaises(Invalid):
                self.approve()
            self.setUp()

    def test_explicit_self_review_policy_is_enforced_locally_and_on_host(self):
        self.review['user'] = {'id': 99, 'login': 'operator', 'type': 'User'}
        self.policy['authorized_reviewers'] = ['operator']
        self.actual_environment['protection_rules'][0]['reviewers'][0]['reviewer']['login'] = 'operator'
        with self.assertRaisesRegex(Invalid, 'self-review'):
            self.approve()
        self.policy['prevent_self_review'] = False
        self.actual_environment['protection_rules'][0]['prevent_self_review'] = False
        self.assertEqual(self.approve()['reviewer'], 'operator')

    def test_artifact_metadata_and_inner_digests_are_distinct(self):
        receipt = self.artifact_receipt()
        self.assertEqual(receipt['transport_sha256'], 'e'*64)
        self.assertEqual(receipt['archive_sha256'], digest(self.archive))
        self.assertNotEqual(receipt['transport_sha256'], receipt['archive_sha256'])
        for mutation in ('artifact_id', 'wrong_run', 'wrong_builder', 'expired', 'wrong_name', 'missing_digest'):
            if mutation == 'artifact_id':
                self.artifact['id'] = 999
            elif mutation == 'wrong_run':
                self.artifact['workflow_run']['id'] = 999
            elif mutation == 'wrong_builder':
                self.artifact['workflow_run']['head_sha'] = 'c'*40
            elif mutation == 'expired':
                self.artifact['expired'] = True
            elif mutation == 'wrong_name':
                self.artifact['name'] = 'latest-candidate-123-2'
            else:
                self.artifact.pop('digest')
            with self.subTest(mutation=mutation), self.assertRaises(Invalid):
                self.artifact_receipt()
            self.setUp()

    def test_changed_transferred_bytes_or_manifest_rejected(self):
        for archive, manifest in ((self.archive+b'changed', self.manifest_bytes),
                                  (self.archive, self.manifest_bytes+b'changed')):
            with self.assertRaisesRegex(Invalid, 'Transferred'):
                verify_candidate_artifact(self.client, self.context, 456, archive, manifest,
                    digest(self.archive), digest(self.manifest_bytes))

    def test_source_fetch_is_exact_read_only_objects_and_never_executes_source(self):
        observed = {}
        def fake_runner(command, **kwargs):
            observed.update(command=command, **kwargs)
            return subprocess.CompletedProcess(command, 0, stdout=b'', stderr=b'')
        with patch.dict(os.environ, {'GIT_TRACE_CURL': '1', 'GIT_CURL_VERBOSE': '1'}):
            with patch('publication_hosted.git', side_effect=[('https://github.com/'+CURRENT_REPOSITORY+'.git').encode(), b'commit\n']):
                result = fetch_source_commit('fixture-repository', self.source, 'existing-token', runner=fake_runner)
        self.assertEqual(result, self.source)
        self.assertIn('--no-write-fetch-head', observed['command'])
        self.assertIn('--no-tags', observed['command'])
        self.assertIn('--recurse-submodules=no', observed['command'])
        self.assertEqual(observed['command'][-1], self.source)
        self.assertNotIn('existing-token', ' '.join(observed['command']))
        self.assertEqual(observed['env']['GIT_CONFIG_VALUE_0'], '')
        self.assertEqual(base64.b64decode(observed['env']['GIT_CONFIG_VALUE_1'].split()[-1]),
                         b'x-access-token:existing-token')
        self.assertEqual(observed['env']['GIT_CONFIG_KEY_3'], 'http.followRedirects')
        self.assertEqual(observed['env']['GIT_CONFIG_VALUE_3'], 'false')
        self.assertFalse(any(key.startswith('GIT_TRACE') or key == 'GIT_CURL_VERBOSE' for key in observed['env']))
        self.assertFalse(any('checkout' in argument for argument in observed['command']))


if __name__ == '__main__':
    unittest.main()
