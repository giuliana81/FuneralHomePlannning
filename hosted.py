"""Render web service. Account access requires explicit staging configuration."""
import json
import mimetypes
import os
import re
import tempfile
from email.message import Message
from http import HTTPStatus
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent / 'public'
ACCOUNT_PAGES = {'workspace.html', 'login.html', 'account.html'}
UNAVAILABLE = 'Planning accounts are unavailable on this preview.'


def origin():
    url = (os.getenv('EVERGUIDE_BASE_URL') or os.environ['RENDER_EXTERNAL_URL']).rstrip('/')
    if not re.fullmatch(r'https://[a-z0-9-]+(?:\.[a-z0-9-]+)+', url):
        raise RuntimeError('Expected a lowercase HTTPS site URL without a path.')
    return url


def staging_origin():
    mode = os.getenv('EVERGUIDE_MAIL_MODE')
    db_path = Path(os.getenv('EVERGUIDE_DB', ''))
    from staging_db import backend
    if backend()=='postgres':
        if os.getenv('EVERGUIDE_ENV')!='staging' or mode!='resend' or not os.getenv('EVERGUIDE_RESEND_TEST_RECIPIENT','').strip():
            raise RuntimeError('PostgreSQL runtime requires controlled-inbox staging.')
        return origin()
    if os.getenv('EVERGUIDE_ENV') != 'staging' or mode not in ('smtp', 'resend') or not db_path.is_absolute():
        raise RuntimeError('Staging requires a mail transport and an absolute database path.')
    if mode == 'resend':
        path = db_path.resolve()
        # Free Render instances have disposable filesystems. Only allow this for
        # explicitly opted-in, single-inbox, fictional-account testing.
        ephemeral = os.getenv('EVERGUIDE_EPHEMERAL_STAGING') == 'true'
        if ephemeral:
            if not path.is_relative_to(Path(tempfile.gettempdir()).resolve()):
                raise RuntimeError('Disposable staging requires a temporary database path.')
        elif not path.is_relative_to(Path('/var/data')):
            raise RuntimeError('Resend staging requires persistent data storage or explicit disposable staging.')
        if not os.getenv('EVERGUIDE_RESEND_TEST_RECIPIENT', '').strip():
            raise RuntimeError('Resend staging requires a controlled test recipient.')
    return origin()


def api_adapter():
    from server import Api

    class Request(Api):
        def __init__(self, env):
            self.path = env['PATH_INFO']
            self.rfile = env['wsgi.input']
            self.client_address = (env['REMOTE_ADDR'], 0)
            self.headers = Message()
            for key in ('CONTENT_TYPE', 'CONTENT_LENGTH', 'HTTP_COOKIE', 'HTTP_ORIGIN',
                        'HTTP_X_CSRF_TOKEN', 'HTTP_HOST'):
                if key in env:
                    self.headers[key.removeprefix('HTTP_').replace('_', '-')] = env[key]

        def host_allowed(self):
            return self.headers.get('Host') == origin()[8:]

        def respond(self, status, data, cookie=None):
            headers = [('Set-Cookie', cookie)] if cookie else []
            return status, json.dumps(data).encode(), 'application/json', headers

    return Request


def create_app():
    host = origin()[8:]
    request = api_adapter() if os.getenv('EVERGUIDE_ENV') == 'staging' else None

    def app(env, start_response):
        path = env['PATH_INFO']
        method = env['REQUEST_METHOD']

        def reply(status, body, mime='text/plain; charset=utf-8', extra=()):
            headers = [('Content-Type', mime), ('Content-Length', str(len(body))),
                       ('Strict-Transport-Security', 'max-age=31536000'),
                       ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'),
                       ('Referrer-Policy', 'no-referrer'), ('Cache-Control', 'no-store')]
            headers.extend(extra)
            start_response(f'{status} {HTTPStatus(status).phrase}', headers)
            return [] if method == 'HEAD' else [body]

        if path == '/healthz' and method in ('GET', 'HEAD'):
            return reply(200, b'ok')
        if env.get('HTTP_HOST') != host:
            return reply(403, b'Invalid host')
        if path.startswith('/api/'):
            if not request:
                return reply(503, json.dumps({'error': UNAVAILABLE}).encode(), 'application/json')
            if method not in ('GET', 'POST', 'PUT', 'DELETE'):
                return reply(405, b'Method not allowed')
            return reply(*request(env).api(method))
        if method not in ('GET', 'HEAD'):
            return reply(405, b'Method not allowed')
        name = 'index.html' if path == '/' else path[1:]
        file = PUBLIC / name
        if (any(part.startswith('.') or not part for part in name.split('/'))
                or not file.is_relative_to(PUBLIC) or file.resolve() != file or not file.is_file()):
            return reply(404, (PUBLIC / '404.html').read_bytes(), 'text/html')
        extra = []
        if name in ACCOUNT_PAGES:
            if not request:
                return reply(503, UNAVAILABLE.encode())
            extra = [('Permissions-Policy', 'camera=(), microphone=(), geolocation=()'),
                     ('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
        return reply(200, file.read_bytes(), mimetypes.guess_type(name)[0] or 'application/octet-stream', extra)

    return app


def run():
    from waitress import serve
    serve(create_app(), host='0.0.0.0', port=int(os.environ.get('PORT', '10000')),
          max_request_body_size=512000, channel_timeout=30)

