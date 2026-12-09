#!/usr/bin/env python3
"""One-shot local Luma OAuth authorization-code flow with PKCE."""
import base64
import hashlib
import hmac
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import sys
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import webbrowser

HOST, PORT = '127.0.0.1', 48762
ORIGIN = f'http://{HOST}:{PORT}'
REDIRECT_URI = ORIGIN + '/callback'
CLIENT_ID = 'https://parasquid.github.io/luma-cimd/client.json'
ISSUER = 'https://api.luma.com'
AUTHORIZATION_ENDPOINT = 'https://luma.com/oauth/consent'
TOKEN_ENDPOINT = ISSUER + '/oauth/token'
RESOURCE = 'https://mcp.luma.com'


class AuthorizationError(Exception):
    """Safe error text; never includes credentials or provider response bodies."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Session:
    def __init__(self):
        self.start_path = '/start/' + secrets.token_urlsafe(24)
        self.done_path = '/done/' + secrets.token_urlsafe(24)
        self.state = secrets.token_urlsafe(32)
        self.verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(self.verifier.encode('ascii')).digest()
        ).rstrip(b'=').decode('ascii')
        self.url = AUTHORIZATION_ENDPOINT + '?' + urlencode({
            'credential_type': 'personal', 'response_type': 'code',
            'client_id': CLIENT_ID, 'redirect_uri': REDIRECT_URI,
            'state': self.state, 'code_challenge': challenge,
            'code_challenge_method': 'S256', 'resource': RESOURCE,
        })
        self.started = False
        self.code = None
        self.denied = False
        self.finished = False


class CallbackHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log request paths or OAuth fields.

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def reply(self, status, body='', location=None):
        page = ('<!doctype html><meta charset="utf-8"><title>Luma CIMD</title>'
                '<h1>Luma CIMD</h1>' + body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'")
        if location:
            self.send_header('Location', location)
        self.send_header('Content-Length', str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_GET(self):
        session = self.server.session
        if self.headers.get_all('Host') != [f'{HOST}:{PORT}']:
            self.reply(400, '<p>Unexpected host.</p>')
            return
        target = urlsplit(self.path)
        if target.path == session.start_path and not (session.code or session.denied):
            session.started = True
            self.reply(200, '<p>Sign in and review the requested access on Luma.</p><p><a href="' +
                       html.escape(session.url, quote=True) + '">Continue to Luma</a></p>')
            return
        if target.path == session.done_path and (session.code or session.denied):
            self.reply(200, '<p>Response received. Return to the local app for the result.</p>')
            session.finished = True
            return
        if target.path != '/callback' or not session.started or session.code or session.denied:
            self.reply(404, '<p>No pending sign-in at this address.</p>')
            return
        try:
            params = parse_qs(target.query, keep_blank_values=True, max_num_fields=15)
        except ValueError:
            self.reply(400, '<p>Invalid response.</p>')
            return
        states = params.get('state', [])
        if len(states) != 1 or not hmac.compare_digest(states[0].encode(), session.state.encode()):
            self.reply(400, '<p>Invalid sign-in state.</p>')
            return
        codes, errors, issuers = (params.get(field, []) for field in ('code', 'error', 'iss'))
        if errors == ['access_denied'] and not codes and issuers in ([], [ISSUER]):
            session.denied = True
        elif issuers == [ISSUER] and len(codes) == 1 and codes[0] and not errors:
            session.code = codes[0]
        else:
            self.reply(400, '<p>Unexpected authorization response.</p>')
            return
        session.received_at = time.monotonic()
        self.reply(303, location=session.done_path)


class LocalServer(HTTPServer):
    def handle_error(self, request, client_address):
        pass  # Do not include callback data in diagnostics.


def exchange_code(code, verifier):
    form = urlencode({
        'grant_type': 'authorization_code', 'client_id': CLIENT_ID,
        'redirect_uri': REDIRECT_URI, 'code': code,
        'code_verifier': verifier, 'resource': RESOURCE,
    }).encode('ascii')
    req = Request(TOKEN_ENDPOINT, data=form, headers={
        'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json',
    })
    try:
        with build_opener(ProxyHandler({}), NoRedirect).open(req, timeout=15) as response:
            body = response.read(131073)
            if len(body) > 131072:
                raise AuthorizationError('Luma returned an oversized token response.')
            result = json.loads(body)
    except HTTPError as exc:
        status = exc.code
        exc.close()
        raise AuthorizationError(f'Luma token endpoint returned HTTP {status}.') from None
    except (OSError, ValueError):
        raise AuthorizationError('Could not read a JSON response from the Luma token endpoint.') from None
    if (not isinstance(result, dict) or not isinstance(result.get('access_token'), str)
            or not result['access_token'] or str(result.get('token_type')).lower() != 'bearer'):
        raise AuthorizationError('Luma did not return a bearer token.')
    return result


def authorize(open_browser=webbrowser.open, timeout=300):
    """Open local sign-in and return Luma's token response in memory to the caller.

    open_browser(url) should open a browser on this same device. The caller is
    responsible for handling the returned credentials without logging them.
    """
    session = Session()
    try:
        server = LocalServer((HOST, PORT), CallbackHandler)
    except OSError:
        raise AuthorizationError(f'Cannot bind {REDIRECT_URI}; check whether port {PORT} is in use.') from None
    with server:
        server.session = session
        server.timeout = 0.5
        if not open_browser(ORIGIN + session.start_path):
            raise AuthorizationError('Could not open a local browser on this device.')
        until = time.monotonic() + timeout
        while not session.finished and time.monotonic() < until:
            server.handle_request()
            if (session.code or session.denied) and time.monotonic() - session.received_at > 3:
                break
    if session.denied:
        raise AuthorizationError('Luma sign-in was declined.')
    if not session.code:
        raise AuthorizationError('No valid authorization response arrived before the timeout.')
    return exchange_code(session.code, session.verifier)


def main():
    try:
        authorize()
    except (AuthorizationError, KeyboardInterrupt) as exc:
        print(str(exc) or 'Sign-in stopped.', file=sys.stderr)
        return 1
    print('Luma sign-in succeeded. This command does not print or keep the credentials.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
