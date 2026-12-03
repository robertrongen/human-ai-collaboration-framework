"""Latest-main Cloudflare request and HTTP contracts, entirely in memory."""
import copy
from dataclasses import replace
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from publication_common import CURRENT_RENDERER, CURRENT_REPOSITORY, Invalid, digest, encode
from publication_cloudflare import (ASSET_CONFIG, DOCUMENTS, FALLBACK, FALLBACK_NAME, HEADERS, CloudflarePlan, HTTPResponse,
    OfflineCloudflare, execute_offline, make_cloudflare_plan, plan_target, request_plan, verify_current)


def fixture(source='a' * 40):
    files, artifacts = {'index.html': b'<!doctype html><title>Current framework</title>'}, []
    for document in DOCUMENTS:
        data = (source + ' ' + document + '\n').encode()
        specs = [(document, data, 'text/markdown' if document.endswith('.md') else 'text/plain', 'source')]
        if document.endswith('.md'):
            specs.append((document[:-3] + '.html', b'<p>' + data + b'</p>', 'text/html', 'html'))
        for path, content, mime, kind in specs:
            files[path] = content
            artifacts.append({'document': document, 'path': path, 'media_type': mime, 'kind': kind,
                              'sha256': digest(content)})
    manifest = {'schema_version': 1, 'publication_type': 'latest-main', 'source_repository': CURRENT_REPOSITORY,
        'source_commit': source, 'builder_commit': 'b' * 40, 'renderer': CURRENT_RENDERER,
        'documents': DOCUMENTS, 'artifacts': artifacts, 'index_sha256': digest(files['index.html'])}
    files['revision.json'] = encode(manifest)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        for path, content in sorted(files.items()):
            archive.writestr(path, content)
    config = {'schema_version': 1, 'enabled': False, 'mode': 'offline',
        'target': {'account_id': 'a' * 32, 'worker_name': 'offline-framework'},
        'base_url': 'https://offline.example.invalid', 'compatibility_date': '2026-12-03',
        'toolchain_id': 'offline-request-adapter-v1'}
    data = stream.getvalue()
    return make_cloudflare_plan(data, digest(data), digest(files['revision.json']), config)


class LatestCloudflareTests(unittest.TestCase):
    def test_exact_snapshot_requests_upload_then_version_then_100_percent_current(self):
        plan = fixture()
        provider = OfflineCloudflare()
        result = execute_offline(plan, provider)
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['state'], 'http-verified')
        self.assertFalse(result['production_publication_performed'])
        planned = request_plan(plan)
        self.assertEqual(len(planned['upload_manifest']), 13)
        self.assertEqual(plan_target(plan), 'cloudflare://' + 'a' * 32 + '/offline-framework')
        self.assertNotIn('/_headers', planned['upload_manifest'])
        self.assertTrue(all(not path.startswith('/revisions/') for path in planned['upload_manifest']))
        version = provider.versions[result['version_id']]
        self.assertEqual(version['modules'], [
            {'name': '_headers', 'content_type': 'text/plain', 'content': HEADERS},
            {'name': FALLBACK_NAME, 'content_type': 'application/javascript+module', 'content': FALLBACK}])
        self.assertIn(b'/LICENSE\n  Content-Type: text/plain;', version['modules'][0]['content'])
        self.assertIn(b'/*.md\n  Content-Type: text/markdown;', version['modules'][0]['content'])
        self.assertEqual(version['metadata']['assets']['config'], ASSET_CONFIG)
        self.assertEqual(version['metadata']['main_module'], FALLBACK_NAME)
        self.assertEqual(provider.deployments[0]['versions'], [{'version_id': result['version_id'], 'percentage': 100}])
        self.assertEqual(sum(r['path'] == 'revision.json' for r in result['verification']['responses']), 2)

    def test_provider_configuration_digest_binds_account_endpoint_and_header_bytes(self):
        plan = fixture()
        changed = json.loads(plan.configuration)
        changed['target']['worker_name'] = 'another-worker'
        another = make_cloudflare_plan(plan.archive, plan.archive_sha256, plan.manifest_sha256, changed)
        self.assertNotEqual(plan.configuration_sha256, another.configuration_sha256)
        for mutated in (replace(plan, headers=plan.headers + b'\n/*\n  Cache-Control: public\n'),
                        replace(plan, configuration=encode(changed)), replace(plan, archive=plan.archive + b'wrong')):
            provider = OfflineCloudflare()
            with self.assertRaises(Invalid):
                execute_offline(mutated, provider)
            self.assertEqual(provider.calls, [])

    def test_production_and_non_memory_transports_are_rejected(self):
        plan = fixture()
        changed = json.loads(plan.configuration)
        changed['enabled'] = True
        with self.assertRaises(Invalid):  # enabled/mode must be an explicit pair
            make_cloudflare_plan(plan.archive, plan.archive_sha256, plan.manifest_sha256, changed)
        with self.assertRaises(Invalid):
            execute_offline(plan, object())
        with self.assertRaises(Invalid):
            execute_offline(plan, OfflineCloudflare(), retries=3)

    def test_uncertain_version_creation_is_reconciled_without_duplicate_mutation(self):
        plan, provider = fixture(), OfflineCloudflare()
        provider.fail_once['/versions'] = 'timeout-after'
        result = execute_offline(plan, provider)
        self.assertTrue(result['ok'], result)
        self.assertEqual(len(provider.versions), 1)
        self.assertEqual(sum(call['method'] == 'POST' and call['path'].endswith('/versions') for call in provider.calls), 1)
        self.assertTrue(any(event['state'] == 'version-reconciled' for event in result['events']))

    def test_missing_or_ambiguous_version_outcome_stops_before_deployment(self):
        plan, provider = fixture(), OfflineCloudflare()
        provider.fail_once['/versions'] = 'timeout-before'
        result = execute_offline(plan, provider, retries=2)
        self.assertFalse(result['ok'])
        self.assertEqual(provider.deployments, [])
        self.assertEqual(len(provider.versions), 0)
        provider = OfflineCloudflare()
        self.assertTrue(execute_offline(plan, provider)['ok'])
        provider.fail_once['/versions'] = 'timeout-after'
        result = execute_offline(plan, provider)
        self.assertFalse(result['ok'])
        self.assertIn('ambiguous', result['error'])
        self.assertEqual(len(provider.deployments), 1)

    def test_unknown_deployment_outcome_inspects_current_state_before_further_mutation(self):
        plan = fixture()
        for failure, expected in (('timeout-after', True), ('timeout-before', False)):
            provider = OfflineCloudflare()
            provider.fail_once['/deployments'] = failure
            result = execute_offline(plan, provider, retries=2)
            self.assertEqual(result['ok'], expected, result)
            attempts = [c for c in provider.calls if c['method'] == 'POST' and c['path'].endswith('/deployments')]
            self.assertEqual(len(attempts), 1)

    def test_only_explicitly_rejected_transient_requests_retry_identical_bytes(self):
        provider = OfflineCloudflare()
        provider.fail_once['/versions'] = 'rejected'
        result = execute_offline(fixture(), provider, retries=1)
        self.assertTrue(result['ok'], result)
        attempts = [c for c in provider.calls if c['method'] == 'POST' and c['path'].endswith('/versions')]
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0]['body'], attempts[1]['body'])
        self.assertEqual(len(provider.versions), 1)

    def test_upload_bucket_substitution_fails_before_asset_upload(self):
        class BadBucket(OfflineCloudflare):
            def request(self, method, path, body=None):
                response = super().request(method, path, body)
                if path.endswith('/assets-upload-session'):
                    response['buckets'] = [['0' * 32]]
                return response
        provider = BadBucket()
        result = execute_offline(fixture(), provider)
        self.assertFalse(result['ok'])
        self.assertEqual(len(provider.calls), 1)

    def test_http_checks_detect_wrong_bytes_mime_cache_security_redirect_and_spa(self):
        plan, provider = fixture(), OfflineCloudflare()
        self.assertTrue(execute_offline(plan, provider)['ok'])
        for field, value in (('body', b'stale'), ('status', 302), ('Content-Type', 'text/plain'),
            ('Cache-Control', 'public,max-age=3600'), ('Content-Security-Policy', "default-src *"),
            ('Location', '/elsewhere')):
            def fetch(path):
                response = provider.fetch(path)
                if path == 'revision.json':
                    if field in ('body', 'status'):
                        return replace(response, **{field: value})
                    return replace(response, headers={**response.headers, field: value})
                return response
            self.assertFalse(verify_current(plan, fetch)['ok'], field)
        def spa(path):
            response = provider.fetch(path)
            return provider.fetch('index.html') if response.status == 404 else response
        self.assertFalse(verify_current(plan, spa)['ok'])

    def test_manifest_is_refetched_to_detect_rollout_during_probe(self):
        plan, provider = fixture(), OfflineCloudflare()
        self.assertTrue(execute_offline(plan, provider)['ok'])
        count = 0
        def fetch(path):
            nonlocal count
            response = provider.fetch(path)
            if path == 'revision.json':
                count += 1
                if count == 2:
                    return replace(response, body=b'new deployment manifest')
            return response
        result = verify_current(plan, fetch)
        self.assertFalse(result['ok'])
        self.assertEqual(count, 2)

    def test_second_snapshot_replaces_current_view_without_historical_retrieval_surface(self):
        old, new, provider = fixture(), fixture('c' * 40), OfflineCloudflare()
        self.assertTrue(execute_offline(old, provider)['ok'])
        self.assertTrue(execute_offline(new, provider)['ok'])
        self.assertFalse(verify_current(old, provider.fetch)['ok'])
        self.assertTrue(verify_current(new, provider.fetch)['ok'])
        self.assertEqual(provider.fetch('revisions/' + 'a' * 40 + '/README.md').status, 404)

    def test_effective_version_configuration_tampering_stops_before_activation(self):
        class WrongVersion(OfflineCloudflare):
            def request(self, method, path, body=None):
                response = super().request(method, path, body)
                if method == 'GET' and '/versions/' in path:
                    response['metadata']['assets']['config']['not_found_handling'] = 'single-page-application'
                return response
        provider = WrongVersion()
        result = execute_offline(fixture(), provider)
        self.assertFalse(result['ok'])
        self.assertEqual(provider.deployments, [])

    def test_changed_compatibility_date_stops_before_activation(self):
        class WrongDate(OfflineCloudflare):
            def request(self, method, path, body=None):
                response = super().request(method, path, body)
                if method == 'GET' and '/versions/' in path:
                    response['metadata']['compatibility_date'] = '2000-01-01'
                return response
        provider = WrongDate()
        result = execute_offline(fixture(), provider)
        self.assertFalse(result['ok'])
        self.assertEqual(provider.deployments, [])

    def test_deployment_change_during_http_verification_is_not_reported_as_success(self):
        class ChangingDeployment(OfflineCloudflare):
            def __init__(self):
                super().__init__()
                self.manifest_reads = 0
            def fetch(self, path):
                response = super().fetch(path)
                if path == 'revision.json':
                    self.manifest_reads += 1
                    if self.manifest_reads == 2:
                        self.deployments[0]['id'] = '00000000-0000-0000-0000-000000000099'
                return response
        result = execute_offline(fixture(), ChangingDeployment())
        self.assertFalse(result['ok'])
        self.assertIn('deployment changed', result['error'])


if __name__ == '__main__':
    unittest.main()
