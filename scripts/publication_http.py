"""Bounded HTTPS for the two publication APIs; no credential discovery or logging."""
from dataclasses import dataclass
import json
import re
import ssl
from urllib.error import HTTPError, URLError
from urllib.request import (HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request,
                            build_opener)

from publication_common import Invalid, encode, require

API_HOSTS = frozenset({'api.github.com', 'api.cloudflare.com'})
MAX_BODY = 64 * 1024 * 1024
MAX_RESPONSE = 16 * 1024 * 1024


class HTTPFailure(OSError):
    """Redacted transport failure. Never retain a body, URL or bearer credential."""
    def __init__(self, status=None, reason='request failed'):
        self.status = status
        super().__init__('HTTPS ' + (str(status) if status is not None else reason))


@dataclass(frozen=True)
class HTTPResult:
    status: int
    headers: dict
    body: bytes


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def default_opener():
    """No environment proxy, HTTP downgrade or automatic redirect credentials."""
    return build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()), _NoRedirect()).open


def read_response(opener, request, timeout, expected_status, max_bytes):
    """Common bounded wire operation. Errors intentionally omit upstream text."""
    require(type(max_bytes) is int and 0 < max_bytes <= MAX_RESPONSE, 'Invalid HTTP response limit')
    try:
        try:
            opened = opener(request, timeout=timeout)
        except HTTPError as exc:
            if exc.code not in expected_status:
                status = exc.code
                exc.close()
                raise HTTPFailure(status) from None
            opened = exc
        with opened as response:
            status = response.status
            require(type(status) is int, 'Invalid HTTP status')
            if status not in expected_status:
                raise HTTPFailure(status)
            body = response.read(max_bytes + 1)
            if not isinstance(body, bytes) or len(body) > max_bytes:
                raise HTTPFailure(reason='response limit exceeded')
            pairs = list(response.headers.items())
            names = [name.lower() for name, _ in pairs]
            if len(names) != len(set(names)):
                raise HTTPFailure(reason='ambiguous response headers')
            headers = dict(pairs)
            return HTTPResult(status, headers, body)
    except HTTPError as exc:
        # A non-200 response body can contain reflected secrets. Do not retain it.
        try:
            status = exc.code
        finally:
            exc.close()
        raise HTTPFailure(status) from None
    except (TimeoutError, URLError, OSError) as exc:
        if isinstance(exc, HTTPFailure):
            raise
        raise HTTPFailure(reason='transport unavailable or outcome unknown') from None


def decode_json(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'Duplicate API JSON key')
            result[key] = value
        return result
    try:
        return json.loads(data, object_pairs_hook=unique,
                          parse_constant=lambda _value: (_ for _ in ()).throw(ValueError()))
    except (ValueError, UnicodeError) as exc:
        raise Invalid('Invalid API JSON response') from None


class SafeHTTP:
    def __init__(self, host, opener=None, timeout=15):
        require(host in API_HOSTS, 'Unsupported publication API host')
        require(type(timeout) in (int, float) and 0 < timeout <= 30, 'Invalid HTTP timeout')
        self.host, self.timeout = host, timeout
        self._opener = opener or default_opener()

    def request(self, method, path, *, headers=None, body=None, expected_status=(200,), max_bytes=MAX_RESPONSE):
        require(method in {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}, 'Unsupported HTTP method')
        require(isinstance(path, str) and path.startswith('/') and not path.startswith('//') and
                not any(ord(c) < 33 or ord(c) > 126 for c in path) and '\\' not in path and '#' not in path,
                'Unsafe API request path')
        require(body is None or isinstance(body, bytes) and len(body) <= MAX_BODY, 'Invalid HTTP body')
        supplied = headers or {}
        require(isinstance(supplied, dict) and all(isinstance(k, str) and isinstance(v, str) and
                re.fullmatch(r'[A-Za-z0-9-]+', k) and '\r' not in v and '\n' not in v
                for k, v in supplied.items()), 'Unsafe HTTP request headers')
        require(not {'host', 'proxy-authorization'} & {k.lower() for k in supplied}, 'Forbidden HTTP header')
        request = Request('https://' + self.host + path, data=body,
                          headers={'User-Agent': 'hacf-publication/1', **supplied}, method=method)
        return read_response(self._opener, request, self.timeout, expected_status, max_bytes)

    def json_request(self, method, path, *, headers=None, value=None, expected_status=(200,), max_bytes=MAX_RESPONSE):
        result = self.request(method, path, headers={'Accept': 'application/json',
            **({'Content-Type': 'application/json'} if value is not None else {}), **(headers or {})},
            body=encode(value) if value is not None else None, expected_status=expected_status, max_bytes=max_bytes)
        return decode_json(result.body)

    def get_json(self, path, headers=None, max_bytes=MAX_RESPONSE):
        return self.json_request('GET', path, headers=headers, max_bytes=max_bytes)
