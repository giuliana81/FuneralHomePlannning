import hashlib
import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location('migrate_legacy',Path(__file__).resolve().parents[1]/'database'/'migrate_legacy.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class LegacyMigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source=Path(self.tmp.name)/'sample.db'
        with sqlite3.connect(self.source) as c:
            c.executescript("""
            CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT,name TEXT,salt TEXT,pw TEXT,email_verified INTEGER);
            CREATE TABLE spaces(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,owner INTEGER REFERENCES users,data TEXT,rev INTEGER);
            CREATE TABLE members(sid INTEGER REFERENCES spaces,uid INTEGER REFERENCES users,PRIMARY KEY(sid,uid));
            INSERT INTO users VALUES(1,'owner@example.test','Example Owner','not-exported','not-exported',1);
            INSERT INTO users VALUES(2,'member@example.test','Example Member','not-exported','not-exported',1);
            INSERT INTO spaces VALUES(4,'Example plan','family',1,'{"tasks":[{"name":"Fictional task","done":false}],"unknown":{"preserve":true}}',7);
            INSERT INTO spaces VALUES(5,'Example professional','professional',2,'{"catalog":[]}',0);
            INSERT INTO members VALUES(4,1),(4,2),(5,2);
            """)
    def test_read_only_and_preserves_records(self):
        before=hashlib.sha256(self.source.read_bytes()).hexdigest()
        accounts,spaces,members=module.read_snapshot(self.source)
        self.assertEqual((len(accounts),len(spaces),len(members)),(2,2,3))
        self.assertEqual(set(accounts[0]),{'id','email','name'})
        self.assertEqual(spaces[0]['data']['unknown'],{'preserve':True})
        self.assertEqual(spaces[0]['rev'],7)
        self.assertEqual(before,hashlib.sha256(self.source.read_bytes()).hexdigest())
    def test_reject_non_object_payload(self):
        with sqlite3.connect(self.source) as c:
            c.execute("UPDATE spaces SET data='[]' WHERE id=4")
        with self.assertRaises(ValueError):
            module.read_snapshot(self.source)
    def test_reject_missing_owner_membership(self):
        with sqlite3.connect(self.source) as c:
            c.execute('DELETE FROM members WHERE sid=4 AND uid=1')
        with self.assertRaises(ValueError):
            module.read_snapshot(self.source)
    def test_reject_orphan(self):
        with sqlite3.connect(self.source) as c:
            c.execute('INSERT INTO members VALUES(4,999)')
        with self.assertRaises(ValueError):
            module.read_snapshot(self.source)
    def test_missing_source_not_created(self):
        missing=self.source.with_name('missing.db')
        with self.assertRaises(FileNotFoundError):
            module.read_snapshot(missing)
        self.assertFalse(missing.exists())

if __name__=='__main__':
    unittest.main()
