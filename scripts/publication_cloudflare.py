"""Latest-main Cloudflare execution contract; activation belongs to the controller.

Offline and HTTP transports share byte verification. Configured capability is not
human authority: the production controller must enforce all approval/policy guards.
"""
import base64
import copy
from dataclasses import dataclass
from datetime import date, datetime, timezone
import json
from pathlib import PurePosixPath
import re
import time
from urllib.parse import urlsplit
import uuid

from publication_archive import archive_files
from publication_common import (CURRENT_DOCUMENTS, Invalid, digest, encode,
                                require, validate_current_manifest)

DOCUMENTS = list(CURRENT_DOCUMENTS)
CSP = "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
CACHE = 'public, max-age=0, must-revalidate'
ASSET_CONFIG = {'html_handling': 'none', 'not_found_handling': 'none', 'run_worker_first': False}
FALLBACK_NAME = 'publication-fallback.js'
FALLBACK = b"export default { fetch() { return new Response('Not found', { status: 404 }); } };\n"
HEADERS = (f"/*\n  Cache-Control: {CACHE}\n  Content-Security-Policy: {CSP}\n"
           '  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n'
           '\n/*.md\n  Content-Type: text/markdown; charset=utf-8\n'
           '\n/*.html\n  Content-Type: text/html; charset=utf-8\n'
           '\n/LICENSE\n  Content-Type: text/plain; charset=utf-8\n'
           '\n/revision.json\n  Content-Type: application/json; charset=utf-8\n').encode()


def _json(data):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'Duplicate JSON key')
            value[key] = item
        return value
    return json.loads(data, object_pairs_hook=unique)


def _sha(value, length):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{' + str(length) + '}', value), 'Invalid digest')
    return value


def _configuration_digest(configuration, headers):
    return digest(encode({'configuration_sha256': digest(configuration), 'assets': ASSET_CONFIG,
        'modules': [{'name': '_headers', 'content_type': 'text/plain', 'sha256': digest(headers)},
                    {'name': FALLBACK_NAME, 'content_type': 'application/javascript+module', 'sha256': digest(FALLBACK)}]}))


def _config(config):
    require(isinstance(config, dict) and set(config) == {'schema_version', 'enabled', 'mode', 'target',
            'base_url', 'compatibility_date', 'toolchain_id'}, 'Unexpected Cloudflare configuration')
    require(type(config['schema_version']) is int and config['schema_version'] == 1 and
            ((config['enabled'] is False and config['mode'] == 'offline') or
             (config['enabled'] is True and config['mode'] == 'production')),
            'Invalid explicit Cloudflare execution mode')
    target = config['target']
    require(isinstance(target, dict) and set(target) == {'account_id', 'worker_name'}, 'Explicit account/Worker required')
    _sha(target['account_id'], 32)
    require(isinstance(target['worker_name'], str) and re.fullmatch('[a-z0-9][a-z0-9-]{0,62}', target['worker_name']),
            'Unsafe Worker name')
    parsed = urlsplit(config['base_url'])
    require(parsed.scheme == 'https' and parsed.hostname and parsed.username is None and parsed.password is None
            and parsed.path in ('', '/') and not parsed.query and not parsed.fragment and parsed.port in (None, 443),
            'Explicit root HTTPS retrieval endpoint required')
    require(isinstance(config['toolchain_id'], str) and re.fullmatch('[A-Za-z0-9_.:-]{1,100}', config['toolchain_id']),
            'Explicit toolchain identity required')
    require(isinstance(config['compatibility_date'], str) and re.fullmatch(
        r'\d{4}-\d{2}-\d{2}', config['compatibility_date']), 'Explicit YYYY-MM-DD compatibility date required')
    date.fromisoformat(config['compatibility_date'])
    return config


@dataclass(frozen=True)
class CloudflarePlan:
    archive: bytes
    archive_sha256: str
    manifest_sha256: str
    configuration: bytes
    headers: bytes
    configuration_sha256: str


def _files(plan):
    require(digest(plan.archive) == _sha(plan.archive_sha256, 64), 'Snapshot ZIP changed')
    config = _config(_json(plan.configuration))
    require(plan.headers == HEADERS and plan.configuration_sha256 == _configuration_digest(plan.configuration, plan.headers),
            'Bound provider configuration/header bytes changed')
    files = archive_files(plan.archive)
    require('revision.json' in files and 'index.html' in files, 'Missing snapshot discovery files')
    require(digest(files['revision.json']) == _sha(plan.manifest_sha256, 64), 'Snapshot manifest changed')
    manifest = validate_current_manifest(_json(files['revision.json']))
    require(digest(files['index.html']) == _sha(manifest['index_sha256'], 64), 'Index bytes changed')
    media = {'revision.json': 'application/json', 'index.html': 'text/html'}
    for item in manifest['artifacts']:
        require(item['path'] in files and digest(files[item['path']]) == item['sha256'],
                'Snapshot artifact identity/bytes changed')
        media[item['path']] = item['media_type']
    require(set(files) == set(media), 'Unexpected snapshot payload or historical paths')
    return files, manifest, media, config


def make_cloudflare_plan(archive, archive_sha256, manifest_sha256, config):
    """Plan already independently verified source bytes; never infer approval."""
    configuration = encode(config)
    combined = _configuration_digest(configuration, HEADERS)
    plan = CloudflarePlan(archive, archive_sha256, manifest_sha256, configuration, HEADERS, combined)
    _files(plan)
    return plan


def plan_target(plan):
    """The approved provider identity; base URL is separately configuration-bound."""
    _, _, _, config = _files(plan)
    target = config['target']
    return f"cloudflare://{target['account_id']}/{target['worker_name']}"


def _asset_hash(path, data):
    # Cloudflare's documented TS example cache key; NOT the integrity SHA-256.
    extension = PurePosixPath(path).suffix.lstrip('.')
    return digest(base64.b64encode(data) + extension.encode())[:32]


def _identity(plan):
    return digest(encode({'archive_sha256': plan.archive_sha256,
                         'configuration_sha256': plan.configuration_sha256}))


def request_plan(plan):
    files, _, media, config = _files(plan)
    target = config['target']
    root = f"/accounts/{target['account_id']}/workers/scripts/{target['worker_name']}"
    assets = {'/' + p: {'hash': _asset_hash(p, data), 'size': len(data)} for p, data in sorted(files.items())}
    return {'root': root, 'identity': _identity(plan), 'upload_manifest': assets,
            'mime': media, 'headers_sha256': digest(plan.headers),
            'version_metadata': {'compatibility_date': config['compatibility_date'], 'main_module': FALLBACK_NAME,
                'assets': {'config': dict(ASSET_CONFIG)},
                'annotations': {'workers/tag': _identity(plan)}},
            'header_module': {'name': '_headers', 'content_type': 'text/plain', 'content': plan.headers},
            'fallback_module': {'name': FALLBACK_NAME, 'content_type': 'application/javascript+module', 'content': FALLBACK}}


class TransientFailure(OSError):
    """An explicit rejected/no-side-effect fake request, not an unknown outcome."""


def _uuid(value):
    require(isinstance(value, str), 'Missing provider identifier')
    require(str(uuid.UUID(value)) == value, 'Invalid provider identifier')
    return value


def execute_offline(plan, transport, retries=0):
    require(isinstance(transport, OfflineCloudflare) and transport.mode == 'offline',
            'Only the in-memory offline Cloudflare transport is available')
    require(_files(plan)[3]['mode'] == 'offline', 'Offline execution requires disabled offline configuration')
    return _execute(plan, transport, retries, 'offline')


def execute_cloudflare(plan, transport, retries=0, retry_seconds=None, deadline=None, before_deploy=None):
    """Controller-only production component, not an approval or activation gate."""
    from publication_cloudflare_http import CloudflareHTTP
    require(isinstance(transport, CloudflareHTTP) and transport.mode == 'production', 'Expected Cloudflare HTTP transport')
    require(_files(plan)[3]['mode'] == 'production', 'Explicit production configuration required')
    require(retry_seconds is None or type(retry_seconds) in (int, float) and retry_seconds > 0,
            'Invalid retry elapsed-time bound')
    if deadline is not None:
        require(isinstance(deadline, str), 'Invalid approval deadline')
        expires = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
        require(expires.tzinfo is not None, 'Approval deadline must include timezone')
    require(before_deploy is None or callable(before_deploy), 'Invalid predeployment check')
    return _execute(plan, transport, retries, 'production', retry_seconds, deadline, before_deploy)


def _execute(plan, transport, retries, mode, retry_seconds=None, deadline=None, before_deploy=None):
    """Timeouts reconcile before further mutation; annotation alone never proves delivery."""
    require(type(retries) is int and 0 <= retries <= 2, 'Explicit bounded retry count required')
    files, _, media, _ = _files(plan)
    planned = request_plan(plan)
    root, identity = planned['root'], planned['identity']
    events = []
    started = time.monotonic()
    def call(method, path, body=None):
        for attempt in range(retries + 1):
            if method == 'POST' and path.endswith('/deployments') and before_deploy is not None:
                before_deploy()
            if attempt and retry_seconds is not None:
                require(time.monotonic() - started <= retry_seconds, 'Retry elapsed-time bound exhausted')
            if method == 'POST' and deadline is not None:
                require(datetime.now(timezone.utc) <= datetime.fromisoformat(deadline.replace('Z', '+00:00')),
                        'Approval expired before provider mutation')
            try:
                if mode == 'production' and method == 'POST' and path.endswith('/deployments'):
                    result['production_publication_performed'] = None  # external outcome may become unknown
                return transport.request(method, path, copy.deepcopy(body))
            except TransientFailure:
                events.append({'path': path, 'attempt': attempt + 1, 'state': 'rejected-transient'})
                if attempt == retries:
                    raise
    result = {'mode': mode, 'ok': False, 'state': 'prepared', 'identity': identity,
              'archive_sha256': plan.archive_sha256, 'configuration_sha256': plan.configuration_sha256,
              'events': events, 'production_publication_performed': False}
    try:
        session = call('POST', root + '/assets-upload-session', {'manifest': planned['upload_manifest']})
        require(isinstance(session['jwt'], str) and 0 < len(session['jwt']) <= 16384, 'Missing bounded upload token')
        buckets = session['buckets']
        require(isinstance(buckets, list) and all(isinstance(b, list) and b for b in buckets), 'Invalid upload buckets')
        requested = [h for bucket in buckets for h in bucket]
        by_hash = {_asset_hash(p, data): (data, media[p]) for p, data in files.items()}
        require(len(requested) == len(set(requested)) and set(requested) <= set(by_hash), 'Unexpected/duplicate upload hashes')
        completion = session['jwt'] if not buckets else None
        for bucket in buckets:
            parts = {h: {'content_base64': base64.b64encode(by_hash[h][0]).decode(),
                         'content_type': by_hash[h][1]} for h in bucket}
            uploaded = call('POST', root.split('/workers/scripts/')[0] + '/workers/assets/upload?base64=true',
                            {'upload_token': session['jwt'], 'multipart': parts})
            if uploaded.get('jwt'):
                completion = uploaded['jwt']
        require(isinstance(completion, str) and 0 < len(completion) <= 16384, 'Missing upload completion token')
        metadata = copy.deepcopy(planned['version_metadata'])
        metadata['assets']['jwt'] = completion
        version_body = {'metadata': metadata, 'modules': [planned['header_module'], planned['fallback_module']]}
        result['state'] = 'version-attempted'
        try:
            version = call('POST', root + '/versions', version_body)
        except TimeoutError:
            versions = call('GET', root + '/versions')['items']
            matches = [v for v in versions if v.get('metadata', {}).get('annotations', {}).get('workers/tag') == identity]
            require(len(matches) == 1, 'Unknown or ambiguous version creation; stop and inspect provider state')
            version = matches[0]
            events.append({'state': 'version-reconciled', 'version_id': version['id']})
        version_id = _uuid(version['id'])
        observed = call('GET', root + '/versions/' + version_id)
        if mode == 'production':
            transport.validate_version(observed, planned, version_body)
        else:
            require(observed['metadata']['annotations']['workers/tag'] == identity and
                    observed['metadata']['compatibility_date'] == planned['version_metadata']['compatibility_date'] and
                    observed['metadata']['assets']['config'] == ASSET_CONFIG and
                    observed['modules'] == version_body['modules'], 'Version identity/configuration differs')
        result['version_id'] = version_id
        result['state'] = 'deployment-attempted'
        deployment_body = {'strategy': 'percentage', 'versions': [{'version_id': version_id, 'percentage': 100}]}
        try:
            deployment = call('POST', root + '/deployments', deployment_body)
        except TimeoutError:
            deployments = call('GET', root + '/deployments')
            require(deployments and deployments[0].get('versions') == deployment_body['versions'],
                    'Unknown current deployment; stop before retry')
            deployment = deployments[0]
            events.append({'state': 'deployment-reconciled', 'deployment_id': deployment['id']})
        result['production_publication_performed'] = mode == 'production'
        current = call('GET', root + '/deployments')
        require(current and current[0]['id'] == _uuid(deployment['id']) and
                current[0]['versions'] == deployment_body['versions'], 'Current traffic is not 100% intended version')
        result['deployment_id'] = deployment['id']
        result['published_at'] = deployment.get('created_on') or current[0].get('created_on')
        result['published_at_source'] = 'cloudflare.deployment.created_on' if result['published_at'] else None
        result['verification'] = verify_current(plan, transport.fetch)
        result['verification']['mode'] = 'production-observation' if mode == 'production' else 'offline-observation'
        require(result['verification']['ok'], 'Current HTTP delivery verification failed')
        after = call('GET', root + '/deployments')
        require(after and after[0]['id'] == deployment['id'] and after[0]['versions'] == deployment_body['versions'],
                'Current deployment changed during HTTP verification')
        result.update(ok=True, state='http-verified')
    except (Invalid, ValueError, OSError, KeyError, TypeError) as exc:
        result.update(state='uncertain-or-failed', error=str(exc))
    return result


def verify_current(plan, fetch):
    """Exact current snapshot; discovery is refetched to detect mixed rollout."""
    files, manifest, media, _ = _files(plan)
    observations, errors = [], []
    negatives = ['__publication_missing__.html', '_headers', 'revisions/' + manifest['source_commit'] + '/README.md']
    for path in ['revision.json'] + sorted(set(files) - {'revision.json'}) + negatives + ['revision.json']:
        try:
            response = fetch(path)
            headers = {k.lower(): v for k, v in response.headers.items()}
            observations.append({'path': path, 'status': response.status, 'sha256': digest(response.body),
                                 'content_type': headers.get('content-type'), 'cache_control': headers.get('cache-control'),
                                 'cache_observations': {k: headers.get(k) for k in
                                     ('age', 'etag', 'date', 'last-modified', 'cf-cache-status')}})
            if path in negatives:
                require(response.status == 404, 'Missing path or metadata must be 404: ' + path)
                continue
            require(response.status == 200 and response.body == files[path], 'Current bytes differ: ' + path)
            require(headers.get('content-type', '').split(';')[0].strip().lower() == media[path], 'Wrong MIME: ' + path)
            directives = {s.strip().lower() for s in headers.get('cache-control', '').split(',')}
            require('no-cache' in directives or {'max-age=0', 'must-revalidate'} <= directives, 'Stale cache policy: ' + path)
            require(headers.get('content-security-policy') == CSP and headers.get('x-content-type-options') == 'nosniff'
                    and headers.get('referrer-policy') == 'no-referrer' and 'location' not in headers,
                    'Wrong security headers or redirect: ' + path)
        except (Invalid, ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            errors.append(str(exc))
    return {'mode': 'offline-observation', 'ok': not errors, 'source_commit': manifest['source_commit'],
            'manifest_sha256': plan.manifest_sha256, 'responses': observations, 'errors': errors,
            'native_platform_retrieval_verified': False}


@dataclass(frozen=True)
class HTTPResponse:
    status: int
    body: bytes
    headers: dict


class OfflineCloudflare:
    """Small concrete Cloudflare fake: request plans in, in-memory state out."""
    mode = 'offline'

    def __init__(self):
        self.calls, self.assets, self.versions, self.deployments = [], {}, {}, []
        self.manifest, self.session_root = {}, None
        self.fail_once = {}  # endpoint suffix -> rejected, timeout-before, timeout-after

    def request(self, method, path, body=None):
        self.calls.append({'method': method, 'path': path, 'body': copy.deepcopy(body)})
        action = next((suffix for suffix in self.fail_once if path.endswith(suffix)), None)
        failure = self.fail_once.pop(action) if action else None
        if failure == 'rejected':
            raise TransientFailure('OFFLINE rejected transient request')
        if failure == 'timeout-before':
            raise TimeoutError('OFFLINE unknown request outcome')
        if method == 'POST' and path.endswith('/assets-upload-session'):
            self.session_root = path.removesuffix('/assets-upload-session')
            self.manifest = copy.deepcopy(body['manifest'])
            hashes = sorted({v['hash'] for v in self.manifest.values()} - set(self.assets))
            result = {'jwt': 'OFFLINE-upload' if hashes else 'OFFLINE-complete', 'buckets': [hashes] if hashes else []}
        elif method == 'POST' and path.endswith('/workers/assets/upload?base64=true'):
            require(body['upload_token'] == 'OFFLINE-upload', 'Wrong offline upload token')
            for h, part in body['multipart'].items():
                data = base64.b64decode(part['content_base64'], validate=True)
                paths = [p for p, entry in self.manifest.items() if entry['hash'] == h]
                require(paths and all(_asset_hash(p, data) == h and self.manifest[p]['size'] == len(data) for p in paths),
                        'Asset upload bytes differ from registered hash/size')
                self.assets[h] = (data, part['content_type'])
            complete = all(v['hash'] in self.assets for v in self.manifest.values())
            result = {'jwt': 'OFFLINE-complete'} if complete else {}
        elif method == 'POST' and path == self.session_root + '/versions':
            require(body['metadata']['assets']['jwt'] == 'OFFLINE-complete', 'Missing offline completion token')
            identifier = str(uuid.UUID(int=len(self.versions) + 1))
            result = {'id': identifier, **copy.deepcopy(body)}
            result['asset_manifest'] = copy.deepcopy(self.manifest)  # fake observation only, not a provider API field
            self.versions[identifier] = result
        elif method == 'GET' and path.endswith('/versions'):
            result = {'items': list(self.versions.values())}
        elif method == 'GET' and '/versions/' in path:
            result = self.versions[path.rsplit('/', 1)[1]]
        elif method == 'POST' and path == self.session_root + '/deployments':
            require(body['strategy'] == 'percentage' and len(body['versions']) == 1 and
                    body['versions'][0]['percentage'] == 100 and body['versions'][0]['version_id'] in self.versions,
                    'Only 100% intended-version deployment is allowed')
            result = {'id': str(uuid.UUID(int=len(self.deployments) + 100)), **copy.deepcopy(body)}
            self.deployments.insert(0, result)
        elif method == 'GET' and path.endswith('/deployments'):
            result = self.deployments
        else:
            raise Invalid('Unsupported offline Cloudflare request')
        if failure == 'timeout-after':
            raise TimeoutError('OFFLINE response lost after request')
        return copy.deepcopy(result)

    def fetch(self, path):
        require(self.deployments, 'No offline deployment')
        version_id = self.deployments[0]['versions'][0]['version_id']
        entry = self.versions[version_id]['asset_manifest'].get('/' + path)
        if entry is None:
            return HTTPResponse(404, b'missing', {})
        content, mime = self.assets[entry['hash']]
        return HTTPResponse(200, content, {'Content-Type': mime, 'Cache-Control': CACHE,
            'Content-Security-Policy': CSP, 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer'})
