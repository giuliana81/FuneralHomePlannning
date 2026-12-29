"""Exercise Render's start command in isolation, without sending mail."""
import http.client
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec('waitress'), 'Install requirements.txt for Render tests')
class RenderTests(unittest.TestCase):
    host = 'everguide.example.test'

    def start(self, staging=False):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            self.port = sock.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if not k.startswith('EVERGUIDE_')}
        env.update(RENDER='true', RENDER_EXTERNAL_URL='https://' + self.host, PORT=str(self.port))
        if staging:
            temp = tempfile.TemporaryDirectory()
            self.addCleanup(temp.cleanup)
            env.update(EVERGUIDE_ENV='staging', EVERGUIDE_DB=temp.name+'/test.db',
                       EVERGUIDE_MAIL_MODE='smtp', EVERGUIDE_SMTP_HOST='localhost',
                       EVERGUIDE_SMTP_USER='', EVERGUIDE_SMTP_PASSWORD='', EVERGUIDE_SMTP_FROM='')
        proc = subprocess.Popen([sys.executable, 'server.py'], env=env,
                                cwd=Path(__file__).resolve().parents[1])
        self.addCleanup(proc.wait, 5)
        self.addCleanup(proc.terminate)
        for _ in range(100):
            self.assertIsNone(proc.poll())
            try:
                self.check('/healthz', 200)
                return
            except ConnectionRefusedError:
                time.sleep(.05)
        self.fail('Server startup timed out')

    def check(self, path, status, host=None, origin=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=3)
        try:
            headers = {'Host': host or self.host}
            if origin:
                headers.update({'Origin': origin, 'Content-Type': 'application/json'})
                conn.request('POST', path, '{}', headers)
            else:
                conn.request('GET', path, headers=headers)
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(response.status, status, body[:100])
            self.assertIn('Strict-Transport-Security', response.headers)
            return body
        finally:
            conn.close()

    def test_preview(self):
        self.start()
        self.assertIn(b'Ever Guide', self.check('/', 200))
        self.check('/style.css', 200)
        self.check('/', 403, host='other.example.test')
        self.check('/%2e%2e/server.py', 404)
        self.check('/workspace.html', 503)
        self.check('/api/me', 503)

    def test_staging(self):
        self.start(staging=True)
        self.check('/workspace.html', 200)
        self.check('/api/me', 401)
        self.check('/api/logout', 403, origin='https://other.example.test')
        self.check('/api/logout', 401, origin='https://' + self.host)
