"""Controlled release contracts and in-memory external-service simulations.

There is intentionally no GitHub write or Cloudflare adapter in this module.
A simulation gate is not proof of human authorization. Production mutation fails.
"""
import copy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import runpy
import tempfile
import threading

from publication_archive import archive_files, extract_archive, make_archive
from publication_common import (Invalid, digest, encode, git, read_json, registry_from_manifest,
                                require, validate_allowlist, validate_registry)

HERE = Path(__file__).parent
build = runpy.run_path(str(HERE / 'build-publication.py'))['build']
verify = runpy.run_path(str(HERE / 'verify-publication.py'))['verify']
AUTHORITATIVE_REPOSITORY = 'robertrongen/human-ai-collaboration-framework'
PRODUCTION_DOCUMENTS = sorted(['README.md', 'LICENSE', 'framework/core.md', 'framework/practices.md',
                               'framework/methodology.md', 'framework/resources.md'])
PRODUCTION_ENABLED = False
ASSETS = {'hacf-publication.zip', 'hacf-publication.zip.sha256', 'revision.json', 'release-evidence.json'}


def instant(value):
    require(isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value),
            'Expected explicit UTC timestamp')
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def sha(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{40}', value), 'Expected full commit SHA')
    return value


def hash_value(value):
    require(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value), 'Expected SHA-256 digest')
    return value


def checkpoint_digest(value):
    validate_checkpoint(value)
    return digest(encode(value))


def empty_checkpoint(mode='simulation'):
    return {'schema_version': 1, 'mode': mode, 'status': 'empty', 'latest': None,
            'archive_sha256': None, 'manifest_sha256': None, 'history': []}


def validate_checkpoint(value):
    require(isinstance(value, dict) and set(value) == {'schema_version', 'mode', 'status', 'latest',
            'archive_sha256', 'manifest_sha256', 'history'}, 'Invalid trusted checkpoint schema')
    require(type(value['schema_version']) is int and value['schema_version'] == 1 and
            value['mode'] in ('simulation', 'production'), 'Invalid checkpoint mode/version')
    require(value['status'] in ('empty', 'pending', 'live-verified') and isinstance(value['history'], list),
            'Invalid checkpoint status/history')
    if value['status'] == 'empty':
        require(value['history'] == [] and all(value[k] is None for k in
                ('latest', 'archive_sha256', 'manifest_sha256')), 'Genesis checkpoint must explicitly be empty')
    else:
        sha(value['latest'])
        hash_value(value['archive_sha256'])
        hash_value(value['manifest_sha256'])
        ids = [r['id'] for r in value['history']]
        require(value['latest'] in ids and len(ids) == len(set(ids)), 'Inconsistent checkpoint inventory')
    return value


@dataclass(frozen=True)
class Policy:
    mode: str
    repository: str
    builder_commit: str
    documents: tuple
    target: str

    def __post_init__(self):
        require(self.mode in ('simulation', 'production'), 'Invalid policy mode')
        sha(self.builder_commit)
        require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', self.repository) is not None,
                'Invalid repository')
        validate_allowlist(list(self.documents))
        require(list(self.documents) == sorted(self.documents), 'Policy inventory must be sorted')
        require(isinstance(self.target, str), 'A target must be explicitly configured')
        if self.mode == 'production':
            require(self.repository == AUTHORITATIVE_REPOSITORY and list(self.documents) == PRODUCTION_DOCUMENTS,
                    'Production repository/scope is not authorized')
            require(self.target.startswith('cloudflare:') and 'UNCONFIGURED' not in self.target,
                    'Production target must be explicitly configured')
        else:
            require(self.repository != AUTHORITATIVE_REPOSITORY and self.target.startswith('mock://'),
                    'Synthetic simulation requires a fixture repository and mock target')


@dataclass(frozen=True)
class WorkflowContext:
    repository: str
    ref: str
    event: str
    builder_commit: str


def validate_context(policy, context):
    require(context.repository == policy.repository and context.ref == 'refs/heads/main' and
            context.event == 'workflow_dispatch' and context.builder_commit == policy.builder_commit,
            'Untrusted workflow repository/ref/event/builder')


def validate_source(repo, source_commit, policy):
    sha(source_commit)
    require(git(repo, 'config', '--get', 'remote.origin.url').decode().strip() ==
            f'https://github.com/{policy.repository}.git', 'Source checkout repository does not match policy')
    require(git(repo, 'cat-file', '-t', source_commit).strip() == b'commit', 'Unavailable source commit')
    git(repo, 'merge-base', '--is-ancestor', source_commit, 'refs/remotes/origin/main')
    require(git(repo, 'cat-file', '-t', policy.builder_commit).strip() == b'commit', 'Builder revision is not a commit')


def verify_zip(repo, data, registry, previous=None):
    paths = next(r['documents'] for r in registry['releases'] if r['id'] == registry['latest'])
    with tempfile.TemporaryDirectory(prefix='publication-zip-verify-') as tmp:
        root = Path(tmp)
        package = extract_archive(data, root/'package')
        prior = extract_archive(previous, root/'previous') if previous is not None else None
        return verify(repo, package, paths, registry, prior)


def validate_history(repo, policy, checkpoint, previous):
    validate_checkpoint(checkpoint)
    require(checkpoint['mode'] == policy.mode, 'Checkpoint mode mismatch')
    require(checkpoint['status'] in ('empty', 'live-verified'), 'Previous publication is unresolved; reconcile first')
    if checkpoint['status'] == 'empty':
        require(previous is None, 'Unexpected archive for explicit genesis')
        return []
    require(previous is not None, 'Continuation requires the complete previous archive')
    require(digest(previous) == checkpoint['archive_sha256'], 'Previous archive digest mismatch')
    files = archive_files(previous)
    require(digest(files['revision.json']) == checkpoint['manifest_sha256'], 'Previous manifest digest mismatch')
    manifest = json.loads(files['revision.json'])
    require(manifest['latest'] == checkpoint['latest'] and manifest['releases'] == checkpoint['history'],
            'Previous archive differs from trusted release identity/inventory')
    require(manifest['source_repository'] == policy.repository and manifest['publication_type'] ==
            ('production-candidate' if policy.mode == 'production' else 'synthetic-production-candidate'),
            'Historical repository/publication type mismatch')
    verify_zip(repo, previous, registry_from_manifest(manifest))
    return manifest['releases']


@dataclass
class Candidate:
    archive: bytes
    registry: dict
    evidence: dict
    checkpoint: dict
    previous: bytes | None


def genesis_contract(policy, checkpoint, source_commit, preparation_id):
    return {'decision': 'authorize-genesis', 'mode': policy.mode, 'repository': policy.repository,
            'target': policy.target, 'source_commit': source_commit,
            'expected_checkpoint': checkpoint_digest(checkpoint), 'preparation_id': preparation_id}


def prepare(repo, registry, policy, context, checkpoint, previous, preparation_id, prepared_at, genesis=None):
    validate_context(policy, context)
    registry = validate_registry(copy.deepcopy(registry))
    require(registry['schema_version'] == 3 and registry['publication_type'] ==
            ('production-candidate' if policy.mode == 'production' else 'synthetic-production-candidate'),
            'Release contract requires schema 3 with explicit execution mode')
    require(registry['source_repository'] == policy.repository, 'Unauthorized source repository')
    require(isinstance(preparation_id, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,120}', preparation_id),
            'Invalid preparation identifier')
    prepared = instant(prepared_at)
    history = validate_history(repo, policy, checkpoint, previous)
    old = {r['id']: r for r in history}
    new = [r for r in registry['releases'] if r['id'] not in old]
    require(len(new) == 1 and len(registry['releases']) == len(history)+1, 'Exactly one new revision required')
    latest = new[0]
    require(registry['latest'] == latest['id'], 'Explicit latest must designate the new production revision')
    require(latest['documents'] == list(policy.documents), 'Unapproved new document inventory')
    require(latest['builder_commit'] == policy.builder_commit and latest['timestamp'] == prepared_at,
            'New release builder/preparation time mismatch')
    validate_source(repo, latest['source_commit'], policy)
    if not history:
        require(genesis == genesis_contract(policy, checkpoint, latest['source_commit'], preparation_id),
                'Explicit genesis authorization for the empty trusted history is required')
    for r in registry['releases']:
        if r['id'] in old:
            require(all(old[r['id']][key] == value for key, value in r.items()), 'Historical metadata/inventory mutation')
    with tempfile.TemporaryDirectory(prefix='publication-prepare-') as tmp:
        root = Path(tmp)
        prior = extract_archive(previous, root/'previous') if previous is not None else None
        build(repo, list(policy.documents), registry, root/'package', prior)
        archive = make_archive(root/'package')
    manifest = verify_zip(repo, archive, registry, previous)
    evidence = {'schema_version': 1, 'mode': policy.mode, 'source_repository': policy.repository,
                'source_commit': latest['source_commit'], 'builder_commit': policy.builder_commit,
                'documents': list(policy.documents), 'archive_sha256': digest(archive),
                'manifest_sha256': digest(archive_files(archive)['revision.json']),
                'expected_checkpoint': checkpoint_digest(checkpoint), 'target': policy.target,
                'preparation_id': preparation_id, 'prepared_at': prepared_at,
                'approval_deadline': (prepared+timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'tag': 'publication-'+latest['source_commit'], 'genesis_authorized': not bool(history)}
    require(manifest['releases'][:-1] == history or
            all(next(r for r in manifest['releases'] if r['id'] == oldr['id']) == oldr for oldr in history),
            'Historical artifacts/metadata changed')
    return Candidate(archive, registry, evidence, copy.deepcopy(checkpoint), previous)


def validate_candidate(repo, policy, candidate):
    evidence = candidate.evidence
    require(digest(candidate.archive) == evidence['archive_sha256'], 'Candidate archive changed')
    require(checkpoint_digest(candidate.checkpoint) == evidence['expected_checkpoint'], 'Candidate checkpoint changed')
    require(evidence['mode'] == policy.mode and evidence['source_repository'] == policy.repository and
            evidence['builder_commit'] == policy.builder_commit and evidence['target'] == policy.target and
            evidence['documents'] == list(policy.documents), 'Candidate policy/builder/target mismatch')
    history = validate_history(repo, policy, candidate.checkpoint, candidate.previous)
    registry = validate_registry(copy.deepcopy(candidate.registry))
    require(registry['source_repository'] == policy.repository and registry['publication_type'] ==
            ('production-candidate' if policy.mode == 'production' else 'synthetic-production-candidate'),
            'Candidate registry identity mismatch')
    expected_ids = {r['id'] for r in history} | {evidence['source_commit']}
    require({r['id'] for r in registry['releases']} == expected_ids and
            len(registry['releases']) == len(history)+1 and registry['latest'] == evidence['source_commit'],
            'Unexpected additional/missing release revisions')
    latest = next(r for r in registry['releases'] if r['id'] == registry['latest'])
    require(latest['documents'] == evidence['documents'] and latest['builder_commit'] == evidence['builder_commit'] and
            latest['timestamp'] == evidence['prepared_at'] and evidence['tag'] == 'publication-'+latest['id'],
            'Candidate metadata binding mismatch')
    validate_source(repo, latest['source_commit'], policy)
    manifest = verify_zip(repo, candidate.archive, registry, candidate.previous)
    require(digest(archive_files(candidate.archive)['revision.json']) == evidence['manifest_sha256'],
            'Candidate manifest changed')
    return manifest


def write_candidate(candidate, output):
    output = Path(output)
    require(not output.exists(), 'Candidate asset destination already exists')
    require(all(not p.is_symlink() and not p.is_junction() for p in output.absolute().parents), 'Unsafe candidate destination')
    output.mkdir()
    assets = {'hacf-publication.zip': candidate.archive,
              'hacf-publication.zip.sha256': (candidate.evidence['archive_sha256']+'  hacf-publication.zip\n').encode(),
              'revision.json': archive_files(candidate.archive)['revision.json'],
              'release-evidence.json': encode({'candidate': candidate.evidence, 'state': 'prepared',
                                               'human_authorization_verified': False})}
    for name, value in assets.items():
        with (output/name).open('xb') as stream:
            stream.write(value)


@dataclass(frozen=True)
class Gate:
    mode: str
    authorized: bool
    reviewer: str


def simulated_approval(candidate, approved_at, decision='approved'):
    return {'mode': 'simulation', 'decision': decision, 'candidate': copy.deepcopy(candidate.evidence),
            'approved_at': approved_at}


def validate_approval(policy, candidate, approval, gate, now):
    require(policy.mode == 'simulation' and not PRODUCTION_ENABLED,
            'Production operations are disabled; no protected-environment adapter exists')
    require(isinstance(gate, Gate) and gate.mode == 'simulation' and gate.authorized is True and
            gate.reviewer.startswith('synthetic-'), 'Explicit simulated approval gate required')
    require(isinstance(approval, dict) and set(approval) == {'mode', 'decision', 'candidate', 'approved_at'} and
            approval['mode'] == 'simulation' and approval['decision'] == 'approved', 'Approval absent or rejected')
    require(approval['candidate'] == candidate.evidence, 'Approval binding differs from candidate')
    require(instant(candidate.evidence['prepared_at']) <= instant(approval['approved_at']) <= instant(now) <=
            instant(candidate.evidence['approval_deadline']), 'Stale or invalid approval time')


class MockReleases:
    """Separately trusted mock checkpoint and immutable mock assets; never a remote client."""
    def __init__(self, checkpoint):
        self.checkpoint = copy.deepcopy(validate_checkpoint(checkpoint))
        self.records = {}
        self.lock = threading.Lock()
        self.immutable_enabled = True
        self.attestations_enabled = True
        self.fail_archive = False
        self.corrupt_download = False

    def snapshot(self):
        with self.lock:
            return copy.deepcopy(self.checkpoint)

    def create(self, candidate, approval):
        require(self.immutable_enabled and self.attestations_enabled, 'Immutable release/attestation protection required')
        require(not self.fail_archive, 'Simulated archive failure')
        tag = candidate.evidence['tag']
        require(tag not in self.records, 'Immutable release already exists; no replacement supported')
        files = archive_files(candidate.archive)
        self.records[tag] = {'immutable': True, 'tag_commit': candidate.evidence['source_commit'],
            'assets': {'hacf-publication.zip': candidate.archive,
                       'hacf-publication.zip.sha256': (digest(candidate.archive)+'  hacf-publication.zip\n').encode(),
                       'revision.json': files['revision.json'],
                       'release-evidence.json': encode({'candidate': candidate.evidence, 'approval': approval,
                           'authorization_mechanism': 'SIMULATED gate, not verified human approval'})},
            'attestation': {'kind': 'SIMULATED-release-attestation', 'sha256': digest(candidate.archive),
                            'tag': tag, 'source_commit': candidate.evidence['source_commit']}}

    def download(self, tag):
        record = copy.deepcopy(self.records[tag])
        if self.corrupt_download:
            record['assets']['hacf-publication.zip'] += b'corrupt'
        return record


def verify_archived(candidate, record, approval):
    require(record['immutable'] is True and record['tag_commit'] == candidate.evidence['source_commit'],
            'Immutable release protection/tag source identity mismatch')
    require(set(record['assets']) == ASSETS, 'Release asset inventory mismatch')
    require(record['assets']['hacf-publication.zip'] == candidate.archive and
            record['assets']['hacf-publication.zip.sha256'] == (digest(candidate.archive)+'  hacf-publication.zip\n').encode() and
            record['assets']['revision.json'] == archive_files(candidate.archive)['revision.json'],
            'Archived asset bytes/digests differ from approved candidate')
    expected_evidence = {'candidate': candidate.evidence, 'approval': approval,
                         'authorization_mechanism': 'SIMULATED gate, not verified human approval'}
    require(record['assets']['release-evidence.json'] == encode(expected_evidence),
            'Archived release evidence mismatch')
    require(record['attestation'] == {'kind': 'SIMULATED-release-attestation', 'sha256': digest(candidate.archive),
            'tag': candidate.evidence['tag'], 'source_commit': candidate.evidence['source_commit']},
            'Simulated release attestation failed verification')


@dataclass(frozen=True)
class HTTPResponse:
    status: int
    body: bytes
    headers: dict


def verify_live(candidate, fetch, deployment_id, observed_at):
    instant(observed_at)
    require(isinstance(deployment_id, str) and deployment_id, 'Missing deployment identifier')
    expected = archive_files(candidate.archive)
    manifest = json.loads(expected['revision.json'])
    observations, errors = [], []
    for path in ['revision.json'] + sorted(set(expected)-{'revision.json'}):
        try:
            response = fetch(path)
            headers = {k.lower(): v for k, v in response.headers.items()}
            observation = {'path': path, 'status': response.status, 'sha256': digest(response.body),
                'cache': {key: headers.get(key) for key in ('cache-control', 'age', 'etag', 'last-modified',
                                                          'cf-cache-status', 'date', 'content-type')}}
            observations.append(observation)
            require(response.status == 200 and response.body == expected[path], f'Live response mismatch: {path}')
            if path == 'revision.json':
                live = json.loads(response.body)
                require(live['latest'] == manifest['latest'] and live['releases'] == manifest['releases'],
                        'Live latest/history inventory mismatch')
        except (Invalid, ValueError, OSError, KeyError) as exc:
            errors.append(str(exc))
    return {'mode': candidate.evidence['mode'], 'ok': not errors, 'deployment_id': deployment_id,
            'observed_at': observed_at, 'expected_latest': manifest['latest'],
            'historical_releases': [r['id'] for r in manifest['releases']],
            'responses': observations, 'errors': errors}


class MockDeployment:
    def __init__(self):
        self.fail = False
        self.corrupt_live_path = None
        self.missing_live_path = None
        self.attempted_archives = []
        self.responses = {}

    def deploy(self, archive):
        self.attempted_archives.append(archive)
        require(not self.fail, 'Simulated deployment failure')
        self.responses = {p: HTTPResponse(200, data, {'Cache-Control': 'no-cache', 'Age': '0',
                          'ETag': digest(data), 'CF-Cache-Status': 'DYNAMIC'}) for p, data in archive_files(archive).items()}
        return f'synthetic-deployment-{len(self.attempted_archives)}'

    def fetch(self, path):
        if path == self.missing_live_path:
            return HTTPResponse(404, b'missing', {})
        response = self.responses[path]
        if path == self.corrupt_live_path:
            return HTTPResponse(200, b'wrong live bytes', response.headers)
        return response


TRANSITIONS = {'prepared': {'approved'}, 'approved': {'archived', 'archive-failed', 'archive-unverified'},
    'archived': {'deployment-attempted'}, 'deployment-attempted': {'deployed', 'failed-deployment'},
    'deployed': {'live-verified', 'uncertain-deployment'},
    'failed-deployment': {'deployment-attempted'}, 'uncertain-deployment': {'deployment-attempted'}}


class PublicationRun:
    def __init__(self, repo, policy, candidate, store):
        self.repo, self.policy, self.candidate, self.store = repo, policy, candidate, store
        self.state, self.events, self.approval, self.live_result = 'prepared', [], None, None

    def transition(self, state, at):
        instant(at)
        require(state in TRANSITIONS.get(self.state, set()), f'Invalid transition: {self.state} -> {state}')
        self.events.append({'from': self.state, 'to': state, 'at': at, 'mode': 'simulation'})
        self.state = state

    def approve(self, approval, gate, now):
        validate_approval(self.policy, self.candidate, approval, gate, now)
        validate_candidate(self.repo, self.policy, self.candidate)
        self.transition('approved', now)
        self.approval = copy.deepcopy(approval)

    def archive(self, now):
        require(self.state == 'approved', 'Archive requires an approved candidate')
        # Approval expiry is checked again after any time spent waiting for archival.
        validate_approval(self.policy, self.candidate, self.approval, Gate('simulation', True, 'synthetic-archiver'), now)
        with self.store.lock:
            require(checkpoint_digest(self.store.checkpoint) == self.candidate.evidence['expected_checkpoint'],
                    'Stale candidate/approval: previous checkpoint changed')
            manifest = validate_candidate(self.repo, self.policy, self.candidate)
            # Reserve the checkpoint even for an uncertain external archival outcome.
            self.store.checkpoint = {'schema_version': 1, 'mode': 'simulation', 'status': 'pending',
                'latest': manifest['latest'], 'archive_sha256': digest(self.candidate.archive),
                'manifest_sha256': self.candidate.evidence['manifest_sha256'], 'history': manifest['releases']}
            try:
                self.store.create(self.candidate, self.approval)
            except Invalid:
                self.transition('archive-failed', now)
                return False
            try:
                verify_archived(self.candidate, self.store.download(self.candidate.evidence['tag']), self.approval)
            except (Invalid, ValueError, KeyError):
                self.transition('archive-unverified', now)
                return False
            self.transition('archived', now)
            return True

    def deploy(self, adapter, now, retry_gate=None):
        require(self.state in ('archived', 'failed-deployment', 'uncertain-deployment'), 'Deployment requires verified archived state')
        if self.state != 'archived':
            require(isinstance(retry_gate, Gate) and retry_gate.mode == 'simulation' and retry_gate.authorized and
                    retry_gate.reviewer.startswith('synthetic-'), 'Explicit controlled retry decision required')
        checkpoint = self.store.snapshot()
        require(checkpoint['status'] == 'pending' and checkpoint['archive_sha256'] == digest(self.candidate.archive) and
                checkpoint['latest'] == self.candidate.evidence['source_commit'], 'Retry/deployment checkpoint identity mismatch')
        record = self.store.download(self.candidate.evidence['tag'])
        verify_archived(self.candidate, record, self.approval)
        archive = record['assets']['hacf-publication.zip']  # exact archived bytes; never calls build
        self.transition('deployment-attempted', now)
        try:
            deployment_id = adapter.deploy(archive)
        except (Invalid, OSError):
            self.transition('failed-deployment', now)
            return False
        self.transition('deployed', now)
        self.live_result = verify_live(self.candidate, adapter.fetch, deployment_id, now)
        if not self.live_result['ok']:
            self.transition('uncertain-deployment', now)
            return False
        self.transition('live-verified', now)
        with self.store.lock:
            require(checkpoint_digest(self.store.checkpoint) == checkpoint_digest(checkpoint), 'Checkpoint changed during live verification')
            self.store.checkpoint['status'] = 'live-verified'
        return True
