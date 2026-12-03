"""Cloudflare's stable API wire adapter; callers enforce production authority.

No credentials are discovered and no request is made by constructing this object.
Only the selected account/Worker, upload endpoint and approved public origin are
reachable. Unit tests inject openers; actual account rehearsal is a later action.
"""
import copy
from datetime import datetime
import re
from urllib.parse import urlsplit
from urllib.request import Request
import uuid

from publication_cloudflare import (ASSET_CONFIG, HTTPResponse, _files,
                                    _uuid, request_plan)
from publication_common import Invalid, encode, require, safe_path
from publication_http import (HTTPFailure, SafeHTTP, decode_json, default_opener,
                              read_response)


def _token(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9._~+/-]{1,16384}', value), 'Invalid bearer credential')
    return value


def multipart(parts):
    """Encode (name, filename-or-None, content-type, bytes) without text coercion."""
    boundary = 'hacf-' + uuid.uuid4().hex
    while any(boundary.encode() in content for _, _, _, content in parts):
        boundary = 'hacf-' + uuid.uuid4().hex
    chunks = []
    for name, filename, content_type, content in parts:
        require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_.-]+', name), 'Unsafe multipart part name')
        require(filename is None or re.fullmatch(r'[A-Za-z0-9_.-]+', filename), 'Unsafe multipart filename')
        require(isinstance(content, bytes) and isinstance(content_type, str) and
                '\r' not in content_type and '\n' not in content_type, 'Invalid multipart content')
        disposition = f'Content-Disposition: form-data; name="{name}"'
        if filename is not None:
            disposition += f'; filename="{filename}"'
        chunks.extend([f'--{boundary}\r\n{disposition}\r\nContent-Type: {content_type}\r\n\r\n'.encode(),
                       content, b'\r\n'])
    chunks.append(f'--{boundary}--\r\n'.encode())
    return b''.join(chunks), 'multipart/form-data; boundary=' + boundary


class PublicReader:
    """No credentials, redirects or proxies; one configured HTTPS origin only."""
    def __init__(self, base_url, opener=None, timeout=15):
        parsed = urlsplit(base_url)
        require(parsed.scheme == 'https' and parsed.hostname and parsed.username is None and parsed.password is None
                and parsed.path in ('', '/') and not parsed.query and not parsed.fragment and parsed.port in (None, 443)
                and re.fullmatch(r'[A-Za-z0-9.-]+', parsed.hostname), 'Explicit public HTTPS root required')
        require(type(timeout) in (int, float) and 0 < timeout <= 30, 'Invalid public retrieval timeout')
        self._origin = 'https://' + parsed.hostname
        self._opener, self._timeout = opener or default_opener(), timeout

    def fetch(self, path):
        safe_path(path)
        request = Request(self._origin + '/' + path, method='GET', headers={
            'User-Agent': 'hacf-publication/1', 'Accept-Encoding': 'identity', 'Cache-Control': 'no-cache'})
        response = read_response(self._opener, request, self._timeout, (200, 404), 16 * 1024 * 1024)
        return HTTPResponse(response.status, response.body, response.headers)


def public_current_fetcher(base_url, timeout=15, opener=None):
    return PublicReader(base_url, opener=opener, timeout=timeout).fetch


def _timestamp(value):
    if value is None:
        return None
    require(isinstance(value, str), 'Invalid provider creation timestamp')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise Invalid('Invalid provider creation timestamp') from None
    require(parsed.tzinfo is not None, 'Provider creation timestamp has no timezone')
    return value


class CloudflareHTTP:
    mode = 'production'

    def __init__(self, plan, api_token, http=None, retrieval_opener=None, timeout=15):
        _, _, _, config = _files(plan)
        require(config['mode'] == 'production' and config['enabled'] is True, 'Production configuration required')
        self._api_token = _token(api_token)
        self._http = http or SafeHTTP('api.cloudflare.com', timeout=timeout)
        require(isinstance(self._http, SafeHTTP) and self._http.host == 'api.cloudflare.com', 'Fixed Cloudflare API required')
        self._planned = request_plan(plan)
        self._root = self._planned['root']
        self._upload = self._root.split('/workers/scripts/')[0] + '/workers/assets/upload?base64=true'
        self._reader = PublicReader(config['base_url'], opener=retrieval_opener, timeout=timeout)
        self._submissions = {}

    @staticmethod
    def _unwrap(value):
        require(isinstance(value, dict) and value.get('success') is True and not value.get('errors'),
                'Cloudflare API rejected the request')
        require('result' in value, 'Cloudflare API result is unavailable')
        return value['result']

    def _json(self, method, path, value=None, *, parts=None, upload_token=None):
        authorization = _token(upload_token) if upload_token is not None else self._api_token
        headers = {'Authorization': 'Bearer ' + authorization, 'Accept': 'application/json'}
        try:
            if parts is None:
                response = self._http.json_request(method, '/client/v4' + path, headers=headers,
                    value=value, expected_status=(200, 201))
            else:
                body, content_type = multipart(parts)
                headers['Content-Type'] = content_type
                response = decode_json(self._http.request(method, '/client/v4' + path, headers=headers,
                    body=body, expected_status=(200, 201)).body)
        except HTTPFailure as exc:
            if exc.status is None or exc.status >= 500:
                raise TimeoutError('Cloudflare request outcome is unknown') from None
            # Respect rate-limit instructions by stopping. Never spin or exceed
            # the controller's approved deadline by sleeping inside an adapter.
            raise HTTPFailure(exc.status) from None
        return self._unwrap(response)

    def request(self, method, path, body=None):
        require(method in {'GET', 'POST'}, 'Unsupported Cloudflare operation')
        if path == self._root + '/assets-upload-session' and method == 'POST':
            require(body == {'manifest': self._planned['upload_manifest']}, 'Upload manifest differs from bound snapshot')
            result = self._json(method, path, body)
            require(isinstance(result, dict), 'Invalid upload session response')
            return result
        if path == self._upload and method == 'POST':
            require(isinstance(body, dict) and set(body) == {'upload_token', 'multipart'}, 'Invalid asset upload plan')
            parts = []
            for name, part in body['multipart'].items():
                require(re.fullmatch(r'[0-9a-f]{32}', name) and isinstance(part['content_base64'], str), 'Invalid upload hash')
                parts.append((name, name, part['content_type'], part['content_base64'].encode('ascii')))
            return self._json(method, path, parts=parts, upload_token=body['upload_token'])
        if path == self._root + '/versions' and method == 'POST':
            metadata = body['metadata']
            expected_metadata = copy.deepcopy(self._planned['version_metadata'])
            expected_metadata['assets']['jwt'] = metadata['assets']['jwt']
            require(metadata == expected_metadata and body['modules'] == [
                self._planned['header_module'], self._planned['fallback_module']], 'Version upload changed after approval')
            parts = [('metadata', None, 'application/json', encode(metadata))]
            parts.extend((module['name'], module['name'], module['content_type'], module['content']) for module in body['modules'])
            result = self._json(method, path, parts=parts)
            require(isinstance(result, dict), 'Invalid version upload response')
            identifier = _uuid(result['id'])
            # Ephemeral acknowledgement of the exact submitted request. This is
            # not fabricated read-back of modules/assets absent from this API.
            self._submissions[identifier] = copy.deepcopy(body)
            return result
        if path == self._root + '/versions' and method == 'GET':
            # Classic version metadata does not guarantee returned annotations.
            # Preserve the actual schema. No acknowledged ID => fail closed.
            result = self._json(method, path + '?page=1&per_page=100')
            require(isinstance(result, dict) and isinstance(result.get('items'), list), 'Invalid version listing')
            return result
        if path.startswith(self._root + '/versions/') and method == 'GET':
            _uuid(path.removeprefix(self._root + '/versions/'))
            return self._json(method, path)
        if path == self._root + '/deployments' and method == 'POST':
            require(body.get('strategy') == 'percentage' and len(body.get('versions', [])) == 1 and
                    body['versions'][0]['percentage'] == 100 and body['versions'][0]['version_id'] in self._submissions,
                    'Only an acknowledged bound version may receive traffic')
            result = self._json(method, path, body)
            _timestamp(result.get('created_on'))
            return result
        if path == self._root + '/deployments' and method == 'GET':
            result = self._json(method, path)
            require(isinstance(result, dict) and isinstance(result.get('deployments'), list), 'Invalid deployments response')
            deployments = result['deployments']
            if len(deployments) > 1:
                times = [_timestamp(item.get('created_on')) for item in deployments]
                require(all(times) and len(times) == len(set(times)), 'Current deployment order is ambiguous')
                deployments.sort(key=lambda item: datetime.fromisoformat(item['created_on'].replace('Z', '+00:00')), reverse=True)
            return deployments
        raise Invalid('Cloudflare operation is outside the configured account/Worker')

    def validate_version(self, observed, planned, submitted):
        identifier = _uuid(observed['id'])
        require(identifier in self._submissions and self._submissions[identifier] == submitted,
                'Version upload was not acknowledged; reconcile manually without another mutation')
        resources = observed['resources']
        runtime = resources['script_runtime']
        actual_date = runtime.get('compatibility_date')
        if isinstance(actual_date, str) and 'T' in actual_date:
            parsed = datetime.fromisoformat(actual_date.replace('Z', '+00:00'))
            require(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0 and
                    (parsed.hour, parsed.minute, parsed.second, parsed.microsecond) == (0, 0, 0, 0),
                    'Invalid provider compatibility date representation')
            actual_date = parsed.date().isoformat()
        require(actual_date == planned['version_metadata']['compatibility_date'],
                'Observed provider compatibility date differs')
        require(runtime.get('compatibility_flags', []) == [] and resources.get('bindings') in ({}, []),
                'Unexpected provider flags or bindings')
        require(resources['script'].get('handlers') == ['fetch'], 'Unexpected provider handlers')
        # Classic API has no guaranteed assets/module read-back. The acknowledged
        # multipart binds outbound bytes; verify_current independently checks the
        # full effective HTTP payload, headers and missing-path behaviour.

    def fetch(self, path):
        return self._reader.fetch(path)
