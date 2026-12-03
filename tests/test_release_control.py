"""WP1-B acceptance: synthetic repositories, mock services, no network/credentials."""
import copy
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
import warnings
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
from publication_archive import archive_files
from publication_common import Invalid, digest, validate_registry
from publication_release import (Gate, MockDeployment, MockReleases, Policy, PublicationRun, WorkflowContext,
    checkpoint_digest, empty_checkpoint, prepare, simulated_approval, validate_context, verify_live, verify_archived)
from publication_simulation import Fixture
validate_request = runpy.run_path(str(SCRIPTS/'release-control.py'))['validate_request']


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='release-contract-tests-')
        cls.fixture = Fixture(Path(cls.temp.name)/'repo')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.f = self.fixture
        self.store = MockReleases(empty_checkpoint())
        self.gate = Gate('simulation', True, 'synthetic-reviewer')
        self.at = '2000-01-01T00:01:00Z'

    def candidate(self):
        return self.f.prepare(self.store.snapshot())

    def approved(self, candidate=None):
        c = candidate or self.candidate()
        run = PublicationRun(self.f.repo, self.f.policy, c, self.store)
        run.approve(simulated_approval(c, self.at), self.gate, self.at)
        return run

    def published(self):
        run = self.approved()
        self.assertTrue(run.archive(self.at))
        self.assertTrue(run.deploy(MockDeployment(), self.at))
        return run

    def continuation(self, previous, archive=True):
        return self.f.prepare(self.store.snapshot(), self.f.second,
            previous.candidate.archive if archive else None, '2000-01-02T00:00:00Z', 'synthetic-second')

    def test_B01_explicit_synthetic_genesis(self):
        c = self.candidate()
        self.assertTrue(c.evidence['genesis_authorized'])
        self.assertEqual(c.evidence['mode'], 'simulation')
        with self.assertRaises(Invalid):
            self.f.prepare(self.store.snapshot(), genesis=False)

    def test_B02_missing_previous_archive(self):
        first = self.published()
        with self.assertRaisesRegex(Invalid, 'previous archive'):
            self.continuation(first, archive=False)

    def test_B03_previous_archive_digest_mismatch(self):
        first = self.published()
        with self.assertRaisesRegex(Invalid, 'digest mismatch'):
            self.f.prepare(self.store.snapshot(), self.f.second, first.candidate.archive+b'changed',
                           '2000-01-02T00:00:00Z', 'synthetic-second')

    def test_B04_history_removed_or_metadata_altered(self):
        first = self.published()
        checkpoint = self.store.snapshot()
        for mutation in ('remove', 'alter'):
            reg = self.f.registry(self.f.second, '2000-01-02T00:00:00Z', checkpoint)
            if mutation == 'remove':
                reg['releases'].pop(0)
            else:
                reg['releases'][0]['documents'] = ['README.md']
            with self.assertRaises(Invalid):
                prepare(self.f.repo, reg, self.f.policy, self.f.context, checkpoint, first.candidate.archive,
                        'synthetic-second', '2000-01-02T00:00:00Z')

    def test_B05_production_release_id_must_equal_source(self):
        reg = self.f.registry(self.f.first, '2000-01-01T00:00:00Z', empty_checkpoint())
        reg['releases'][0]['id'] = 'incorrect'
        reg['latest'] = 'incorrect'
        with self.assertRaises(Invalid):
            validate_registry(reg)
        reg['publication_type'] = 'production-candidate'
        reg['source_repository'] = 'wrong/repository'
        with self.assertRaises(Invalid):
            validate_registry(reg)

    def test_B06_unapproved_documents(self):
        cp = self.store.snapshot()
        reg = self.f.registry(self.f.first, '2000-01-01T00:00:00Z', cp)
        reg['releases'][0]['documents'] = ['EXTRA.md', 'LICENSE', 'README.md']
        with self.assertRaisesRegex(Invalid, 'Unapproved'):
            prepare(self.f.repo, reg, self.f.policy, self.f.context, cp, None, 'synthetic', '2000-01-01T00:00:00Z')

    def test_B07_candidate_changed_after_approval(self):
        run = self.approved()
        run.candidate.archive += b'changed after approval'
        with self.assertRaises(Invalid):
            run.archive(self.at)
        self.assertFalse(self.store.records)

    def test_B08_approval_wrong_source_or_builder(self):
        c = self.candidate()
        for field in ('source_commit', 'builder_commit'):
            approval = simulated_approval(c, self.at)
            approval['candidate'][field] = 'a'*40
            run = PublicationRun(self.f.repo, self.f.policy, c, self.store)
            with self.assertRaises(Invalid):
                run.approve(approval, self.gate, self.at)
            self.assertEqual(run.state, 'prepared')

    def test_B09_stale_approval_history_checkpoint(self):
        c = self.candidate()
        approval = simulated_approval(c, self.at)
        approval['candidate']['expected_checkpoint'] = 'a'*64
        with self.assertRaises(Invalid):
            PublicationRun(self.f.repo, self.f.policy, c, self.store).approve(approval, self.gate, self.at)

    def test_B10_no_approval_or_rejected_decision(self):
        c = self.candidate()
        for approval in (None, simulated_approval(c, self.at, 'rejected')):
            run = PublicationRun(self.f.repo, self.f.policy, c, self.store)
            with self.assertRaises(Invalid):
                run.approve(approval, self.gate, self.at)
            with self.assertRaises(Invalid):
                run.archive(self.at)
        self.assertFalse(self.store.records)

    def test_B11_unexpected_target(self):
        c = self.candidate()
        approval = simulated_approval(c, self.at)
        approval['candidate']['target'] = 'cloudflare:unexpected'
        with self.assertRaises(Invalid):
            PublicationRun(self.f.repo, self.f.policy, c, self.store).approve(approval, self.gate, self.at)
        policy = Policy('simulation', self.f.policy.repository, self.f.builder, self.f.policy.documents, 'mock://wrong')
        with self.assertRaises(Invalid):
            PublicationRun(self.f.repo, policy, c, self.store).approve(simulated_approval(c,self.at),self.gate,self.at)

    def test_B12_identical_preparation_is_deterministic(self):
        one, two = self.candidate(), self.candidate()
        self.assertEqual(one.archive, two.archive)
        self.assertEqual(one.evidence, two.evidence)
        self.assertEqual(archive_files(one.archive), archive_files(two.archive))

    def test_B13_unsafe_zip_and_duplicate_entries(self):
        for names in (('../escape',), ('/absolute',), ('C:/absolute',), ('a\\b',), ('same','same'),
                      ('same','SAME'), ('a','a/b'), ('%2e%2e/escape',)):
            stream=io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)
                with zipfile.ZipFile(stream,'w') as archive:
                    for name in names:archive.writestr(name,b'test')
            data = stream.getvalue()
            if names == ('a\\b',):
                # Windows normalizes names on ZIP creation. Corrupt the stored
                # local/central names to exercise a genuinely unsafe input.
                data = data.replace(b'a/b', b'a\\b')
            with self.assertRaises((Invalid, ValueError)):
                archive_files(data)

    def test_B14_archive_failure_no_deployment(self):
        run = self.approved()
        self.store.fail_archive = True
        self.assertFalse(run.archive(self.at))
        adapter = MockDeployment()
        with self.assertRaises(Invalid):
            run.deploy(adapter,self.at)
        self.assertFalse(adapter.attempted_archives)
        self.assertEqual(run.state,'archive-failed')

    def test_B15_archive_verification_failure_no_deployment(self):
        run = self.approved()
        self.store.corrupt_download = True
        self.assertFalse(run.archive(self.at))
        self.assertEqual(run.state,'archive-unverified')
        with self.assertRaises(Invalid):
            run.deploy(MockDeployment(),self.at)
        self.store.corrupt_download = False
        record = self.store.download(run.candidate.evidence['tag'])
        record['assets']['release-evidence.json'] += b'\n'
        with self.assertRaises(Invalid):
            verify_archived(run.candidate, record, run.approval)

    def test_B16_deployment_failure_retains_archive(self):
        run = self.approved()
        self.assertTrue(run.archive(self.at))
        adapter = MockDeployment(); adapter.fail=True
        self.assertFalse(run.deploy(adapter,self.at))
        self.assertEqual(run.state,'failed-deployment')
        self.assertEqual(self.store.records[run.candidate.evidence['tag']]['assets']['hacf-publication.zip'], run.candidate.archive)
        self.assertEqual(self.store.snapshot()['status'],'pending')

    def test_B17_live_manifest_artifact_and_url_failures(self):
        c = self.candidate()
        adapter = MockDeployment(); identifier=adapter.deploy(c.archive)
        for path in ('revision.json',f'revisions/{self.f.first}/README.md'):
            adapter.corrupt_live_path=path
            result=verify_live(c,adapter.fetch,identifier,self.at)
            self.assertFalse(result['ok'])
            self.assertTrue(result['errors'])
        adapter.corrupt_live_path=None
        adapter.missing_live_path=f'revisions/{self.f.first}/README.html'
        result=verify_live(c,adapter.fetch,identifier,self.at)
        self.assertFalse(result['ok'])
        self.assertIn(404,[r['status'] for r in result['responses']])

    def test_B18_controlled_retry_exact_archive(self):
        run = self.approved(); self.assertTrue(run.archive(self.at))
        adapter=MockDeployment(); adapter.fail=True
        self.assertFalse(run.deploy(adapter,self.at))
        adapter.fail=False
        with self.assertRaises(Invalid):run.deploy(adapter,self.at)
        self.assertTrue(run.deploy(adapter,self.at,self.gate))
        self.assertEqual(adapter.attempted_archives,[run.candidate.archive,run.candidate.archive])
        self.assertEqual(run.state,'live-verified')

    def test_B19_unresolved_release_blocks_next(self):
        run = self.approved(); self.assertTrue(run.archive(self.at))
        adapter=MockDeployment(); adapter.fail=True
        self.assertFalse(run.deploy(adapter,self.at))
        with self.assertRaisesRegex(Invalid,'unresolved'):
            self.continuation(run)

    def test_B20_validation_and_workflow_boundaries(self):
        root=SCRIPTS.parent/'.github/workflows'
        validation=json.loads((root/'validate-publication.yml').read_text())
        publication=json.loads((root/'publish-framework.yml').read_text())
        self.assertEqual(set(validation['on']),{'push','pull_request'})
        self.assertEqual(validation['permissions'],{'contents':'read'})
        self.assertEqual(set(publication['on']),{'workflow_dispatch'})
        self.assertFalse(publication['concurrency']['cancel-in-progress'])
        for name,job in publication['jobs'].items():
            if name!='prepare':self.assertIn('false &&',job['if'])
            for step in job['steps']:
                self.assertNotIn('${{ inputs.',step.get('run',''))
                if 'uses' in step:self.assertRegex(step['uses'],r'@[0-9a-f]{40}$')
        text=(root/'validate-publication.yml').read_text()+(root/'publish-framework.yml').read_text()
        self.assertNotIn('pull_request_target',text)
        self.assertNotIn('secrets.',text)
        self.assertNotIn('gh release create',text)
        self.assertNotIn('wrangler deploy',text)

    def test_B21_untrusted_ref_and_malformed_input(self):
        c=self.f.context
        for context in (WorkflowContext(c.repository,'refs/heads/evil',c.event,c.builder_commit),
                        WorkflowContext('other/repository',c.ref,c.event,c.builder_commit),
                        WorkflowContext(c.repository,c.ref,'push',c.builder_commit)):
            with self.assertRaises(Invalid):validate_context(self.f.policy,context)
        repo='robertrongen/human-ai-collaboration-framework'
        for value in ('main','$(malicious)','a'*39):
            with self.assertRaises(Invalid):
                validate_request(repo,'refs/heads/main','workflow_dispatch',repo+'/.github/workflows/publish-framework.yml@refs/heads/main',
                                 value,'a'*64,'mock://framework-retrieval')

    def test_B22_stale_concurrent_candidate_rechecks_checkpoint(self):
        c1,c2=self.candidate(),self.candidate()
        run1,run2=self.approved(c1),self.approved(c2)
        self.assertTrue(run1.archive(self.at))
        with self.assertRaisesRegex(Invalid,'checkpoint changed'):
            run2.archive(self.at)
        self.assertEqual(len(self.store.records),1)

    def test_B23_historical_executable_data_not_executed(self):
        cp=self.store.snapshot()
        c=self.f.prepare(cp,source=self.f.second)
        self.assertNotIn('evil.py',archive_files(c.archive))
        self.assertFalse((self.f.repo/'executed.txt').exists())
        self.assertEqual(c.evidence['builder_commit'],self.f.builder)
        self.assertNotEqual(c.evidence['source_commit'],self.f.builder)

    def test_B24_successful_cumulative_end_to_end(self):
        first=self.published()
        c=self.continuation(first)
        run=PublicationRun(self.f.repo,self.f.policy,c,self.store)
        at='2000-01-02T00:01:00Z'
        run.approve(simulated_approval(c,at),self.gate,at)
        self.assertTrue(run.archive(at));self.assertTrue(run.deploy(MockDeployment(),at))
        self.assertEqual(run.state,'live-verified')
        self.assertEqual(len(self.store.snapshot()['history']),2)
        expected=archive_files(first.candidate.archive)
        actual=archive_files(c.archive)
        for name,data in expected.items():
            if name.startswith('revisions/'):self.assertEqual(actual[name],data)
        self.assertTrue(run.live_result['ok'])
        self.assertEqual(len(run.live_result['historical_releases']),2)
        self.assertTrue(all('cf-cache-status' in r['cache'] for r in run.live_result['responses']))

    def test_expired_approval_and_missing_gate(self):
        c=self.candidate()
        run=PublicationRun(self.f.repo,self.f.policy,c,self.store)
        approval=simulated_approval(c,self.at)
        with self.assertRaises(Invalid):run.approve(approval,Gate('simulation',False,'synthetic-reviewer'),self.at)
        with self.assertRaises(Invalid):run.approve(approval,self.gate,'2000-01-03T00:00:00Z')

    def test_immutable_protection_and_invalid_transition(self):
        run=self.approved()
        self.store.immutable_enabled=False
        self.assertFalse(run.archive(self.at))
        with self.assertRaises(Invalid):run.transition('live-verified',self.at)

    def test_uncertain_live_state_blocks_continuation_and_retries(self):
        run=self.approved();self.assertTrue(run.archive(self.at))
        adapter=MockDeployment();adapter.corrupt_live_path='revision.json'
        self.assertFalse(run.deploy(adapter,self.at))
        self.assertEqual(run.state,'uncertain-deployment')
        with self.assertRaises(Invalid):self.continuation(run)
        adapter.corrupt_live_path=None
        self.assertTrue(run.deploy(adapter,self.at,self.gate))


if __name__=='__main__':
    unittest.main()
