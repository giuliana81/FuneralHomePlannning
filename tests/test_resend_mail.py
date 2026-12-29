"""Offline transport and staging safety tests; never contact Resend."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from contextlib import redirect_stdout
from account_mail import Mailer
from hosted import staging_origin, create_app

SETTINGS = {
    'EVERGUIDE_MAIL_MODE': 'resend',
    'RESEND_API_KEY': 'fake-key-for-offline-test',
    'EVERGUIDE_RESEND_FROM': 'EverGuide <no-reply@example.test>',
    'EVERGUIDE_RESEND_TEST_RECIPIENT': 'tester@example.test',
    'EVERGUIDE_ENV': 'staging',
    'RENDER_EXTERNAL_URL': 'https://example.test',
    'EVERGUIDE_DB': '/tmp/everguide-fictional.db',
    'EVERGUIDE_EPHEMERAL_STAGING': 'true',
}

class ResendTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env = patch.dict(os.environ, SETTINGS, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def make(self):
        return Mailer(Path(self.temp.name), 8000, 'https://example.test')

    @patch('account_mail.http.client.HTTPSConnection')
    def test_verification_and_reset_use_https(self, connect):
        client = connect.return_value
        client.getresponse.return_value.status = 200
        mailer = self.make()
        for purpose in ('verify', 'reset'):
            mailer.send('tester@example.test', purpose, 'fictional-token')
            mailer.queue.join()
            method, route, body, headers = client.request.call_args.args
            self.assertEqual((method, route), ('POST', '/emails'))
            self.assertEqual(headers['Authorization'], 'Bearer fake-key-for-offline-test')
            payload = json.loads(body)
            self.assertEqual(payload['to'], ['tester@example.test'])
            self.assertEqual(payload['from'], SETTINGS['EVERGUIDE_RESEND_FROM'])
            self.assertIn('https://example.test/workspace.html#'+purpose+'=fictional-token', payload['text'])
            self.assertNotIn('fake-key', str(payload))
        self.assertEqual(connect.call_args.args, ('api.resend.com',))
        self.assertEqual(client.close.call_count, 2)

    @patch('account_mail.http.client.HTTPSConnection')
    def test_off_list_inbox_never_sent(self, connect):
        mailer = self.make()
        mailer.send('other@example.test', 'verify', 'fictional-token')
        mailer.queue.join()
        connect.assert_not_called()

    @patch('account_mail.http.client.HTTPSConnection')
    def test_failure_is_sanitized(self, connect):
        client = connect.return_value
        client.getresponse.return_value.status = 401
        buf = io.StringIO()
        with redirect_stdout(buf):
            mailer = self.make()
            mailer.send('tester@example.test', 'verify', 'fictional-token')
            mailer.queue.join()
        self.assertIn('delivery failed', buf.getvalue())
        for sensitive in ('fake-key', 'fictional-token', 'tester@example.test'):
            self.assertNotIn(sensitive, buf.getvalue())
        client.close.assert_called_once()

    def test_missing_secret_or_allowlist_fails_closed(self):
        for key in ('RESEND_API_KEY', 'EVERGUIDE_RESEND_FROM', 'EVERGUIDE_RESEND_TEST_RECIPIENT'):
            with patch.dict(os.environ, {key: ''}):
                with self.assertRaises(RuntimeError):
                    self.make()

    def test_disposable_staging_requires_explicit_opt_in(self):
        self.assertEqual(staging_origin(), 'https://example.test')
        with patch.dict(os.environ, {'EVERGUIDE_EPHEMERAL_STAGING': 'false'}):
            with self.assertRaises(RuntimeError):
                staging_origin()
        with patch.dict(os.environ, {'EVERGUIDE_DB': '/var/data/everguide.db', 'EVERGUIDE_EPHEMERAL_STAGING': 'false'}):
            self.assertEqual(staging_origin(), 'https://example.test')
        with patch.dict(os.environ, {'EVERGUIDE_DB': '/var/data/everguide.db'}):
            with self.assertRaises(RuntimeError):
                staging_origin()

    def test_preview_keeps_account_api_disabled(self):
        with patch.dict(os.environ, {'EVERGUIDE_ENV': 'development'}):
            app = create_app()
            response = []
            body = app({'PATH_INFO': '/api/me', 'REQUEST_METHOD': 'GET', 'HTTP_HOST': 'example.test'}, lambda status, headers: response.append(status))
            self.assertTrue(response[0].startswith('503'))
            self.assertIn(b'unavailable', b''.join(body))

if __name__ == '__main__':
    unittest.main()
