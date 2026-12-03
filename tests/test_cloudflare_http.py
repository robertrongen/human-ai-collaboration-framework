"""Real wire models through injected openers; no provider/network/credential use."""
import base64
import copy
from email import policy
from email.parser import BytesParser
import io
import json
from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from publication_archive import archive_files
from publication_common import Invalid, encode
from publication_cloudflare import (ASSET_CONFIG, CACHE, CSP, FALLBACK, FALLBACK_NAME, HEADERS,
                                    execute_cloudflare, make_cloudflare_plan)
from publication_cloudflare_http import CloudflareHTTP, PublicReader, multipart, public_current_fetcher
from publication_http import HTTPFailure, SafeHTTP
from test_cloudflare_latest import fixture


class WireResponse(io.BytesIO):
    def __init__(self, value=None, *, status=200, headers=None, raw=None):
        super().__init__(raw if raw is not None else encode({'success': True, 'errors': [], 'result': value}))
        self.status, self.headers = status, headers or {'Content-Type': 'application/json'}


def parts(request):
    message = BytesParser(policy=policy.default).parsebytes(
        ('Content-Type: ' + request.get_header('Content-type') + '\r\nMIME-Version: 1.0\r\n\r\n').encode() + request.data)
    return {part.get_param('name', header='content-disposition'): part for part in message.iter_parts()}


def production_plan():
    old = fixture()
    config = json.loads(old.configuration)
    config.update(mode='production', enabled=True)
    return make_cloudflare_plan(old.archive, old.archive_sha256, old.manifest_sha256, config)


class CloudflareWire:
    """Cloudflare API envelopes follow documented classic schemas, not old fake models."""
    def __init__(self, plan):
        self.files = archive_files(plan.archive)
        self.calls, self.upload_parts, self.version_parts = [], None, None
        self.version_id = '00112233-4455-6677-8899-aabbccddeeff'
        self.deployment_id = '11223344-5566-7788-99aa-bbccddeeff00'
        self.created_on = '2026-12-03T11:22:33.123Z'
        self.version_created_on = '2026-12-01T01:02:03.456Z'
        self.runtime_date = '2026-12-03'
        self.version_uploaded, self.deployed = False, False
        self.unknown = None
        self.multipart_metadata = None

    def __call__(self, request, timeout):
        self.calls.append(request)
        path, method = urlsplit(request.full_url).path, request.method
        if path.endswith('/assets-upload-session'):
            data = json.loads(request.data)
            self.manifest = data['manifest']
            return WireResponse({'jwt': 'upload.jwt.fixture', 'buckets': [[v['hash'] for v in self.manifest.values()]]})
        if path.endswith('/workers/assets/upload'):
            assert request.get_header('Authorization') == 'Bearer upload.jwt.fixture'
            assert urlsplit(request.full_url).query == 'base64=true'
            self.upload_parts = parts(request)
            return WireResponse({'jwt': 'complete.jwt.fixture'}, status=201)
        if path.endswith('/versions') and method == 'POST':
            self.version_parts = parts(request)
            self.multipart_metadata = json.loads(self.version_parts['metadata'].get_payload(decode=True))
            if self.unknown == 'version-before':
                raise URLError('secret fixture error text')
            self.version_uploaded = True
            if self.unknown == 'version-after':
                raise URLError('secret fixture error text')
            return WireResponse({'id': self.version_id, 'metadata': {'created_on': self.version_created_on}})
        if path.endswith('/versions') and method == 'GET':
            return WireResponse({'items': [{'id': self.version_id, 'metadata': {'created_on': self.version_created_on}}]
                                 if self.version_uploaded else []})
        if '/versions/' in path:
            return WireResponse({'id': self.version_id, 'metadata': {'created_on': self.version_created_on},
                'resources': {'bindings': {}, 'script': {'handlers': ['fetch'], 'etag': 'provider-not-a-sha256'},
                              'script_runtime': {'compatibility_date': self.runtime_date}}})
        if path.endswith('/deployments') and method == 'POST':
            if self.unknown == 'deployment-before':
                raise URLError('secret fixture error text')
            self.deployed = True
            self.deployment_body = json.loads(request.data)
            if self.unknown == 'deployment-after':
                raise URLError('secret fixture error text')
            return WireResponse(self.deployment())
        if path.endswith('/deployments') and method == 'GET':
            return WireResponse({'deployments': [self.deployment()] if self.deployed else []})
        raise AssertionError('Unexpected fixture request')

    def deployment(self):
        value = {'id': self.deployment_id, 'strategy': 'percentage',
                 'versions': [{'version_id': self.version_id, 'percentage': 100}]}
        if self.created_on is not None:
            value['created_on'] = self.created_on
        return value

    def public(self, request, timeout):
        self.calls.append(request)
        path = urlsplit(request.full_url).path.lstrip('/')
        assert request.get_header('Authorization') is None
        assert urlsplit(request.full_url).hostname == 'offline.example.invalid'
        if path not in self.files:
            return WireResponse(status=404, raw=b'missing')
        mime = ('application/json' if path == 'revision.json' else 'text/html' if path.endswith('.html') else
                'text/markdown' if path.endswith('.md') else 'text/plain')
        return WireResponse(raw=self.files[path], headers={'Content-Type': mime, 'Cache-Control': CACHE,
            'Content-Security-Policy': CSP, 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer'})


class CloudflareHTTPTests(unittest.TestCase):
    def run_provider(self, plan=None, wire=None, **options):
        plan = plan or production_plan()
        wire = wire or CloudflareWire(plan)
        client = SafeHTTP('api.cloudflare.com', opener=wire)
        provider = CloudflareHTTP(plan, 'main.api.fixture', http=client, retrieval_opener=wire.public)
        return execute_cloudflare(plan, provider, **options), wire

    def test_exact_multipart_assets_and_bound_metadata_against_actual_api_envelopes(self):
        plan = production_plan()
        result, wire = self.run_provider(plan)
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['published_at'], wire.created_on)
        self.assertNotEqual(result['published_at'], wire.version_created_on)
        self.assertEqual(result['published_at_source'], 'cloudflare.deployment.created_on')
        self.assertEqual(set(wire.version_parts), {'metadata', '_headers', FALLBACK_NAME})
        self.assertEqual(wire.version_parts['_headers'].get_payload(decode=True), HEADERS)
        self.assertEqual(wire.version_parts[FALLBACK_NAME].get_payload(decode=True), FALLBACK)
        self.assertEqual(wire.version_parts[FALLBACK_NAME].get_content_type(), 'application/javascript+module')
        self.assertEqual(wire.multipart_metadata['main_module'], FALLBACK_NAME)
        self.assertEqual(wire.multipart_metadata['assets']['config'], ASSET_CONFIG)
        self.assertEqual(wire.multipart_metadata['assets']['jwt'], 'complete.jwt.fixture')
        self.assertEqual(len(wire.upload_parts), 13)
        for path, entry in wire.manifest.items():
            part = wire.upload_parts[entry['hash']]
            self.assertEqual(base64.b64decode(part.get_payload(decode=True)), archive_files(plan.archive)[path[1:]])
        upload_calls = [r for r in wire.calls if '/workers/assets/upload?' in r.full_url]
        other_api_calls = [r for r in wire.calls if urlsplit(r.full_url).hostname == 'api.cloudflare.com' and r not in upload_calls]
        self.assertTrue(all(r.get_header('Authorization') == 'Bearer upload.jwt.fixture' for r in upload_calls))
        self.assertTrue(all(r.get_header('Authorization') == 'Bearer main.api.fixture' for r in other_api_calls))
        self.assertNotIn('main.api.fixture', json.dumps(result))
        self.assertNotIn('upload.jwt.fixture', json.dumps(result))
        self.assertNotIn('complete.jwt.fixture', json.dumps(result))

    def test_classic_api_version_resources_validate_without_invented_modules_or_annotations(self):
        plan = production_plan()
        wire = CloudflareWire(plan)
        wire.runtime_date = '2026-12-03T00:00:00Z'  # documented API response representation
        result, _ = self.run_provider(plan, wire)
        self.assertTrue(result['ok'], result)
        wire = CloudflareWire(plan)
        wire.runtime_date = '2026-12-02'
        result, _ = self.run_provider(plan, wire)
        self.assertFalse(result['ok'])
        self.assertFalse(wire.deployed)

    def test_unknown_version_upload_stops_even_when_provider_created_a_version(self):
        plan = production_plan()
        for failure in ('version-before', 'version-after'):
            wire = CloudflareWire(plan)
            wire.unknown = failure
            result, _ = self.run_provider(plan, wire, retries=2, retry_seconds=30)
            self.assertFalse(result['ok'], result)
            self.assertFalse(wire.deployed)
            self.assertEqual(sum(r.method == 'POST' and urlsplit(r.full_url).path.endswith('/versions') for r in wire.calls), 1)
            self.assertNotIn('secret', result['error'])

    def test_unknown_deployment_outcome_reconciles_real_deployments_envelope(self):
        plan = production_plan()
        for failure, expected in (('deployment-before', False), ('deployment-after', True)):
            wire = CloudflareWire(plan)
            wire.unknown = failure
            result, _ = self.run_provider(plan, wire, retries=2, retry_seconds=30)
            self.assertEqual(result['ok'], expected, result)
            self.assertEqual(result['production_publication_performed'], True if expected else None)
            self.assertEqual(sum(r.method == 'POST' and urlsplit(r.full_url).path.endswith('/deployments') for r in wire.calls), 1)

    def test_absent_provider_creation_time_is_null_not_version_or_local_time(self):
        plan = production_plan()
        wire = CloudflareWire(plan)
        wire.created_on = None
        result, _ = self.run_provider(plan, wire)
        self.assertTrue(result['ok'], result)
        self.assertIsNone(result['published_at'])
        self.assertIsNone(result['published_at_source'])

    def test_expired_deadline_stops_before_any_api_mutation(self):
        result, wire = self.run_provider(deadline='2000-01-01T00:00:00Z')
        self.assertFalse(result['ok'])
        self.assertEqual(wire.calls, [])

    def test_main_freshness_callback_runs_after_upload_before_activation(self):
        plan = production_plan()
        wire = CloudflareWire(plan)
        checks = []
        def recheck_main():
            checks.append(wire.version_uploaded)
            raise Invalid('Main changed after snapshot preparation')
        result, _ = self.run_provider(plan, wire, before_deploy=recheck_main)
        self.assertFalse(result['ok'])
        self.assertEqual(checks, [True])
        self.assertFalse(wire.deployed)

    def test_only_selected_account_worker_and_upload_endpoint_are_available(self):
        plan = production_plan()
        wire = CloudflareWire(plan)
        client = SafeHTTP('api.cloudflare.com', opener=wire)
        provider = CloudflareHTTP(plan, 'main.api.fixture', http=client, retrieval_opener=wire.public)
        with self.assertRaises(Invalid):
            provider.request('POST', '/accounts/' + 'f' * 32 + '/workers/scripts/another/deployments', {})
        with self.assertRaises(ValueError):
            provider.request('GET', provider._root + '/versions/../../../another/' + wire.version_id)
        self.assertEqual(wire.calls, [])

    def test_public_reader_is_bound_to_origin_and_has_no_bearer_or_redirect_following(self):
        calls = []
        def opener(request, timeout):
            calls.append(request)
            return WireResponse(status=302, raw=b'secret body')
        fetch = public_current_fetcher('https://approved.example.invalid', opener=opener)
        with self.assertRaises(HTTPFailure) as raised:
            fetch('revision.json')
        self.assertEqual(raised.exception.status, 302)
        self.assertIsNone(calls[0].get_header('Authorization'))
        for path in ('../private', '//another.example', 'https://other.example/file'):
            with self.assertRaises(Invalid):
                fetch(path)
        self.assertEqual(len(calls), 1)
        for url in ('http://approved.example', 'https://user:pass@approved.example', 'https://approved.example/path'):
            with self.assertRaises(Invalid):
                PublicReader(url, opener=opener)


class SafeHTTPTests(unittest.TestCase):
    def test_fixed_api_hosts_paths_headers_and_response_bounds(self):
        calls = []
        def opener(request, timeout):
            calls.append(request)
            return WireResponse(raw=b'0123456789')
        with self.assertRaises(Invalid):
            SafeHTTP('elsewhere.example', opener=opener)
        client = SafeHTTP('api.github.com', opener=opener)
        for path in ('//elsewhere.example', '/x#fragment', '/x\r\nInjected: yes', '/a\\b'):
            with self.assertRaises(Invalid):
                client.request('GET', path)
        with self.assertRaises(Invalid):
            client.request('GET', '/x', headers={'Authorization': 'secret\r\nHost: elsewhere'})
        with self.assertRaises(HTTPFailure):
            client.request('GET', '/x', max_bytes=3)
        self.assertEqual(len(calls), 1)

    def test_errors_never_expose_response_url_body_or_credentials(self):
        def opener(request, timeout):
            raise HTTPError('https://secret.example/?token=TOPSECRET', 403, 'TOPSECRET', {}, io.BytesIO(b'TOPSECRET'))
        client = SafeHTTP('api.github.com', opener=opener)
        with self.assertRaises(HTTPFailure) as raised:
            client.get_json('/x', {'Authorization': 'Bearer TOPSECRET'})
        self.assertEqual(raised.exception.status, 403)
        self.assertNotIn('TOPSECRET', str(raised.exception))
        self.assertNotIn('secret.example', str(raised.exception))

    def test_expected_404_and_invalid_json_are_handled_without_redirects_or_body_disclosure(self):
        def missing(request, timeout):
            raise HTTPError(request.full_url, 404, 'missing', {'Content-Type': 'text/plain'}, io.BytesIO(b'missing'))
        result = SafeHTTP('api.github.com', opener=missing).request('GET', '/x', expected_status=(200, 404))
        self.assertEqual((result.status, result.body), (404, b'missing'))
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'TOPSECRET malformed response'):
            client = SafeHTTP('api.github.com', opener=lambda request, timeout: WireResponse(raw=raw))
            with self.assertRaises(Invalid) as raised:
                client.get_json('/x')
            self.assertNotIn('TOPSECRET', str(raised.exception))

    def test_ambiguous_response_headers_are_rejected(self):
        client = SafeHTTP('api.github.com', opener=lambda request, timeout: WireResponse(
            raw=b'{}', headers={'Content-Type': 'application/json', 'content-type': 'text/html'}))
        with self.assertRaises(HTTPFailure):
            client.get_json('/x')


if __name__ == '__main__':
    unittest.main()
