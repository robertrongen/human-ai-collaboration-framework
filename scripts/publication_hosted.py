"""Read-only GitHub source, artifact and native environment-gate observations.

No credentials are discovered/configured here. Tokens are supplied by the existing
runtime. GitHub reviews do not expose review time or attempt: publication accepts
only a new first-attempt dispatch, and expiry conservatively starts at preparation
completion. An asserted JSON approval is never an authority input.
"""
import base64
from datetime import timedelta
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import quote, unquote

from publication_archive import archive_files
from publication_common import CURRENT_REPOSITORY, digest, git, require
from publication_http import HTTPFailure, SafeHTTP
from publication_latest import WORKFLOW, _hex, _time, binding_digest, resolve_main

ROOT = '/repos/' + CURRENT_REPOSITORY
PREPARE_JOB = 'Prepare exact latest-main candidate'
PUBLISH_JOB = 'Approve and publish exact candidate'


class GitHubClient:
    def __init__(self, token, http=None):
        require(isinstance(token, str) and token and not any(c.isspace() for c in token),
                'Existing runtime GitHub token required')
        self.token = token
        self.http = http or SafeHTTP('api.github.com')
        require(getattr(self.http, 'host', None) == 'api.github.com', 'GitHub token requires the fixed GitHub API host')

    def get(self, path):
        require(path.startswith(ROOT + '/') or path == ROOT, 'Only the canonical repository may be read')
        require(not any(part in ('.', '..') for part in unquote(path.split('?', 1)[0]).split('/')),
                'Canonical repository API paths cannot traverse')
        return self.http.json_request('GET', path, headers={
            'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + self.token,
            'X-GitHub-Api-Version': '2022-11-28'})


def uploaded_artifact(client, artifact_id, attempts=6, delay=2.0, sleep=time.sleep):
    """Read same-run artifact metadata just after upload.

    Hosted run 47161623091 observed HTTPS 404 within a second of a finalized upload.
    Only 404 is retried, a bounded number of times; callers still verify identity.
    """
    require(type(artifact_id) is int and artifact_id > 0, 'Pinned positive artifact ID required')
    for attempt in range(attempts):
        try:
            return client.get(ROOT + '/actions/artifacts/' + str(artifact_id))
        except HTTPFailure as exc:
            if exc.status != 404 or attempt == attempts - 1:
                raise
        sleep(delay)


def _repository(client):
    repo = client.get(ROOT)
    owner, name = CURRENT_REPOSITORY.split('/')
    require(repo.get('full_name') == CURRENT_REPOSITORY and repo.get('name') == name and
            repo.get('owner', {}).get('login') == owner and type(repo.get('id')) is int and repo['id'] > 0,
            'GitHub repository/owner identity differs')
    return repo


def authenticated_main(client):
    """Authenticated canonical repository and main-ref GETs; no local ref inference."""
    _repository(client)
    def read(request):
        require(request == {'method': 'GET', 'host': 'api.github.com',
                            'path': ROOT + '/git/ref/heads/main'}, 'Unexpected main request')
        response = client.get(request['path'])
        require(response.get('object', {}).get('url') == 'https://api.github.com' + ROOT +
                '/git/commits/' + str(response.get('object', {}).get('sha')), 'Unexpected main commit URL')
        return response
    return resolve_main(read)


def fetch_source_commit(repo, source_commit, token, runner=subprocess.run):
    """Fetch Git objects only; never checkout or execute source-selected code.

    The authorization header is ephemeral child-process configuration, never a
    command argument or persistent setting. No tags, local refs or FETCH_HEAD are
    written. The caller must pass the freshly authenticated selected main SHA.
    """
    _hex(source_commit, 40)
    require(isinstance(token, str) and token and not any(c.isspace() for c in token), 'Runtime token required')
    require(git(repo, 'config', '--get', 'remote.origin.url').decode().strip() ==
            'https://github.com/' + CURRENT_REPOSITORY + '.git', 'Unexpected source origin')
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(('GIT_CONFIG_', 'GIT_TRACE')) and
                   key not in ('GIT_ASKPASS', 'SSH_ASKPASS', 'GIT_CURL_VERBOSE')}
    basic = base64.b64encode(('x-access-token:' + token).encode()).decode('ascii')
    environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
        GIT_CONFIG_COUNT='4', GIT_CONFIG_KEY_0='http.https://github.com/.extraheader', GIT_CONFIG_VALUE_0='',
        GIT_CONFIG_KEY_1='http.https://github.com/.extraheader', GIT_CONFIG_VALUE_1='AUTHORIZATION: basic ' + basic,
        GIT_CONFIG_KEY_2='credential.helper', GIT_CONFIG_VALUE_2='',
        GIT_CONFIG_KEY_3='http.followRedirects', GIT_CONFIG_VALUE_3='false')
    command = ['git', '--no-replace-objects', '-C', str(Path(repo)), 'fetch', '--no-tags',
        '--no-write-fetch-head', '--no-auto-maintenance', '--recurse-submodules=no',
        'https://github.com/' + CURRENT_REPOSITORY + '.git', source_commit]
    result = runner(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    require(result.returncode == 0, 'Authenticated exact-source Git fetch failed')
    require(git(repo, 'cat-file', '-t', source_commit).strip() == b'commit', 'Fetched source is not a commit')
    return source_commit


def _run(client, context):
    require(context.get('repository') == CURRENT_REPOSITORY and context.get('ref') == 'refs/heads/main' and
            context.get('event') == 'workflow_dispatch' and context.get('workflow_path') == WORKFLOW,
            'Hosted context must be canonical trusted-main manual dispatch')
    _hex(context.get('workflow_commit'), 40)
    _hex(context.get('workflow_sha256'), 64)
    require(type(context.get('run_id')) is int and context['run_id'] > 0 and
            type(context.get('run_attempt')) is int and context['run_attempt'] == 1,
            'Publication requires a NEW first-attempt dispatch; review history cannot authenticate reruns')
    repo = _repository(client)
    run = client.get(ROOT + '/actions/runs/' + str(context['run_id']))
    require(run.get('id') == context['run_id'] and run.get('run_attempt') == 1 and
            run.get('event') == 'workflow_dispatch' and run.get('path') == WORKFLOW and
            run.get('head_branch') == 'main' and run.get('head_sha') == context['workflow_commit'] and
            run.get('repository', {}).get('id') == repo['id'] and
            run.get('repository', {}).get('full_name') == CURRENT_REPOSITORY and
            run.get('head_repository', {}).get('id') == repo['id'] and
            run.get('head_repository', {}).get('full_name') == CURRENT_REPOSITORY and
            run.get('actor', {}).get('login') == context.get('trigger_actor'), 'Hosted workflow run identity differs')
    return run, repo


def _workflow(client, context):
    response = client.get(ROOT + '/contents/' + WORKFLOW + '?ref=' + context['workflow_commit'])
    require(response.get('type') == 'file' and response.get('path') == WORKFLOW and
            response.get('encoding') == 'base64', 'Workflow is not the expected Git file')
    data = base64.b64decode(response.get('content', '').replace('\n', ''), validate=True)
    require(digest(data) == context['workflow_sha256'], 'Workflow bytes differ from bound builder')
    workflow = json.loads(data)
    require(workflow.get('permissions') == {'contents': 'read', 'actions': 'read', 'deployments': 'read'},
            'Trusted workflow must declare explicit read-only GitHub permissions')
    for job in workflow.get('jobs', {}).values():
        require(not any(value == 'write' for value in job.get('permissions', {}).values()),
                'Privileged workflow requests repository write permission')
        for step in job.get('steps', []):
            if 'uses' in step:
                require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}', step['uses']),
                        'Workflow action must have an exact reviewed commit pin')
    return data, workflow


def verify_hosted_context(client, context, workflow_bytes=None):
    """Check canonical run and exact workflow file, plus enforced main protection.

    This implementation explicitly supports GitHub branch-protection responses;
    an unavailable/ruleset-only response is not silently treated as equivalent.
    """
    run, _repo = _run(client, context)
    data, _definition = _workflow(client, context)
    require(workflow_bytes is None or workflow_bytes == data, 'Local workflow differs from hosted trusted file')
    branch = client.get(ROOT + '/branches/main')
    require(branch.get('name') == 'main' and branch.get('protected') is True, 'Main is not protected')
    protection = client.get(ROOT + '/branches/main/protection')
    reviews = protection.get('required_pull_request_reviews') or {}
    bypass = reviews.get('bypass_pull_request_allowances') or {}
    require(protection.get('enforce_admins', {}).get('enabled') is True and
            reviews.get('required_approving_review_count', 0) >= 1 and
            reviews.get('dismiss_stale_reviews') is True and
            all(not bypass.get(key) for key in ('users', 'teams', 'apps')) and
            protection.get('allow_force_pushes', {}).get('enabled') is False and
            protection.get('allow_deletions', {}).get('enabled') is False,
            'Trusted-main review/admin/force-push/deletion protections are not established')
    return run


def _jobs(client, context):
    response = client.get(ROOT + '/actions/runs/' + str(context['run_id']) + '/attempts/1/jobs?per_page=100')
    jobs = response.get('jobs')
    require(isinstance(jobs, list) and response.get('total_count') == len(jobs) and len(jobs) <= 100,
            'Incomplete or invalid current-attempt jobs response')
    require(all(job.get('run_id') == context['run_id'] and job.get('head_sha') == context['workflow_commit']
                and type(job.get('id')) is int and job['id'] > 0 for job in jobs), 'Foreign workflow job')
    require(len({job['id'] for job in jobs}) == len(jobs), 'Duplicate workflow job identity')
    return jobs


def verify_candidate_artifact(client, context, artifact_id, archive_bytes, manifest_bytes,
                              expected_archive_sha256, expected_manifest_sha256):
    """Verify same-run artifact metadata and separate inner package digests.

    Artifact ZIP transport integrity is returned separately for comparison to the
    trusted prepare-job upload output; it is not the publication ZIP checksum.
    """
    _run(client, context)
    require(type(artifact_id) is int and artifact_id > 0 and context.get('artifact_id', artifact_id) == artifact_id,
            'Pinned positive artifact ID required')
    artifact = uploaded_artifact(client, artifact_id)
    expected_name = 'latest-candidate-' + str(context['run_id']) + '-1'
    require(artifact.get('id') == artifact_id and artifact.get('name') == expected_name and
            artifact.get('expired') is False and
            artifact.get('url') == 'https://api.github.com' + ROOT + '/actions/artifacts/' + str(artifact_id),
            'Artifact ID/name/expiration differs')
    run = artifact.get('workflow_run', {})
    repo = _repository(client)
    require(run.get('id') == context['run_id'] and run.get('head_sha') == context['workflow_commit'] and
            run.get('head_branch') == 'main' and run.get('repository_id') == repo['id'] and
            run.get('head_repository_id') == repo['id'], 'Artifact is not from this canonical run/builder')
    _hex(expected_archive_sha256, 64)
    _hex(expected_manifest_sha256, 64)
    require(digest(archive_bytes) == expected_archive_sha256 and digest(manifest_bytes) == expected_manifest_sha256 and
            archive_files(archive_bytes).get('revision.json') == manifest_bytes, 'Transferred candidate bytes differ')
    transport = artifact.get('digest', '')
    require(isinstance(transport, str) and transport.startswith('sha256:'), 'Artifact transport digest is unavailable')
    _hex(transport[7:], 64)
    return {'artifact_id': artifact_id, 'artifact_name': expected_name, 'transport_sha256': transport[7:],
            'archive_sha256': expected_archive_sha256, 'manifest_sha256': expected_manifest_sha256,
            'created_at': artifact.get('created_at')}


def observe_native_approval(client, binding, expectedpolicy, context, now):
    """Observe an actual native gate; caller JSON cannot substitute review events.

    The API lacks review timestamps/attempts. A unique first-attempt gated job
    dependent on successful preparation binds the review to this candidate run.
    All native checks fail closed if the host does not expose required evidence.
    """
    run = verify_hosted_context(client, context)
    require(run.get('status') == 'in_progress' and binding['run'] == context,
            'Approval must be observed inside the bound in-progress native run')
    binding_digest(binding)
    required = {'environment', 'authorized_reviewers', 'prevent_self_review', 'approval_seconds'}
    require(required <= set(expectedpolicy) <= required | {'retry_attempts', 'retry_seconds'} and
            isinstance(expectedpolicy['environment'], str) and expectedpolicy['environment'] and
            isinstance(expectedpolicy['authorized_reviewers'], list) and expectedpolicy['authorized_reviewers'] and
            len(set(expectedpolicy['authorized_reviewers'])) == len(expectedpolicy['authorized_reviewers']) and
            all(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9-]{1,39}', value)
                for value in expectedpolicy['authorized_reviewers']) and
            type(expectedpolicy['prevent_self_review']) is bool and type(expectedpolicy['approval_seconds']) is int and
            expectedpolicy['approval_seconds'] > 0, 'Explicit human-approved native gate policy required')
    environment = expectedpolicy['environment']
    suffix = '/environments/' + quote(environment, safe='')
    actual = client.get(ROOT + suffix)
    require(actual.get('name') == environment and type(actual.get('id')) is int and actual['id'] > 0 and
            actual.get('can_admins_bypass') is False and
            actual.get('deployment_branch_policy') == {'protected_branches': False, 'custom_branch_policies': True},
            'Environment identity/bypass/main-only policy is not established')
    required_reviewers = [rule for rule in actual.get('protection_rules', []) if rule.get('type') == 'required_reviewers']
    require(len(required_reviewers) == 1 and
            required_reviewers[0].get('prevent_self_review') is expectedpolicy['prevent_self_review'],
            'Required human review/self-review policy differs')
    reviewers = required_reviewers[0].get('reviewers', [])
    require(all(item.get('type') == 'User' and type(item.get('reviewer', {}).get('id')) is int and
                item['reviewer']['id'] > 0 for item in reviewers), 'Only explicit individual human reviewers are supported')
    reviewer_ids = {item['reviewer'].get('login'): item['reviewer']['id'] for item in reviewers}
    require(len(reviewer_ids) == len(reviewers) and set(reviewer_ids) == set(expectedpolicy['authorized_reviewers']),
            'Configured reviewers differ from approved reviewer policy')
    branches = client.get(ROOT + suffix + '/deployment-branch-policies?per_page=100')
    policies = branches.get('branch_policies', [])
    require(branches.get('total_count') == 1 and len(policies) == 1 and
            policies[0].get('name') == 'main' and policies[0].get('type') == 'branch',
            'Environment must allow only the main branch, not tags or patterns')
    _data, workflow = _workflow(client, context)
    jobs_definition = workflow.get('jobs', {})
    gated = [(key, job) for key, job in jobs_definition.items() if 'environment' in job]
    require(len(gated) == 1 and gated[0][0] == 'publish' and
            gated[0][1].get('environment') == {'name': environment} and
            gated[0][1].get('name') == PUBLISH_JOB and gated[0][1].get('needs') == ['prepare'] and
            jobs_definition.get('prepare', {}).get('name') == PREPARE_JOB, 'Unexpected native gate/job dependency')
    jobs = _jobs(client, context)
    preparation = [job for job in jobs if job.get('name') == PREPARE_JOB]
    publication = [job for job in jobs if job.get('name') == PUBLISH_JOB]
    require(len(preparation) == len(publication) == 1 and preparation[0].get('status') == 'completed' and
            preparation[0].get('conclusion') == 'success' and publication[0].get('status') == 'in_progress' and
            publication[0].get('conclusion') is None, 'Current preparation/native gated job is not established')
    prepared = _time(preparation[0]['completed_at'])
    started = _time(publication[0]['started_at'])
    current = _time(now)
    require(_time(preparation[0]['started_at']) <= prepared <= started <= current,
            'Native job timestamps do not follow the preparation dependency')
    artifact_id = context.get('artifact_id')
    require(type(artifact_id) is int and artifact_id > 0, 'Native gate requires the pinned prepare artifact ID')
    artifact = client.get(ROOT + '/actions/artifacts/' + str(artifact_id))
    artifact_run = artifact.get('workflow_run', {})
    require(artifact.get('id') == artifact_id and artifact.get('expired') is False and
            artifact.get('name') == 'latest-candidate-' + str(context['run_id']) + '-1' and
            artifact_run.get('id') == context['run_id'] and artifact_run.get('head_sha') == context['workflow_commit'] and
            _time(preparation[0]['started_at']) <= _time(artifact['created_at']) <= prepared,
            'Native approval artifact is not from this successful preparation window')
    deadline = prepared + timedelta(seconds=expectedpolicy['approval_seconds'])
    require(current <= deadline, 'Native approval conservative validity window expired')
    history = client.get(ROOT + '/actions/runs/' + str(context['run_id']) + '/approvals')
    require(isinstance(history, list), 'Missing actual native review history')
    relevant = [review for review in history if any(env.get('id') == actual['id'] and env.get('name') == environment
                                                  for env in review.get('environments', []))]
    require(len(relevant) == 1 and relevant[0].get('state') == 'approved', 'Missing, rejected or ambiguous native human approval')
    reviewer = relevant[0].get('user', {})
    login = reviewer.get('login')
    require(reviewer.get('type') == 'User' and login in reviewer_ids and reviewer.get('id') == reviewer_ids[login] and
            (not expectedpolicy['prevent_self_review'] or login != context['trigger_actor']),
            'Native reviewer is unauthorized, automated or prohibited self-review')
    require(authenticated_main(client) == binding['source_commit'], 'Main advanced after preparation/approval')
    return {'mechanism': 'GITHUB-NATIVE-PROTECTED-ENVIRONMENT', 'binding_sha256': binding_digest(binding),
        'reviewer': login, 'reviewer_id': reviewer['id'], 'reviewed_at': None,
        'approved_at': preparation[0]['completed_at'], 'deadline': deadline.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'approval_time_basis': 'conservative-prepare-completed-lower-bound; API has no review timestamp',
        'gate_started_at': publication[0]['started_at'], 'environment_id': actual['id'],
        'run_id': context['run_id'], 'run_attempt': 1, 'job_id': publication[0]['id']}
