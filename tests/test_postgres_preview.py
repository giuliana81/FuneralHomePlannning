"""Offline tests for the isolated PostgreSQL connection preview."""
import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from postgres_preview import validate, probe, ROLE
from run_postgres_preview import scram_verifier
import test_api
from test_api import Client

class PreviewTests(unittest.TestCase):
    def test_validate_connection(self):
        with tempfile.TemporaryDirectory() as d:
            ca=Path(d)/'root.crt'; ca.write_text('fixture certificate only')
            validate('aws-0-us-east-1.pooler.supabase.com',ROLE+'.abc123',ca)
            validate('db.abc123.supabase.co',ROLE,ca)
            for host,user in [('example.com',ROLE),('db.abc123.supabase.co','postgres'),('aws-0-us-east-1.pooler.supabase.com','postgres.abc123')]:
                with self.assertRaises(ValueError): validate(host,user,ca)
    def test_scram(self):
        pw='fictional-test-password-123456'
        verifier=scram_verifier(pw)
        self.assertRegex(verifier,r'^SCRAM-SHA-256\$4096:[^$]+\$[^:]+:.+$')
        self.assertNotIn(pw,verifier)
        self.assertNotEqual(verifier,scram_verifier(pw))
        with self.assertRaises(ValueError): scram_verifier('short')
    def test_deny_admin_and_overprivileged(self):
        for results in [[('postgres',False,False,False,False)],[(ROLE,False,False,False,False),(1,)],[(ROLE,False,False,False,False),(0,),(False,)]]:
            conn=MagicMock(); cur=conn.cursor.return_value.__enter__.return_value
            cur.fetchone.side_effect=results
            with patch('postgres_preview.configured',return_value=True),patch('postgres_preview.connect',return_value=conn),patch.dict(os.environ,{'EVERGUIDE_PG_'+x:'fixture' for x in ('HOST','USER','PASSWORD','CA')}):
                with self.assertRaises(PermissionError): probe()
            conn.rollback.assert_called()
            conn.close.assert_called_once()
    def test_fictional_round_trip(self):
        conn=MagicMock(); cur=conn.cursor.return_value.__enter__.return_value
        cur.fetchone.side_effect=[(ROLE,False,False,False,False),(0,),(True,),('EverGuide fictional connection test',),(0,)]
        with patch('postgres_preview.configured',return_value=True),patch('postgres_preview.connect',return_value=conn),patch.dict(os.environ,{'EVERGUIDE_PG_'+x:'fixture' for x in ('HOST','USER','PASSWORD','CA')}):
            self.assertTrue(probe()['rolled_back'])
        self.assertGreaterEqual(conn.rollback.call_count,2)
        conn.close.assert_called_once()

class PreviewApiTests(unittest.TestCase):
    setUpClass=classmethod(test_api.TestEverGuide.setUpClass.__func__)
    tearDownClass=classmethod(test_api.TestEverGuide.tearDownClass.__func__)
    mail_token=classmethod(test_api.TestEverGuide.mail_token.__func__)
    def test_endpoint_requires_verified_session_csrf_and_configuration(self):
        with patch.dict(os.environ,{},clear=False):
            # Test subprocess was launched without runtime preview settings.
            a=Client()
            a.call('/api/dev/postgres-check','POST',{},expect=401)
            email='preview@example.test'
            a.call('/api/register','POST',{'name':'Demo','email':email,'password':'testing-password-123'})
            a.call('/api/login','POST',{'email':email,'password':'testing-password-123'})
            a.csrf=a.call('/api/me')['csrf']
            a.call('/api/dev/postgres-check','POST',{},expect=403)
            a.call('/api/verify-email','POST',{'token':self.mail_token(email,'verify')})
            a.call('/api/dev/postgres-check','POST',{},csrf=False,expect=403)
            a.call('/api/dev/postgres-check','POST',{},expect=503)

if __name__=='__main__':
    unittest.main()
