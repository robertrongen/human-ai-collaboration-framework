"""Latest-main offline binding, approval and stale-head acceptance tests."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from publication_archive import make_archive
from publication_common import Invalid, digest, encode, CURRENT_RENDERER, current_artifact_specs
from publication_latest import (CONTROL_FLAGS, DOCUMENTS, REPOSITORY, WORKFLOW, PolicyProposal,
    binding_digest, main_ref_request, observe_offline_approval, permitted_retry,
    prepare_binding, production_gate, resolve_main, validate_promotion, verify_main_current)


class LatestControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='latest-control-fixture-')
        root = Path(cls.temp.name)
        artifacts = []
        for doc, path, media, kind in current_artifact_specs():
            data = ('fixture ' + path + '\n').encode()
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            artifacts.append({'document': doc, 'path': path, 'media_type': media,
                              'kind': kind, 'sha256': digest(data)})
        (root / 'index.html').write_bytes(b'<p>latest fixture</p>\n')
        cls.manifest = {'schema_version': 1, 'publication_type': 'latest-main', 'source_repository': REPOSITORY,
                        'source_commit': 'a' * 40, 'builder_commit': 'b' * 40,
                        'renderer': CURRENT_RENDERER, 'documents': list(DOCUMENTS),
                        'artifacts': artifacts, 'index_sha256': digest((root / 'index.html').read_bytes())}
        (root / 'revision.json').write_bytes(encode(cls.manifest))
        cls.archive = make_archive(root)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.manifest = copy.deepcopy(type(self).manifest)
        self.run = {'repository': REPOSITORY, 'ref': 'refs/heads/main', 'event': 'workflow_dispatch',
                    'workflow_path': WORKFLOW, 'workflow_commit': 'b' * 40,
                    'workflow_sha256': digest(b'trusted workflow fixture'), 'run_id': 123,
                    'run_attempt': 1, 'artifact_id': 456, 'trigger_actor': 'synthetic-operator',
                    'target': 'cloudflare://' + '0' * 32 + '/fixture-worker'}
        self.binding = prepare_binding(self.archive, self.manifest, digest(b'provider fixture'), self.run)
        self.policy = PolicyProposal(3600, 3, 300)
        self.now = '2000-01-01T00:01:00Z'
        self.controls = {flag: True for flag in CONTROL_FLAGS}
        self.controls.update({'observation': 'OFFLINE-FIXTURE', 'prevent_self_review': True,
                              'environment': 'fixture-approval', 'reviewers': ['synthetic-reviewer'],
                              'workflow_commit': 'b' * 40,
                              'workflow_sha256': self.run['workflow_sha256']})
        self.review = {'observation': 'OFFLINE-FIXTURE', 'state': 'approved', 'bypassed': False,
                       'environment': 'fixture-approval', 'repository': REPOSITORY,
                       'run_id': 123, 'run_attempt': 1, 'reviewer': 'synthetic-reviewer',
                       'binding_sha256': binding_digest(self.binding), 'reviewed_at': self.now}
        self.ref = {'ref': 'refs/heads/main',
                    'url': 'https://api.github.com/repos/' + REPOSITORY + '/git/refs/heads/main',
                    'object': {'type': 'commit', 'sha': 'a' * 40}}
        self.reads = []

    def read_ref(self, request):
        self.reads.append(copy.deepcopy(request))
        return copy.deepcopy(self.ref)

    def approval(self):
        return observe_offline_approval(self.binding, self.review, self.controls, self.policy, self.now)

    def test_exact_main_request_and_snapshot_bound_at_promotion(self):
        self.assertEqual(main_ref_request(), {'method': 'GET', 'host': 'api.github.com',
            'path': '/repos/' + REPOSITORY + '/git/ref/heads/main'})
        self.assertEqual(resolve_main(self.read_ref), self.manifest['source_commit'])
        result = validate_promotion(self.archive, self.manifest, self.binding, self.approval(),
                                    self.policy, self.now, self.read_ref)
        self.assertIs(result, self.archive)
        self.assertEqual(len(self.reads), 2)

    def test_stale_main_stops_without_changing_approved_bytes(self):
        approval = self.approval()
        original_digest = digest(self.archive)
        self.ref['object']['sha'] = 'c' * 40
        with self.assertRaisesRegex(Invalid, 'Main advanced'):
            validate_promotion(self.archive, self.manifest, self.binding, approval,
                               self.policy, self.now, self.read_ref)
        self.assertEqual(digest(self.archive), original_digest)

    def test_resolver_rejects_wrong_repository_ref_type_and_short_sha(self):
        for mutate in ('repository', 'ref', 'type', 'sha'):
            original = copy.deepcopy(self.ref)
            if mutate == 'repository':
                self.ref['url'] = 'https://api.github.com/repos/untrusted/repo/git/refs/heads/main'
            elif mutate == 'ref':
                self.ref['ref'] = 'refs/heads/candidate'
            elif mutate == 'type':
                self.ref['object']['type'] = 'tag'
            else:
                self.ref['object']['sha'] = 'a' * 7
            with self.subTest(mutate=mutate), self.assertRaises(Invalid):
                resolve_main(self.read_ref)
            self.ref = original

    def test_run_attempt_artifact_config_and_target_substitution(self):
        approval = self.approval()
        for group, field, value in (('run', 'run_attempt', 2), ('run', 'artifact_id', 999),
                                    ('run', 'run_id', 999),
                                    ('run', 'target', 'cloudflare://' + '1' * 32 + '/other'),
                                    ('binding', 'provider_config_sha256', 'd' * 64)):
            changed = copy.deepcopy(self.binding)
            (changed['run'] if group == 'run' else changed)[field] = value
            with self.subTest(field=field), self.assertRaises(Invalid):
                validate_promotion(self.archive, self.manifest, changed, approval,
                                   self.policy, self.now, self.read_ref)

    def test_snapshot_bytes_and_manifest_substitution(self):
        approval = self.approval()
        with self.assertRaises(Invalid):
            validate_promotion(self.archive + b'changed', self.manifest, self.binding,
                               approval, self.policy, self.now, self.read_ref)
        self.manifest['source_commit'] = 'c' * 40
        with self.assertRaises(Invalid):
            prepare_binding(self.archive, self.manifest, digest(b'config'), self.run)

    def test_no_arbitrary_workflow_ref_target_or_source_input(self):
        for field, value in (('ref', 'refs/heads/feature'), ('event', 'pull_request_target'),
                             ('workflow_path', '.github/workflows/other.yml'),
                             ('workflow_commit', 'c' * 40), ('target', 'cloudflare://alias/worker')):
            run = dict(self.run, **{field: value})
            with self.subTest(field=field), self.assertRaises(Invalid):
                prepare_binding(self.archive, self.manifest, digest(b'config'), run)
        with self.assertRaises(Invalid):
            prepare_binding(self.archive, self.manifest, digest(b'config'), dict(self.run, source_sha='c' * 40))

    def test_one_gate_rejects_unprotected_privileged_paths(self):
        for flag in CONTROL_FLAGS:
            controls = dict(self.controls, **{flag: False})
            with self.subTest(flag=flag), self.assertRaises(Invalid):
                observe_offline_approval(self.binding, self.review, controls, self.policy, self.now)

    def test_review_rejects_bypass_rejection_forged_real_observation(self):
        for field, value in (('bypassed', True), ('state', 'rejected'),
                             ('reviewer', 'synthetic-stranger'), ('observation', 'asserted-real-github')):
            review = dict(self.review, **{field: value})
            with self.subTest(field=field), self.assertRaises(Invalid):
                observe_offline_approval(self.binding, review, self.controls, self.policy, self.now)

    def test_self_review_policy_explicit_and_enforced(self):
        self.review['reviewer'] = 'synthetic-operator'
        self.controls['reviewers'] = ['synthetic-operator']
        with self.assertRaises(Invalid):
            self.approval()
        self.controls['prevent_self_review'] = False
        self.assertEqual(self.approval().reviewer, 'synthetic-operator')

    def test_configurable_proposed_limits_bound_to_approval(self):
        self.policy = PolicyProposal(30, 2, 60)
        approval = self.approval()
        with self.assertRaisesRegex(Invalid, 'expired'):
            validate_promotion(self.archive, self.manifest, self.binding, approval,
                               self.policy, '2000-01-01T00:02:00Z', self.read_ref)
        with self.assertRaises(Invalid):
            validate_promotion(self.archive, self.manifest, self.binding, approval,
                               PolicyProposal(600, 2, 60), self.now, self.read_ref)

    def test_unknown_outcome_requires_reconciliation_before_retry(self):
        approval = self.approval()
        for outcome, at, attempt in (('unknown', '2000-01-01T00:02:00Z', 2),
                                      ('reconciled-not-published', '2000-01-01T00:02:00Z', 4),
                                      ('reconciled-not-published', '2000-01-01T00:10:00Z', 2)):
            with self.subTest(outcome=outcome, attempt=attempt), self.assertRaises(Invalid):
                permitted_retry(self.policy, approval, self.binding, at, self.now, attempt, outcome)
        self.assertTrue(permitted_retry(self.policy, approval, self.binding,
            '2000-01-01T00:02:00Z', self.now, 2, 'reconciled-not-published'))

    def test_production_authority_cannot_be_asserted_by_json(self):
        with self.assertRaisesRegex(Invalid, 'Production disabled'):
            production_gate({'approved': True, 'reviewer': 'owner'})


if __name__ == '__main__':
    unittest.main()
