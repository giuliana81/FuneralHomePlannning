"""Offline tests for the staging adapter; real PostgreSQL tests are separate."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from staging_db import PgAdapter, backend, validate_connection

class TestAdapter(unittest.TestCase):
    def test_parameters_and_lock(self):
        c=Mock()
        a=PgAdapter(c)
        a.execute('BEGIN IMMEDIATE')
        c.execute.assert_called_once_with('SELECT pg_advisory_xact_lock(2147483139, 20261230)')
        a.execute('SELECT * FROM users WHERE email=?', ("example'@example.test",))
        c.execute.assert_called_with('SELECT * FROM users WHERE email=%s', ("example'@example.test",))
        a.commit()
        c.commit.assert_called_once()
    def test_default_and_explicit_mode(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(backend(),'sqlite')
        with patch.dict(os.environ,{'HEREAFTER_DB_BACKEND':'postgres'}):
            self.assertEqual(backend(),'postgres')
        with patch.dict(os.environ,{'HEREAFTER_DB_BACKEND':'invalid'}):
            with self.assertRaises(RuntimeError): backend()
    def test_role_and_hostname(self):
        with tempfile.TemporaryDirectory() as temp:
            ca=Path(temp)/'ca.crt';ca.touch()
            validate_connection('aws-0-us-east-1.pooler.supabase.com','hereafter_stage_app.abc123',ca)
            for host,user in [('evil.example','hereafter_stage_app.abc123'),
                              ('aws-0-us-east-1.pooler.supabase.com','postgres.abc123'),
                              ('db.abc123.supabase.co','postgres')]:
                with self.assertRaises(ValueError): validate_connection(host,user,ca)
if __name__=='__main__': unittest.main()
