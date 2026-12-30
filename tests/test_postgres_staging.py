"""Opt-in real PostgreSQL integration; fictional, uniquely named accounts only."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path
import test_api

@unittest.skipUnless(os.getenv('HEREAFTER_RUN_PG_TESTS')=='1' and os.getenv('HEREAFTER_DB_BACKEND')=='postgres',
    'Requires explicit private staging database setup')
class PostgresStaging(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        test_api.TestEverGuide.temp=self.tmp
        self.addCleanup(self.tmp.cleanup)
        test_api.PORT=18766; test_api.BASE=f'http://127.0.0.1:{test_api.PORT}'
        self.p=None
        self.addCleanup(self.stop)
        self.start()
    def start(self):
        port=test_api.PORT
        env={**os.environ,'PORT':str(port),'EVERGUIDE_DB':str(Path(self.tmp.name)/'unused.db'),
             'EVERGUIDE_OUTBOX':str(Path(self.tmp.name)/'outbox'),'EVERGUIDE_MAIL_MODE':'outbox',
             'EVERGUIDE_ENV':'development','EVERGUIDE_BASE_URL':test_api.BASE,'RENDER':'false'}
        self.p=subprocess.Popen([sys.executable,str(test_api.ROOT/'server.py')],env=env,
                    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(100):
            if self.p.poll() is not None: raise RuntimeError('Server did not start')
            try:
                test_api.Client().call('/api/me',expect=401);return
            except OSError: time.sleep(.1)
        raise RuntimeError('Server did not start')
    def stop(self):
        if self.p and self.p.poll() is None:
            self.p.terminate();self.p.wait(timeout=10)
    def test_persistence_and_authorization(self):
        a,b=test_api.Client(),test_api.Client()
        email='fixture-'+uuid.uuid4().hex+'@example.test'
        other='fixture-'+uuid.uuid4().hex+'@example.test'
        pw='testing-password-123'
        new='new-testing-password-456'
        a.register(email);b.register(other)
        sid=a.call('/api/spaces')[0]['id'];path=f'/api/spaces/{sid}'
        b.call(path,expect=403)
        payload={'tasks':[{'name':'Fictional test','done':True}]}
        a.call(path,'PUT',{'data':payload,'rev':0},csrf=False,expect=403)
        a.call(path,'PUT',{'data':payload,'rev':0})
        a.call(path,'PUT',{'data':payload,'rev':0},expect=409)
        self.stop();self.start()
        # New connections and processes must see all saved records.
        a=test_api.Client();a.call('/api/login','POST',{'email':email,'password':pw})
        a.csrf=a.call('/api/me')['csrf']
        self.assertEqual(a.call(path)['data'],payload)
        code=a.call(path+'/invite','POST',{})['code']
        b.call('/api/join','POST',{'code':code});b.call('/api/join','POST',{'code':code},expect=404)
        self.assertEqual(b.call(path)['data'],payload)
        a.call(path+'/members','DELETE',{'uid':b.call('/api/me')['id']});b.call(path,expect=403)
        a.call('/api/forgot-password','POST',{'email':email})
        token=test_api.TestEverGuide.mail_token(email,'reset')
        a.call('/api/reset-password','POST',{'token':token,'password':new,'confirm_password':new})
        a.call('/api/me',expect=401)
        a.call('/api/reset-password','POST',{'token':token,'password':new,'confirm_password':new},expect=400)
        a.call('/api/login','POST',{'email':email,'password':pw},expect=401)
        a.call('/api/login','POST',{'email':email,'password':new});a.csrf=a.call('/api/me')['csrf']
        self.assertEqual(a.call(path)['data'],payload)
        a.call('/api/delete-account','POST',{'password':new})
        b.call('/api/delete-account','POST',{'password':pw})
        a.call('/api/me',expect=401)

if __name__=='__main__': unittest.main()
