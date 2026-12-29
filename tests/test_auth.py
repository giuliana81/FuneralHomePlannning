"""Local account lifecycle tests. Only fictional addresses, temporary files and DB."""
import os, sqlite3, time, re, unittest
from pathlib import Path
import test_api
from test_api import Client

class AuthTests(unittest.TestCase):
    setUpClass = classmethod(test_api.TestEverGuide.setUpClass.__func__)
    tearDownClass = classmethod(test_api.TestEverGuide.tearDownClass.__func__)
    mail_token = classmethod(test_api.TestEverGuide.mail_token.__func__)
    def test_account_lifecycle(self):
        a,b=Client(),Client()
        email='verify@example.test'; old='testing-password-123'; new='replacement-password-456'
        payload={'name':'Test person','email':email,'password':old}
        self.assertTrue(a.call('/api/register','POST',payload)['verification_required'])
        self.assertTrue(b.call('/api/register','POST',payload)['verification_required'])
        a.call('/api/me',expect=401)
        a.call('/api/login','POST',{'email':email,'password':old})
        a.csrf=a.call('/api/me')['csrf']
        self.assertEqual(a.call('/api/me')['email_verified'],0)
        a.call('/api/spaces',expect=403)
        a.call('/api/spaces','POST',{'name':'blocked','kind':'family'},expect=403)
        first=self.mail_token(email,'verify')
        a.call('/api/resend-verification','POST',{'email':email})
        second=self.mail_token(email,'verify',exclude=first)
        a.call('/api/verify-email','POST',{'token':first},expect=400)
        a.call('/api/verify-email','POST',{'token':second})
        a.call('/api/verify-email','POST',{'token':second},expect=400)
        self.assertEqual(a.call('/api/me')['email_verified'],1)
        sid=a.call('/api/spaces')[0]['id']
        a.call(f'/api/spaces/{sid}','PUT',{'data':{'note':'preserved'},'rev':0})
        b.call('/api/login','POST',{'email':email,'password':old})
        known=a.call('/api/forgot-password','POST',{'email':email})
        unknown=a.call('/api/forgot-password','POST',{'email':'unknown@example.test'})
        self.assertEqual(known,unknown)
        reset=self.mail_token(email,'reset')
        a.call('/api/reset-password','POST',{'token':reset,'password':new,'confirm_password':'mismatch'},expect=400)
        a.call('/api/verify-email','POST',{'token':reset},expect=400)
        a.call('/api/reset-password','POST',{'token':reset,'password':new,'confirm_password':new})
        a.call('/api/me',expect=401);b.call('/api/me',expect=401)
        a.call('/api/reset-password','POST',{'token':reset,'password':new,'confirm_password':new},expect=400)
        a.call('/api/login','POST',{'email':email,'password':old},expect=401)
        a.call('/api/login','POST',{'email':email,'password':new})
        self.assertEqual(a.call(f'/api/spaces/{sid}')['data'],{'note':'preserved'})
        self.assertNotIn(new,Path(self.temp.name,'test.db').read_bytes().decode('latin1'))
    def test_expiry_and_rate_limit(self):
        a=Client(); email='expire@example.test'
        a.call('/api/register','POST',{'name':'Test','email':email,'password':'testing-password-123'})
        token=self.mail_token(email,'verify')
        with sqlite3.connect(Path(self.temp.name,'test.db')) as c:
            c.execute("UPDATE account_tokens SET expiry=0 WHERE purpose='verify'")
        a.call('/api/verify-email','POST',{'token':token},expect=400)
        for _ in range(4): a.call('/api/resend-verification','POST',{'email':email})
        a.call('/api/resend-verification','POST',{'email':email},expect=429)
    def test_token_not_stored_raw(self):
        a=Client(); email='digest@example.test'
        a.call('/api/register','POST',{'name':'Test','email':email,'password':'testing-password-123'})
        token=self.mail_token(email,'verify')
        with sqlite3.connect(Path(self.temp.name,'test.db')) as c:
            self.assertNotIn(token,[r[0] for r in c.execute('SELECT digest FROM account_tokens')])
        a.call('/api/verify-email','POST',{'token':token})

    def test_static_host_and_private_files(self):
        import http.client
        def status(path,host=None,method='GET'):
            connection=http.client.HTTPConnection('127.0.0.1',test_api.PORT,timeout=5)
            try:
                connection.request(method,path,headers={'Host':host or f'127.0.0.1:{test_api.PORT}'})
                response=connection.getresponse();response.read();return response.status
            finally: connection.close()
        self.assertEqual(status('/find.html'),200)
        self.assertEqual(status('/find.html','untrusted.example'),403)
        self.assertEqual(status('/find.html','untrusted.example','HEAD'),403)
        self.assertEqual(status('/.env'),403)
        self.assertEqual(status('/api/me',method='HEAD'),405)
        # Symlink must not expose runtime files; skip on filesystems without support.
        link=test_api.ROOT/'public'/'_private_test_link'
        try:
            link.symlink_to(Path(self.temp.name,'test.db'))
        except (OSError,NotImplementedError):
            return
        try: self.assertEqual(status('/_private_test_link'),403)
        finally: link.unlink()

if __name__=='__main__': unittest.main()
