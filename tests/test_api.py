"""End-to-end local HTTP integration tests using temporary SQLite data."""
import json,os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
ROOT=Path(__file__).resolve().parents[1]
PORT=18765; BASE=f'http://127.0.0.1:{PORT}'
class Client:
    def __init__(self): self.opener=build_opener(HTTPCookieProcessor(CookieJar())); self.csrf=''
    def call(self,path,method='GET',data=None,expect=200,csrf=True):
        headers={'Origin':BASE,'Content-Type':'application/json','X-CSRF-Token':self.csrf if csrf else ''}
        req=Request(BASE+path,headers=headers,method=method,data=json.dumps(data).encode() if data is not None else None)
        try:
            with self.opener.open(req,timeout=10) as r: status=r.status; raw=r.read()
        except HTTPError as ex: status=ex.code; raw=ex.read()
        assert status==expect,(path,status,raw)
        return json.loads(raw)
    def register(self,email):
        self.call('/api/register','POST',{'name':email,'email':email,'password':'testing-password-123'})
        self.csrf=self.call('/api/me')['csrf']
class TestEverGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.server=subprocess.Popen([sys.executable,str(ROOT/'server.py')],env={**os.environ,'PORT':str(PORT),'EVERGUIDE_DB':str(Path(cls.temp.name)/'test.db')},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for i in range(50):
            try:
                Client().call('/api/me',expect=401); break
            except OSError: time.sleep(.1)
        else: raise RuntimeError('Server did not start')
    @classmethod
    def tearDownClass(cls): cls.server.terminate(); cls.server.wait(); cls.temp.cleanup()
    def test_full_flow(self):
        a,b=Client(),Client()
        a.register('family@example.test');b.register('member@example.test')
        sid=a.call('/api/spaces')[0]['id']; path=f'/api/spaces/{sid}'
        b.call(path,expect=403)
        record=a.call(path); self.assertEqual(record['data'],{})
        d={'tasks':[{'name':'Select service','done':True}],'expenses':[{'name':'Example','amount':1200}]}
        a.call(path,'PUT',{'data':d,'rev':0},csrf=False,expect=403)
        a.call(path,'PUT',{'data':d,'rev':0})
        self.assertEqual(a.call(path)['data'],d)
        a.call(path,'PUT',{'data':d,'rev':0},expect=409)
        code=a.call(path+'/invite','POST',{})['code']
        b.call('/api/join','POST',{'code':code});self.assertEqual(b.call(path)['data'],d)
        b.call('/api/join','POST',{'code':code},expect=404)
        b.call(path+'/invite','POST',{},expect=403)
        b.call(path,'PUT',{'data':{'notes':[{'name':'Test','note':'Shared'}]},'rev':1})
        self.assertIn('notes',a.call(path)['data'])
        a.call(path+'/members','DELETE',{'uid':b.call('/api/me')['id']})
        b.call(path,expect=403)
        org=a.call('/api/spaces','POST',{'name':'Example home','kind':'professional'},expect=201)['id']
        self.assertEqual(a.call(f'/api/spaces/{org}')['kind'],'professional')
        b.call(f'/api/spaces/{org}',expect=403)
        a.call('/api/logout','POST',{});a.call('/api/me',expect=401)
        a.call('/api/login','POST',{'email':'family@example.test','password':'wrong password'},expect=401)
        a.call('/api/login','POST',{'email':'family@example.test','password':'testing-password-123'})
        a.csrf=a.call('/api/me')['csrf']
        self.assertEqual(a.call(path)['rev'],2)
        a.call('/api/delete-account','POST',{'password':'testing-password-123'})
        a.call('/api/me',expect=401)
if __name__=='__main__':unittest.main()
