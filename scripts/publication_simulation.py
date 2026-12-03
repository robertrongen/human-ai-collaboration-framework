"""Synthetic source history and explicit simulated release metadata; never remote writes."""
from dataclasses import asdict
import os
from pathlib import Path
import subprocess
from publication_common import encode, require
from publication_release import (Gate, MockDeployment, MockReleases, Policy, PublicationRun, WorkflowContext,
    archive_files, empty_checkpoint, genesis_contract, prepare, simulated_approval, write_candidate)


class Fixture:
    def __init__(self, path):
        self.repo = Path(path)
        self.repo.mkdir()
        self.git('init', '-q')
        for key, value in (('user.name', 'Synthetic Publication Fixture'), ('user.email', 'fixture@example.invalid'),
                           ('core.autocrlf', 'false')):
            self.git('config', key, value)
        self.git('remote', 'add', 'origin', 'https://github.com/fixture/publication.git')
        (self.repo/'README.md').write_bytes(b'# Synthetic first\n\n- A fixture document.\n')
        (self.repo/'LICENSE').write_bytes(b'Synthetic test material only.\n')
        self.first = self.commit('first', '2000-01-01T00:00:00Z')
        (self.repo/'README.md').write_bytes(b'# Synthetic second\n\n> Safe retrieval fixture.\n\n1. Preserve history.\n2. Verify bytes.\n')
        (self.repo/'EXTRA.md').write_bytes(b'# Not authorized for publication\n')
        (self.repo/'evil.py').write_text("from pathlib import Path\nPath('executed.txt').write_text('UNSAFE')\nraise RuntimeError('historical code must not run')\n")
        (self.repo/'requirements.txt').write_text('never-install-this-historical-dependency==0.0.0\n')
        (self.repo/'.github/workflows').mkdir(parents=True)
        (self.repo/'.github/workflows/historical.yml').write_text('name: Never execute historical workflows\n')
        self.second = self.commit('second with inert historical code', '2000-01-02T00:00:00Z')
        (self.repo/'builder-identity.txt').write_text('Synthetic trust identity, not executable implementation.\n')
        self.builder = self.commit('synthetic trusted implementation identity', '2000-01-03T00:00:00Z')
        self.git('update-ref', 'refs/remotes/origin/main', self.builder)
        self.policy = Policy('simulation', 'fixture/publication', self.builder, ('LICENSE', 'README.md'), 'mock://framework-retrieval')
        self.context = WorkflowContext(self.policy.repository, 'refs/heads/main', 'workflow_dispatch', self.builder)

    def git(self, *args, env=None):
        return subprocess.check_output(['git', '-C', str(self.repo), *args], stderr=subprocess.PIPE, env=env).decode().strip()

    def commit(self, message, at):
        self.git('add', '.')
        env = {**os.environ, 'GIT_AUTHOR_DATE': at, 'GIT_COMMITTER_DATE': at}
        self.git('commit', '-qm', message, env=env)
        return self.git('rev-parse', 'HEAD')

    def registry(self, source, at, checkpoint):
        fields = ('id', 'source_commit', 'timestamp', 'documents', 'builder_commit')
        releases = [{key: r[key] for key in fields} for r in checkpoint['history']]
        releases.append({'id': source, 'source_commit': source, 'builder_commit': self.builder,
                         'documents': list(self.policy.documents), 'timestamp': at})
        return {'schema_version': 3, 'publication_type': 'synthetic-production-candidate',
                'source_repository': self.policy.repository, 'latest': source, 'releases': releases}

    def prepare(self, checkpoint, source=None, previous=None, at='2000-01-01T00:00:00Z', identity='synthetic-run-1', genesis=True):
        source = source or self.first
        authorization = genesis_contract(self.policy, checkpoint, source, identity) if genesis and checkpoint['status']=='empty' else None
        return prepare(self.repo, self.registry(source, at, checkpoint), self.policy, self.context,
                       checkpoint, previous, identity, at, authorization)


def simulate(output, fixture, preparation_id='synthetic-review'):
    output = Path(output)
    require(not output.exists(), 'Simulation output already exists')
    require(all(not p.is_symlink() and not p.is_junction() for p in output.absolute().parents), 'Unsafe simulation output')
    output.mkdir()
    initial = empty_checkpoint()
    store = MockReleases(initial)
    first = fixture.prepare(initial, identity=preparation_id+'-genesis')
    run1 = PublicationRun(fixture.repo, fixture.policy, first, store)
    gate = Gate('simulation', True, 'synthetic-reviewer')
    approval1 = simulated_approval(first, '2000-01-01T00:01:00Z')
    run1.approve(approval1, gate, '2000-01-01T00:01:00Z')
    require(run1.archive('2000-01-01T00:02:00Z'), 'Synthetic first archival failed')
    require(run1.deploy(MockDeployment(), '2000-01-01T00:03:00Z'), 'Synthetic first deployment failed')
    previous_checkpoint = store.snapshot()
    second = fixture.prepare(previous_checkpoint, fixture.second, first.archive,
                             '2000-01-02T00:00:00Z', preparation_id+'-continuation')
    write_candidate(second, output/'candidate')
    run2 = PublicationRun(fixture.repo, fixture.policy, second, store)
    approval2 = simulated_approval(second, '2000-01-02T00:01:00Z')
    run2.approve(approval2, gate, '2000-01-02T00:01:00Z')
    require(run2.archive('2000-01-02T00:02:00Z'), 'Synthetic continuation archival failed')
    deployer = MockDeployment()
    deployer.fail = True
    require(not run2.deploy(deployer, '2000-01-02T00:03:00Z'), 'Expected failure not observed')
    failure_state = run2.state
    deployer.fail = False
    require(run2.deploy(deployer, '2000-01-02T00:04:00Z', gate), 'Controlled retry failed')
    require(deployer.attempted_archives == [second.archive, second.archive], 'Retry substituted candidate bytes')
    for tag, record in store.records.items():
        folder = output/'mock-releases'/tag
        folder.mkdir(parents=True)
        for name, data in record['assets'].items():
            (folder/name).write_bytes(data)
        (folder/'SIMULATED-attestation.json').write_bytes(encode(record['attestation']))
    result = {'mode': 'simulation', 'human_authorization_verified': False, 'real_publication_performed': False,
        'policy': asdict(fixture.policy), 'context': asdict(fixture.context), 'initial_checkpoint': initial,
        'previous_checkpoint': previous_checkpoint, 'final_checkpoint': store.snapshot(),
        'genesis_events': run1.events, 'continuation_events': run2.events,
        'failed_state_before_retry': failure_state, 'final_state': run2.state,
        'identical_retry_bytes': True, 'approval': approval2,
        'historical_code_executed': (fixture.repo/'executed.txt').exists()}
    require(not result['historical_code_executed'], 'Historical code was executed')
    (output/'state-evidence.json').write_bytes(encode(result))
    (output/'live-evidence.json').write_bytes(encode(run2.live_result))
    e = second.evidence
    summary = '# SIMULATION ONLY — no production approval or publication\n\n'
    for key in ('source_commit', 'builder_commit', 'documents', 'archive_sha256', 'expected_checkpoint', 'target', 'preparation_id'):
        summary += f'- {key}: `{e[key]}`\n'
    summary += '\nThe builder identity, reviewer, immutable release and attestation are synthetic.\n'
    (output/'review-summary.md').write_text(summary, encoding='utf-8')
    return result
