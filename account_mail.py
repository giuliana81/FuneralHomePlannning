"""Development email delivery adapter. Never exposes tokens in HTTP responses or logs."""
import os
import json
import http.client
import queue
import secrets
import smtplib
import ssl
import threading
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlsplit

class Mailer:
    def __init__(self, root, port, https_origin=None):
        self.mode = os.getenv('EVERGUIDE_MAIL_MODE', 'outbox')
        self.base = https_origin or os.getenv('EVERGUIDE_BASE_URL', f'http://127.0.0.1:{port}').rstrip('/')
        parsed = urlsplit(self.base)
        if https_origin:
            if parsed.scheme != 'https':
                raise RuntimeError('Hosted mail requires HTTPS.')
        elif parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != port or parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password:
            raise RuntimeError('The development server requires a configured loopback base URL.')
        self.outbox = Path(os.getenv('EVERGUIDE_OUTBOX', str(root/'data'/'mail-outbox'))).resolve()
        if self.outbox.is_relative_to((root/'public').resolve()):
            raise RuntimeError('Email outbox must be outside the public directory.')
        if self.mode == 'outbox':
            self.outbox.mkdir(parents=True, exist_ok=True, mode=0o700)
        elif self.mode == 'resend':
            self.api_key = os.getenv('RESEND_API_KEY', '').strip()
            self.sender = os.getenv('EVERGUIDE_RESEND_FROM', '').strip()
            self.test_recipient = os.getenv('EVERGUIDE_RESEND_TEST_RECIPIENT', '').strip().lower()
            if not self.api_key or not self.sender or not self.test_recipient:
                raise RuntimeError('Resend mode requires a key, sender and controlled test recipient.')
            if '@' not in self.test_recipient or any(c.isspace() for c in self.test_recipient):
                raise RuntimeError('Configure one controlled test email address.')
        elif self.mode == 'smtp':
            self.host = os.environ['EVERGUIDE_SMTP_HOST']
            self.username = os.environ['EVERGUIDE_SMTP_USER']
            self.password = os.environ['EVERGUIDE_SMTP_PASSWORD']
            self.sender = os.environ['EVERGUIDE_SMTP_FROM']
            self.port = int(os.getenv('EVERGUIDE_SMTP_PORT', '465'))
            self.transport = os.getenv('EVERGUIDE_SMTP_TRANSPORT', 'ssl')
            if self.transport not in ('ssl','starttls'):
                raise RuntimeError('SMTP must use SSL or STARTTLS.')
        else:
            raise RuntimeError('Unknown mail mode.')
        self.queue = queue.Queue(maxsize=100)
        threading.Thread(target=self._worker, daemon=True).start()

    def send(self, address, purpose, token):
        if self.mode == 'resend' and address.lower() != self.test_recipient:
            return
        # Fragment keeps the token out of server URL logs. Not an automatic GET action.
        url = self.base + '/workspace.html#' + purpose + '=' + token
        msg = EmailMessage()
        msg['From'] = self.sender if self.mode in ('smtp', 'resend') else 'hereafter@example.test'
        msg['To'] = address
        msg['Subject'] = 'Verify your HereAfter email' if purpose == 'verify' else 'Reset your HereAfter password'
        msg.set_content(('Confirm your HereAfter email within 24 hours.' if purpose == 'verify' else 'Reset your HereAfter password within 30 minutes.') + '\n\n' + url + '\n\nIf you did not request this, you can ignore this message. This is a development build; use only test accounts.')
        try:
            self.queue.put_nowait(msg)
        except queue.Full:
            print('Development mail queue full; request a new link later.', flush=True)

    def _worker(self):
        while True:
            msg = self.queue.get()
            try:
                if self.mode == 'outbox':
                    path = self.outbox / (secrets.token_hex(20) + '.eml')
                    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, 'wb') as f:
                        f.write(msg.as_bytes())
                elif self.mode == 'resend':
                    self._send_resend(msg)
                else:
                    context = ssl.create_default_context()
                    if self.transport == 'ssl':
                        client = smtplib.SMTP_SSL(self.host, self.port, context=context, timeout=10)
                    else:
                        client = smtplib.SMTP(self.host, self.port, timeout=10)
                    with client as smtp:
                        if self.transport == 'starttls':
                            smtp.ehlo(); smtp.starttls(context=context); smtp.ehlo()
                        smtp.login(self.username, self.password)
                        smtp.send_message(msg)
            except Exception:
                # Do not log recipients, credentials, message body or tokens.
                print('Development email delivery failed; check mail configuration and request a new link.', flush=True)
            finally:
                self.queue.task_done()

    def _send_resend(self, msg):
        # Fixed HTTPS destination; no redirects, no credentials in URLs or logs.
        connection = http.client.HTTPSConnection(
            'api.resend.com', timeout=10, context=ssl.create_default_context())
        try:
            payload = json.dumps({
                'from': str(msg['From']),
                'to': [str(msg['To'])],
                'subject': str(msg['Subject']),
                'text': msg.get_content(),
            }).encode('utf-8')
            connection.request('POST', '/emails', payload, {
                'Authorization': 'Bearer ' + self.api_key,
                'Content-Type': 'application/json',
                'User-Agent': 'HereAfter-Staging/1.0',
            })
            response = connection.getresponse()
            if not 200 <= response.status < 300:
                raise RuntimeError('Email provider rejected the request.')
            # Acceptance is not proof of inbox delivery.
            response.read(65536)
        finally:
            connection.close()
